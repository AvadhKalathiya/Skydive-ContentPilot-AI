import json
from pathlib import Path
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.agents import (
    run_a03_research,
    run_a04_content,
    run_a05_design_prompts,
    run_a06_workflow_controller,
    run_a07_html_css,
)
from app.core.config import Settings
from app.core.paths import WorkspaceManager
from app.models.entities import (
    AgentRun,
    Approval,
    ContentOutput,
    DesignWorkflow,
    ResearchFinding,
    ResearchSource,
    Task,
    WorkflowEvent,
    utc_now_iso,
)
from app.schemas.agents import (
    DesignPromptsOutput,
    HtmlCssContentSchema,
    MasterContentBrief,
    ResearchOutput,
)
from app.schemas.api import BrandSettingsSchema, ContentTaskSpec
from app.services.asset_service import AssetService
from app.services.output_manager import OutputManager
from app.services.task_service import TaskService


class WorkflowRunnerService:
    """Executes A03-A08 stages with SQLite persistence, checkpoints, and approval gates."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.workspace = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)
        self.task_service = TaskService(db, settings)

    def _task_dir(self, task: Task) -> Path:
        return self.workspace.ensure_task_dir(task.project_id, task.id)

    def _record_agent_run(self, task_id: str, res_dict: dict) -> None:
        existing_attempts = self.db.scalar(
            select(func.count(AgentRun.id)).where(
                AgentRun.task_id == task_id,
                AgentRun.agent_id == res_dict["agent_id"],
            )
        )
        self.db.add(
            AgentRun(
                task_id=task_id,
                agent_id=res_dict["agent_id"],
                attempt_number=int(existing_attempts or 0) + 1,
                status=res_dict["status"],
                output_json=json.dumps(res_dict.get("output", {})),
                error_message="; ".join(res_dict.get("errors", [])) or None,
                started_at=res_dict["started_at"],
                completed_at=res_dict["completed_at"],
            )
        )

    def _record_event(self, task_id: str, event_type: str, status: str, details: dict | None = None) -> None:
        self.db.add(
            WorkflowEvent(
                task_id=task_id,
                event_type=event_type,
                status=status,
                details_json=json.dumps(details or {}),
            )
        )

    async def run_research_and_content(self, task_id: str) -> dict:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")
        if not task.task_input or not task.task_input.confirmed_at:
            raise PermissionError("Intent must be confirmed before running research.")

        spec = ContentTaskSpec.model_validate_json(task.task_input.specification_json)
        task_dir = self._task_dir(task)
        brand: BrandSettingsSchema = self.task_service.get_brand_settings()

        task.status = "running"
        task.error_summary = None
        is_recovery = task.current_stage in ("content_generation", "design_prompts") and bool(
            self.db.scalar(
                select(AgentRun).where(
                    AgentRun.task_id == task.id, AgentRun.agent_id == "A03", AgentRun.status == "completed"
                )
            )
        )
        self.db.commit()

        # A03 Research (reuse validated persisted output during recovery)
        research_out: ResearchOutput | None = None
        if is_recovery and (task_dir / "01_Research" / "research_report.md").exists():
            last_a03 = self.db.scalar(
                select(AgentRun)
                .where(AgentRun.task_id == task.id, AgentRun.agent_id == "A03", AgentRun.status == "completed")
                .order_by(AgentRun.attempt_number.desc())
            )
            has_sources = self.db.scalar(select(func.count(ResearchSource.id)).where(ResearchSource.task_id == task.id)) or 0
            if last_a03 and last_a03.output_json and has_sources > 0:
                try:
                    research_out = ResearchOutput.model_validate_json(last_a03.output_json)
                except Exception:
                    research_out = None

        if research_out is None:
            task.current_stage = "research"
            self.db.commit()
            a03_res = await run_a03_research(task.id, spec, task_dir, self.settings)
            self._record_agent_run(task.id, a03_res.model_dump())
            if a03_res.status == "failed":
                task.status = "failed"
                task.current_stage = "research"
                task.error_summary = "; ".join(a03_res.errors)
                self._record_event(task.id, "research.failed", "failed", {"errors": a03_res.errors})
                self.db.commit()
                return {"status": "failed", "stage": "research", "errors": a03_res.errors}

            research_out = ResearchOutput.model_validate(a03_res.output)
            source_id_map: dict[str, str] = {}
            for src in research_out.sources:
                existing = self.db.scalar(
                    select(ResearchSource).where(ResearchSource.task_id == task.id, ResearchSource.url == src.url)
                )
                if existing:
                    source_id_map[src.source_id] = existing.id
                    continue
                row = ResearchSource(
                    task_id=task.id,
                    url=src.url,
                    title=src.title,
                    domain=src.domain,
                    published_at=src.published_at,
                    retrieved_at=src.retrieved_at,
                    source_type=src.source_type,
                    summary=src.summary,
                )
                self.db.add(row)
                self.db.flush()
                source_id_map[src.source_id] = row.id

            for finding in research_out.findings:
                db_src_id = source_id_map.get(finding.source_id)
                if db_src_id:
                    existing_finding = self.db.scalar(
                        select(ResearchFinding).where(
                            ResearchFinding.task_id == task.id,
                            ResearchFinding.source_id == db_src_id,
                            ResearchFinding.finding_text == finding.finding_text,
                        )
                    )
                    if not existing_finding:
                        self.db.add(
                            ResearchFinding(
                                task_id=task.id,
                                source_id=db_src_id,
                                finding_text=finding.finding_text,
                                relevance=finding.relevance,
                                confidence_note=finding.confidence_note,
                            )
                        )

            task.selected_topic = research_out.recommended_topic
            self._record_event(task.id, "research.completed", "completed", {"sources": len(research_out.sources)})

        # A04 Content (reuse validated persisted output during design_prompts recovery)
        brief: MasterContentBrief | None = None
        if is_recovery and (task_dir / "02_Content" / "master_content.md").exists():
            existing_content = self.db.scalar(
                select(ContentOutput)
                .where(ContentOutput.task_id == task.id, ContentOutput.content_type == "master")
                .order_by(ContentOutput.version.desc())
            )
            if existing_content and existing_content.content_json and existing_content.status in ("awaiting_approval", "approved"):
                try:
                    brief = MasterContentBrief.model_validate_json(existing_content.content_json)
                except Exception:
                    brief = None

        if brief is None:
            task.current_stage = "content_generation"
            self.db.commit()
            a04_res = await run_a04_content(task.id, spec, research_out, task_dir, self.settings)
            self._record_agent_run(task.id, a04_res.model_dump())
            if a04_res.status == "failed":
                task.status = "failed"
                task.current_stage = "content_generation"
                task.error_summary = "; ".join(a04_res.errors)
                self._record_event(task.id, "content.failed", "failed", {"errors": a04_res.errors})
                self.db.commit()
                return {"status": "failed", "stage": "content_generation", "errors": a04_res.errors}

            brief = MasterContentBrief.model_validate(a04_res.output)
            prev_count = len(list(self.db.scalars(select(ContentOutput).where(ContentOutput.task_id == task.id))))
            self.db.add(
                ContentOutput(
                    task_id=task.id,
                    content_type="master",
                    version=prev_count + 1,
                    content_text=brief.linkedin_post,
                    content_json=brief.model_dump_json(),
                    source_ids_json=json.dumps(brief.source_ids),
                    status="awaiting_approval",
                )
            )
            self._record_event(task.id, "content.generated", "waiting_for_user")

        # A05 Design Prompts
        task.current_stage = "design_prompts"
        self.db.commit()
        a05_res = await run_a05_design_prompts(task.id, brief, brand, task_dir, self.settings)
        self._record_agent_run(task.id, a05_res.model_dump())
        if a05_res.status == "failed":
            task.status = "failed"
            task.current_stage = "design_prompts"
            task.error_summary = "; ".join(a05_res.errors)
            self._record_event(task.id, "design_prompts.failed", "failed", {"errors": a05_res.errors})
            self.db.commit()
            return {"status": "failed", "stage": "design_prompts", "errors": a05_res.errors}

        prompts = DesignPromptsOutput.model_validate(a05_res.output)
        selected_workflows = spec.selected_design_workflows()
        for wf_type, instr in (
            ("canva", prompts.canva_design_brief.model_dump()),
            ("chatgpt", {"prompt": prompts.chatgpt_image_prompt}),
            ("html_css", prompts.html_css_content.model_dump()),
        ):
            existing_wf = self.db.scalar(
                select(DesignWorkflow).where(
                    DesignWorkflow.task_id == task.id, DesignWorkflow.workflow_type == wf_type
                )
            )
            if wf_type not in selected_workflows:
                if existing_wf and existing_wf.status != "completed":
                    existing_wf.status = "skipped"
                    existing_wf.instructions_json = json.dumps(instr)
                continue
            if existing_wf:
                existing_wf.instructions_json = json.dumps(instr)
                if existing_wf.status == "skipped":
                    existing_wf.status = "not_started"
            else:
                self.db.add(
                    DesignWorkflow(
                        task_id=task.id,
                        workflow_type=wf_type,
                        status="not_started",
                        instructions_json=json.dumps(instr),
                    )
                )

        task.status = "waiting_for_user"
        task.current_stage = "content_approval"
        self._record_event(task.id, "approval.required", "waiting_for_user", {"stage": "content"})
        self.db.commit()

        return {
            "task_id": task.id,
            "status": task.status,
            "current_stage": task.current_stage,
            "research": research_out.model_dump(),
            "master_content": brief.model_dump(),
            "design_prompts": prompts.model_dump(),
        }

    async def approve_content_and_run_designs(self, task_id: str) -> dict:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")

        task_dir = self._task_dir(task)
        brand = self.task_service.get_brand_settings()
        now = utc_now_iso()

        latest_content = self.db.scalar(
            select(ContentOutput)
            .where(ContentOutput.task_id == task.id, ContentOutput.content_type == "master")
            .order_by(ContentOutput.version.desc())
        )
        if not latest_content:
            raise ValueError("No generated content found for task.")

        spec = (
            ContentTaskSpec.model_validate_json(task.task_input.specification_json)
            if task.task_input and task.task_input.specification_json
            else ContentTaskSpec(niche=task.niche)
        )
        selected_workflows = spec.selected_design_workflows()

        workflows = list(self.db.scalars(select(DesignWorkflow).where(DesignWorkflow.task_id == task.id)))
        wf_map = {w.workflow_type: w for w in workflows}
        html_wf = wf_map.get("html_css")
        is_failed_html_retry = (
            latest_content.status == "approved"
            and "html_css" in selected_workflows
            and html_wf is not None
            and html_wf.status == "failed"
        )

        if task.status == "completed":
            raise PermissionError("Task is already completed and cannot be re-approved.")
        if latest_content.status == "approved" and not is_failed_html_retry:
            raise PermissionError("Content has already been approved for this task.")
        if latest_content.status not in ("awaiting_approval", "approved"):
            raise PermissionError(
                f"Content is in '{latest_content.status}' state and cannot be approved."
            )

        if latest_content.status != "approved":
            latest_content.status = "approved"

        existing_approval = self.db.scalar(
            select(Approval).where(
                Approval.task_id == task.id,
                Approval.stage == "content",
                Approval.target_id == latest_content.id,
                Approval.status == "approved",
            )
        )
        if not existing_approval:
            self.db.add(
                Approval(
                    task_id=task.id,
                    stage="content",
                    target_id=latest_content.id,
                    status="approved",
                    decided_at=now,
                )
            )

        # A06 Controller
        a06_res = run_a06_workflow_controller(task.id, content_approved=True)
        self._record_agent_run(task.id, a06_res.model_dump())

        for wf_type in ("canva", "chatgpt"):
            if wf_type in selected_workflows and wf_type in wf_map and wf_map[wf_type].status == "not_started":
                wf_map[wf_type].status = "waiting_for_user"

        html_render_output: dict | None = None
        if "html_css" in selected_workflows:
            html_content = (
                HtmlCssContentSchema.model_validate_json(html_wf.instructions_json)
                if html_wf and html_wf.instructions_json
                else HtmlCssContentSchema(title=task.title)
            )
            dims = [1200, 1200] if brand.default_dimensions == "1200x1200" else [1080, 1080]
            a07_res = await run_a07_html_css(
                task.id, html_content, brand, task_dir, width=dims[0], height=dims[1]
            )
            self._record_agent_run(task.id, a07_res.model_dump())
            if html_wf:
                html_wf.status = "completed" if a07_res.status == "completed" else "failed"
                html_wf.completed_at = utc_now_iso()

            if a07_res.status == "completed":
                AssetService(self.db, self.settings).register_local_html_assets(task, a07_res.output)

            html_render_output = a07_res.output
            self._record_event(task.id, "design.render.completed", a07_res.status)

        # A08 Quality & Export via OutputManager
        export_res = OutputManager(self.db, self.settings).export_task_package(task.id)
        return {
            "task_id": task.id,
            "status": export_res["status"],
            "html_render": html_render_output,
            "quality_report": export_res["quality_report"],
        }
