import json
import re
from uuid import uuid4

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.paths import WorkspaceManager
from app.models.entities import (
    AgentRun,
    AppSetting,
    Approval,
    Project,
    Task,
    TaskInput,
    WorkflowEvent,
    utc_now_iso,
)
from app.schemas.api import (
    BrandSettingsSchema,
    ContentTaskSpec,
    ProjectCreate,
    ProjectOut,
    TaskCreate,
    TaskIntentConfirmRequest,
    TaskOut,
    WorkflowEventOut,
)
from app.services.intent_service import IntentService


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or f"project-{uuid4().hex[:6]}"


class TaskService:
    """Application service for projects, tasks, intent confirmation, events, and settings."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.workspace = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)
        self.intent_service = IntentService(settings)

    def ensure_default_project(self) -> Project:
        project = self.db.scalar(select(Project).order_by(Project.created_at.asc()))
        if project:
            return project
        return self.create_project(
            ProjectCreate(
                name="Default Content Workspace",
                description="Primary local-first content production workspace",
                default_niche="AI Engineering",
                default_language="English",
            )
        )

    def create_project(self, payload: ProjectCreate) -> Project:
        project_id = str(uuid4())
        base_slug = _slugify(payload.name)
        slug = base_slug
        existing = self.db.scalar(select(Project).where(Project.slug == slug))
        if existing:
            slug = f"{base_slug}-{project_id[:6]}"

        self.workspace.ensure_project_dir(project_id)
        rel_path = f"projects/project_{project_id}"

        project = Project(
            id=project_id,
            name=payload.name.strip(),
            slug=slug,
            description=payload.description,
            default_niche=payload.default_niche,
            default_language=payload.default_language,
            workspace_path=rel_path,
            status="active",
        )
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project

    def list_projects(self) -> list[ProjectOut]:
        projects = list(self.db.scalars(select(Project).order_by(Project.created_at.desc())))
        out: list[ProjectOut] = []
        for p in projects:
            count = self.db.scalar(select(func.count(Task.id)).where(Task.project_id == p.id)) or 0
            out.append(
                ProjectOut(
                    id=p.id,
                    name=p.name,
                    slug=p.slug,
                    description=p.description,
                    default_niche=p.default_niche,
                    default_language=p.default_language,
                    workspace_path=p.workspace_path,
                    status=p.status,
                    created_at=p.created_at,
                    updated_at=p.updated_at,
                    task_count=int(count),
                )
            )
        return out

    def get_project(self, project_id: str) -> ProjectOut | None:
        p = self.db.get(Project, project_id)
        if not p:
            return None
        count = self.db.scalar(select(func.count(Task.id)).where(Task.project_id == p.id)) or 0
        return ProjectOut(
            id=p.id,
            name=p.name,
            slug=p.slug,
            description=p.description,
            default_niche=p.default_niche,
            default_language=p.default_language,
            workspace_path=p.workspace_path,
            status=p.status,
            created_at=p.created_at,
            updated_at=p.updated_at,
            task_count=int(count),
        )

    async def create_task(self, payload: TaskCreate) -> TaskOut:
        if payload.project_id:
            project = self.db.get(Project, payload.project_id)
            if not project:
                raise ValueError("Project not found")
        else:
            project = self.ensure_default_project()

        task_id = str(uuid4())
        task_dir = self.workspace.ensure_task_dir(project.id, task_id)
        started_at = utc_now_iso()

        extraction = await self.intent_service.extract_intent(payload.command_text)
        spec = extraction.specification

        title = (payload.title or "").strip()
        if not title:
            title = spec.topic or f"{spec.niche} ({spec.region})"

        task = Task(
            id=task_id,
            project_id=project.id,
            title=title[:250],
            niche=spec.niche,
            selected_topic=spec.topic,
            region=spec.region,
            research_period=spec.research_period,
            platforms_json=json.dumps(spec.platforms),
            language=spec.language,
            tone=spec.tone,
            status="waiting_for_user",
            current_stage="intent_confirmation",
            error_summary=extraction.warning,
            started_at=started_at,
        )
        self.db.add(task)

        task_input = TaskInput(
            task_id=task_id,
            input_mode=payload.input_mode,
            transcript=payload.transcript,
            confirmed_command=payload.command_text.strip(),
            specification_json=spec.model_dump_json(),
        )
        self.db.add(task_input)

        agent_run = AgentRun(
            task_id=task_id,
            agent_id="A02",
            attempt_number=1,
            status="completed" if not extraction.missing_fields else "waiting_for_user",
            input_json=json.dumps({"command_text": payload.command_text.strip(), "input_mode": payload.input_mode}),
            output_json=spec.model_dump_json(),
            started_at=started_at,
            completed_at=utc_now_iso(),
        )
        self.db.add(agent_run)

        event = WorkflowEvent(
            task_id=task_id,
            event_type="intent.extracted",
            status="waiting_for_user",
            details_json=json.dumps(
                {
                    "used_ollama": extraction.used_ollama,
                    "missing_fields": extraction.missing_fields,
                    "warning": extraction.warning,
                }
            ),
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(task)

        (task_dir / "00_Input" / "confirmed_command.txt").write_text(
            payload.command_text.strip(), encoding="utf-8"
        )
        if payload.transcript:
            (task_dir / "00_Input" / "transcript.txt").write_text(payload.transcript, encoding="utf-8")

        return self._to_task_out(task, task_input, extraction.missing_fields, extraction.clarification_question)

    def list_tasks(self, project_id: str | None = None, limit: int = 50) -> list[TaskOut]:
        stmt = select(Task).order_by(Task.created_at.desc()).limit(limit)
        if project_id:
            stmt = select(Task).where(Task.project_id == project_id).order_by(Task.created_at.desc()).limit(limit)
        tasks = list(self.db.scalars(stmt))
        return [self._to_task_out(t, t.task_input) for t in tasks]

    def get_task(self, task_id: str) -> TaskOut | None:
        task = self.db.get(Task, task_id)
        if not task:
            return None
        return self._to_task_out(task, task.task_input)

    def confirm_intent(self, task_id: str, payload: TaskIntentConfirmRequest) -> TaskOut | None:
        task = self.db.get(Task, task_id)
        if not task:
            return None

        now = utc_now_iso()
        spec = payload.specification
        task.niche = spec.niche
        task.selected_topic = spec.topic
        task.region = spec.region
        task.research_period = spec.research_period
        task.platforms_json = json.dumps(spec.platforms)
        task.language = spec.language
        task.tone = spec.tone
        task.status = "queued"
        task.current_stage = "research_ready"
        task.error_summary = None
        task.updated_at = now

        if task.task_input:
            task.task_input.confirmed_command = payload.confirmed_command.strip()
            task.task_input.specification_json = spec.model_dump_json()
            task.task_input.confirmed_at = now

        approval = Approval(
            task_id=task.id,
            stage="intent",
            target_id=task.id,
            status="approved",
            decided_at=now,
        )
        self.db.add(approval)

        event = WorkflowEvent(
            task_id=task.id,
            event_type="intent.validation.completed",
            status="queued",
            details_json=json.dumps({"niche": spec.niche, "topic": spec.topic, "region": spec.region}),
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(task)
        return self._to_task_out(task, task.task_input)

    def list_events(self, task_id: str) -> list[WorkflowEventOut]:
        events = list(
            self.db.scalars(
                select(WorkflowEvent).where(WorkflowEvent.task_id == task_id).order_by(WorkflowEvent.created_at.asc())
            )
        )
        return [
            WorkflowEventOut(
                id=e.id,
                task_id=e.task_id,
                event_type=e.event_type,
                status=e.status,
                details=json.loads(e.details_json) if e.details_json else {},
                created_at=e.created_at,
            )
            for e in events
        ]

    def get_brand_settings(self) -> BrandSettingsSchema:
        row = self.db.get(AppSetting, "brand_settings")
        if not row:
            return BrandSettingsSchema()
        return BrandSettingsSchema.model_validate_json(row.value_json)

    def update_brand_settings(self, payload: BrandSettingsSchema) -> BrandSettingsSchema:
        row = self.db.get(AppSetting, "brand_settings")
        now = utc_now_iso()
        if row:
            row.value_json = payload.model_dump_json()
            row.updated_at = now
        else:
            row = AppSetting(key="brand_settings", value_json=payload.model_dump_json(), updated_at=now)
            self.db.add(row)
        self.db.commit()
        return payload

    def _to_task_out(
        self,
        task: Task,
        task_input: TaskInput | None,
        missing_fields: list[str] | None = None,
        clarification_question: str | None = None,
    ) -> TaskOut:
        spec = None
        if task_input and task_input.specification_json:
            spec = ContentTaskSpec.model_validate_json(task_input.specification_json)
        return TaskOut(
            id=task.id,
            project_id=task.project_id,
            title=task.title,
            niche=task.niche,
            selected_topic=task.selected_topic,
            region=task.region,
            research_period=task.research_period,
            platforms=json.loads(task.platforms_json) if task.platforms_json else [],
            language=task.language,
            tone=task.tone,
            status=task.status,
            current_stage=task.current_stage,
            error_summary=task.error_summary,
            input_mode=task_input.input_mode if task_input else None,
            transcript=task_input.transcript if task_input else None,
            confirmed_command=task_input.confirmed_command if task_input else None,
            specification=spec,
            intent_confirmed=bool(task_input and task_input.confirmed_at),
            missing_fields=missing_fields or [],
            clarification_question=clarification_question,
            created_at=task.created_at,
            updated_at=task.updated_at,
        )
