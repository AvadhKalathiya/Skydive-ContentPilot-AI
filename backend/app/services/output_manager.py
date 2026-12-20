import hashlib
import json
import os
from pathlib import Path
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.a08_quality_export import validate_image_file
from app.core.config import Settings
from app.core.paths import WorkspaceManager
from app.models.entities import Asset, DesignWorkflow, Export, Task, WorkflowEvent, utc_now_iso
from app.schemas.agents import QualityReportOutput
from app.schemas.api import ContentTaskSpec

STANDARD_FOLDERS = ("00_Input", "01_Research", "02_Content", "03_Designs", "04_Final_Report")


class OutputManager:
    """Manages structured task folders, file integrity, export manifests, and partial-completion reporting."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.workspace = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)

    def _atomic_write_json(self, target_path: Path, payload: dict) -> None:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        self.workspace.temp_root.mkdir(parents=True, exist_ok=True)
        tmp = self.workspace.temp_root / f"export_{uuid4().hex[:10]}.json"
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        os.replace(tmp, target_path)

    def _find_design_image(self, folder: Path, prefix: str) -> Path | None:
        if not folder.exists():
            return None
        for ext in (".png", ".jpg", ".jpeg", ".webp"):
            candidate = folder / f"{prefix}{ext}"
            if candidate.exists() and candidate.is_file():
                return candidate
        return None

    def list_task_files(self, task_id: str) -> list[dict]:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")
        task_dir = self.workspace.ensure_task_dir(task.project_id, task.id)
        files: list[dict] = []
        for folder in STANDARD_FOLDERS:
            sub = task_dir / folder
            if not sub.exists():
                continue
            for p in sorted(sub.rglob("*")):
                if p.is_file():
                    rel = p.relative_to(task_dir).as_posix()
                    files.append(
                        {
                            "relative_path": rel,
                            "size_bytes": p.stat().st_size,
                            "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                        }
                    )
        return files

    def export_task_package(self, task_id: str) -> dict:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")

        started_at = utc_now_iso()
        task_dir = self.workspace.ensure_task_dir(task.project_id, task.id)
        for sub in ("01_Canva", "02_ChatGPT", "03_HTML_CSS"):
            (task_dir / "03_Designs" / sub).mkdir(parents=True, exist_ok=True)

        outputs: dict[str, str] = {}
        missing_assets: list[str] = []
        warnings: list[str] = []

        # 00_Input
        input_ok = (task_dir / "00_Input" / "confirmed_command.txt").exists()
        outputs["confirmed_command"] = "valid" if input_ok else "missing"
        if not input_ok:
            missing_assets.append("confirmed_command")

        # 01_Research (verify sources.json parses as valid JSON)
        sources_path = task_dir / "01_Research" / "sources.json"
        research_md = task_dir / "01_Research" / "research_report.md"
        research_ok = False
        if research_md.exists() and sources_path.exists():
            try:
                json.loads(sources_path.read_text(encoding="utf-8"))
                research_ok = True
            except json.JSONDecodeError:
                warnings.append("sources.json is not valid JSON.")
        outputs["research_report"] = "valid" if research_ok else "missing"
        if not research_ok:
            missing_assets.append("research_report")

        # 02_Content
        master_md = task_dir / "02_Content" / "master_content.md"
        prompts_md = task_dir / "02_Content" / "design_prompts.md"
        content_ok = master_md.exists() and prompts_md.exists()
        outputs["master_content"] = "valid" if content_ok else "missing"
        if not content_ok:
            missing_assets.append("master_content")

        # 03_Designs (selection-aware)
        spec = (
            ContentTaskSpec.model_validate_json(task.task_input.specification_json)
            if task.task_input and task.task_input.specification_json
            else ContentTaskSpec(niche=task.niche)
        )
        selected_wf_types = spec.selected_design_workflows()
        wf_rows = {
            w.workflow_type: w
            for w in self.db.scalars(select(DesignWorkflow).where(DesignWorkflow.task_id == task.id))
        }

        selected_workflows: list[str] = []
        unselected_workflows: list[str] = []
        completed_workflows: list[str] = []
        failed_workflows: list[str] = []
        pending_user_actions: list[str] = []
        optional_assets: list[str] = []

        design_specs = (
            ("canva", "canva_design", "01_Canva", "canva_design", False),
            ("chatgpt", "chatgpt_image", "02_ChatGPT", "chatgpt_generated_image", False),
            ("html_css", "html_css_design", "03_HTML_CSS", "html_css_design", True),
        )

        for wf_type, deliverable_key, subdir, prefix, needs_src in design_specs:
            if wf_type not in selected_wf_types:
                unselected_workflows.append(deliverable_key)
                optional_assets.append(deliverable_key)
                outputs[deliverable_key] = "unselected"
                continue

            selected_workflows.append(deliverable_key)
            design_dir = task_dir / "03_Designs" / subdir
            img = self._find_design_image(design_dir, prefix)
            src_ok = True
            if needs_src:
                src_ok = (design_dir / "design.html").exists() and (design_dir / "style.css").exists()

            wf_row = wf_rows.get(wf_type)
            if img and src_ok:
                ok, meta = validate_image_file(img)
                if ok:
                    outputs[deliverable_key] = "valid"
                    completed_workflows.append(deliverable_key)
                else:
                    outputs[deliverable_key] = "invalid"
                    warnings.append(f"{deliverable_key} image invalid: {meta.get('error')}")
                    missing_assets.append(deliverable_key)
                    if wf_row and wf_row.status == "failed":
                        failed_workflows.append(deliverable_key)
            elif wf_row and wf_row.status == "failed":
                outputs[deliverable_key] = "failed"
                failed_workflows.append(deliverable_key)
                missing_assets.append(deliverable_key)
                warnings.append(f"{deliverable_key} workflow failed: {wf_row.error_message or 'render failed'}")
            else:
                outputs[deliverable_key] = "missing"
                missing_assets.append(deliverable_key)
                if wf_type in ("canva", "chatgpt"):
                    pending_user_actions.append(deliverable_key)

        all_selected_valid = bool(selected_workflows) and all(
            outputs.get(k) == "valid" for k in selected_workflows
        )
        if research_ok and content_ok and all_selected_valid and not missing_assets:
            overall_status = "completed"
        elif research_ok and content_ok and completed_workflows:
            overall_status = "partially_completed"
        elif failed_workflows and not pending_user_actions:
            overall_status = "failed"
        else:
            overall_status = "waiting_for_user"

        exported_at = utc_now_iso()
        report = QualityReportOutput(
            task_id=task.id,
            overall_status=overall_status,  # type: ignore[arg-type]
            outputs=outputs,
            selected_workflows=selected_workflows,
            unselected_workflows=unselected_workflows,
            completed_workflows=completed_workflows,
            failed_workflows=failed_workflows,
            pending_user_actions=pending_user_actions,
            missing_assets=missing_assets,
            optional_assets=optional_assets,
            warnings=warnings,
            exported_at=exported_at,
        )

        report_dir = task_dir / "04_Final_Report"
        self._atomic_write_json(
            report_dir / "output_summary.json",
            {
                "task_id": task.id,
                "project_id": task.project_id,
                "status": overall_status,
                "outputs": outputs,
                "selected_workflows": selected_workflows,
                "unselected_workflows": unselected_workflows,
                "completed_workflows": completed_workflows,
                "failed_workflows": failed_workflows,
                "pending_user_actions": pending_user_actions,
                "missing_assets": missing_assets,
                "optional_assets": optional_assets,
                "exported_at": exported_at,
            },
        )
        self._atomic_write_json(report_dir / "quality_report.json", report.model_dump())

        manifest_files = self.list_task_files(task.id)
        self._atomic_write_json(
            report_dir / "export_manifest.json",
            {
                "task_id": task.id,
                "project_id": task.project_id,
                "status": overall_status,
                "selected_workflows": selected_workflows,
                "unselected_workflows": unselected_workflows,
                "completed_workflows": completed_workflows,
                "failed_workflows": failed_workflows,
                "pending_user_actions": pending_user_actions,
                "missing_assets": missing_assets,
                "optional_assets": optional_assets,
                "exported_at": exported_at,
                "file_count": len(manifest_files),
                "files": manifest_files,
            },
        )

        qr_bytes = (report_dir / "quality_report.json").read_bytes()
        qr_rel = f"projects/project_{task.project_id}/tasks/task_{task.id}/04_Final_Report/quality_report.json"
        qr_asset = self.db.scalar(select(Asset).where(Asset.task_id == task.id, Asset.relative_path == qr_rel))
        if not qr_asset:
            qr_asset = Asset(
                project_id=task.project_id,
                task_id=task.id,
                asset_type="quality_report",
                original_filename="quality_report.json",
                stored_filename="quality_report.json",
                relative_path=qr_rel,
                mime_type="application/json",
                extension=".json",
                file_size_bytes=len(qr_bytes),
                sha256=hashlib.sha256(qr_bytes).hexdigest(),
                origin="generated",
                validation_status="valid",
            )
            self.db.add(qr_asset)
            self.db.flush()
        else:
            qr_asset.file_size_bytes = len(qr_bytes)
            qr_asset.sha256 = hashlib.sha256(qr_bytes).hexdigest()

        export_row = Export(
            task_id=task.id,
            status=overall_status,
            export_path=f"projects/project_{task.project_id}/tasks/task_{task.id}/04_Final_Report",
            summary_json=report.model_dump_json(),
            quality_report_asset_id=qr_asset.id,
            started_at=started_at,
            completed_at=utc_now_iso(),
        )
        self.db.add(export_row)

        task.status = overall_status
        task.current_stage = "final_output"
        if overall_status == "completed":
            task.completed_at = utc_now_iso()
        else:
            task.completed_at = None

        self.db.add(
            WorkflowEvent(
                task_id=task.id,
                event_type="export.completed",
                status=overall_status,
                details_json=json.dumps({"missing_assets": missing_assets, "file_count": len(manifest_files)}),
            )
        )
        self.db.commit()

        return {
            "export_id": export_row.id,
            "task_id": task.id,
            "status": overall_status,
            "quality_report": report.model_dump(),
            "file_count": len(manifest_files),
        }

    def get_quality_report(self, task_id: str) -> dict | None:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")
        task_dir = self.workspace.ensure_task_dir(task.project_id, task.id)
        qr_path = task_dir / "04_Final_Report" / "quality_report.json"
        if not qr_path.exists():
            return None
        return json.loads(qr_path.read_text(encoding="utf-8"))
