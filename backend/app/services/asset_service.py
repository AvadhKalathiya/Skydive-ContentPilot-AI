import hashlib
import json
import os
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageStat
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.a07_html_css import generate_preview_thumbnail
from app.core.config import Settings
from app.core.paths import WorkspaceManager, sanitize_filename
from app.models.entities import Asset, AssetValidation, DesignWorkflow, Task, utc_now_iso
from app.schemas.api import ContentTaskSpec

ALLOWED_FORMATS = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
MAX_PIXELS = 8000 * 8000


class AssetValidationError(ValueError):
    """Raised when an uploaded or generated asset fails integrity/Pillow checks."""


class AssetOverwriteError(ValueError):
    """Raised when replacing an existing asset without explicit user confirmation."""


class AssetService:
    """Handles atomic asset storage, Pillow validation, SHA-256 duplicate checks, and previews."""

    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.workspace = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)

    def validate_and_inspect_image(self, file_path: Path) -> dict:
        if not file_path.exists():
            raise AssetValidationError("File does not exist.")
        raw = file_path.read_bytes()
        if not raw:
            raise AssetValidationError("Uploaded image file is empty.")
        if len(raw) > self.settings.max_upload_bytes:
            raise AssetValidationError(f"File exceeds {self.settings.MAX_UPLOAD_MB} MB limit.")

        sha256 = hashlib.sha256(raw).hexdigest()
        try:
            with Image.open(file_path) as img:
                img.verify()
            with Image.open(file_path) as img:
                fmt = (img.format or "").upper()
                width, height = img.size
                if width * height > MAX_PIXELS:
                    raise AssetValidationError("Image pixel dimensions exceed safety limit.")
                stddev = sum(ImageStat.Stat(img.convert("RGB")).stddev) / 3.0
        except AssetValidationError:
            raise
        except Exception as exc:
            raise AssetValidationError(f"Corrupted or invalid image file: {exc}") from exc

        if fmt not in ALLOWED_FORMATS:
            raise AssetValidationError(f"Unsupported image format '{fmt}'. Accepted: PNG, JPEG, WebP.")

        warnings: list[str] = []
        if stddev < 1.0:
            warnings.append("Image appears nearly uniform/blank.")

        return {
            "format": fmt,
            "mime_type": ALLOWED_FORMATS[fmt],
            "extension": f".{'jpg' if fmt == 'JPEG' else fmt.lower()}",
            "width": width,
            "height": height,
            "size_bytes": len(raw),
            "sha256": sha256,
            "warnings": warnings,
        }

    def import_design_upload(
        self,
        task_id: str,
        workflow_type: str,
        original_filename: str,
        data: bytes,
        confirm_overwrite: bool = False,
    ) -> dict:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")
        if workflow_type not in ("canva", "chatgpt"):
            raise AssetValidationError("workflow_type must be 'canva' or 'chatgpt'.")
        if task.task_input and task.task_input.specification_json:
            spec = ContentTaskSpec.model_validate_json(task.task_input.specification_json)
            if workflow_type not in spec.selected_design_workflows():
                raise AssetValidationError(
                    f"Cannot import asset for unselected workflow '{workflow_type}'."
                )

        task_dir = self.workspace.ensure_task_dir(task.project_id, task.id)
        self.workspace.temp_root.mkdir(parents=True, exist_ok=True)
        temp_file = self.workspace.temp_root / f"upload_{uuid4().hex[:12]}.tmp"
        temp_file.write_bytes(data)

        try:
            meta = self.validate_and_inspect_image(temp_file)
            duplicate = self.db.scalar(
                select(Asset).where(Asset.task_id == task_id, Asset.sha256 == meta["sha256"])
            )

            sub_dir = "01_Canva" if workflow_type == "canva" else "02_ChatGPT"
            target_name = f"{workflow_type}_design{meta['extension']}" if workflow_type == "canva" else f"chatgpt_generated_image{meta['extension']}"
            final_dir = task_dir / "03_Designs" / sub_dir
            final_dir.mkdir(parents=True, exist_ok=True)
            final_path = final_dir / target_name

            if final_path.exists():
                if not confirm_overwrite:
                    raise AssetOverwriteError(
                        f"An asset already exists for '{workflow_type}'. Confirm replacement to overwrite or archive the previous file."
                    )
                archive_dir = final_dir / "archive"
                archive_dir.mkdir(parents=True, exist_ok=True)
                archived_name = f"{uuid4().hex[:8]}_{final_path.name}"
                os.replace(final_path, archive_dir / archived_name)

            os.replace(temp_file, final_path)

            preview_path = final_dir / f"{workflow_type}_preview.png"
            generate_preview_thumbnail(final_path, preview_path)

            rel_path = f"projects/project_{task.project_id}/tasks/task_{task.id}/03_Designs/{sub_dir}/{target_name}"
            wf = self.db.scalar(
                select(DesignWorkflow).where(
                    DesignWorkflow.task_id == task.id, DesignWorkflow.workflow_type == workflow_type
                )
            )
            if not wf:
                wf = DesignWorkflow(task_id=task.id, workflow_type=workflow_type, status="completed")
                self.db.add(wf)
                self.db.flush()

            existing_asset = self.db.scalar(
                select(Asset).where(Asset.task_id == task.id, Asset.relative_path == rel_path)
            )
            if existing_asset:
                asset = existing_asset
                asset.original_filename = sanitize_filename(original_filename)
                asset.mime_type = meta["mime_type"]
                asset.extension = meta["extension"]
                asset.file_size_bytes = meta["size_bytes"]
                asset.sha256 = meta["sha256"]
                asset.width = meta["width"]
                asset.height = meta["height"]
                asset.validation_status = "valid"
            else:
                asset = Asset(
                    project_id=task.project_id,
                    task_id=task.id,
                    design_workflow_id=wf.id,
                    asset_type=f"{workflow_type}_image",
                    original_filename=sanitize_filename(original_filename),
                    stored_filename=target_name,
                    relative_path=rel_path,
                    mime_type=meta["mime_type"],
                    extension=meta["extension"],
                    file_size_bytes=meta["size_bytes"],
                    sha256=meta["sha256"],
                    width=meta["width"],
                    height=meta["height"],
                    origin="user_upload",
                    validation_status="valid",
                )
                self.db.add(asset)
                self.db.flush()

            wf.status = "completed"
            wf.asset_id = asset.id
            wf.completed_at = utc_now_iso()

            self.db.add(
                AssetValidation(
                    asset_id=asset.id,
                    status="warning" if meta["warnings"] else "passed",
                    checks_json=json.dumps({"format": meta["format"], "width": meta["width"], "height": meta["height"]}),
                    warnings_json=json.dumps(meta["warnings"]),
                )
            )
            self.db.commit()
            self.db.refresh(asset)

            return {
                "asset_id": asset.id,
                "workflow_type": workflow_type,
                "stored_filename": asset.stored_filename,
                "width": asset.width,
                "height": asset.height,
                "sha256": asset.sha256,
                "validation_status": asset.validation_status,
                "duplicate_detected": duplicate is not None,
                "warnings": meta["warnings"],
            }
        finally:
            if temp_file.exists():
                try:
                    os.remove(temp_file)
                except OSError:
                    pass

    def register_local_html_assets(
        self,
        task: Task,
        render_output: dict,
    ) -> str:
        """Persist Asset and AssetValidation rows for A07 HTML/CSS output."""
        rel_png = f"projects/project_{task.project_id}/tasks/task_{task.id}/{render_output['png_path']}"
        full_png = self.workspace.resolve_safe_path(rel_png)
        meta = self.validate_and_inspect_image(full_png)

        wf = self.db.scalar(
            select(DesignWorkflow).where(DesignWorkflow.task_id == task.id, DesignWorkflow.workflow_type == "html_css")
        )
        if not wf:
            wf = DesignWorkflow(task_id=task.id, workflow_type="html_css", status="completed")
            self.db.add(wf)
            self.db.flush()

        existing = self.db.scalar(select(Asset).where(Asset.task_id == task.id, Asset.relative_path == rel_png))
        if existing:
            asset = existing
            asset.file_size_bytes = meta["size_bytes"]
            asset.sha256 = meta["sha256"]
            asset.width = meta["width"]
            asset.height = meta["height"]
            asset.validation_status = "valid"
        else:
            asset = Asset(
                project_id=task.project_id,
                task_id=task.id,
                design_workflow_id=wf.id,
                asset_type="html_css_image",
                original_filename=full_png.name,
                stored_filename=full_png.name,
                relative_path=rel_png,
                mime_type=meta["mime_type"],
                extension=meta["extension"],
                file_size_bytes=meta["size_bytes"],
                sha256=meta["sha256"],
                width=meta["width"],
                height=meta["height"],
                origin="generated",
                validation_status="valid",
            )
            self.db.add(asset)
            self.db.flush()

        wf.status = "completed"
        wf.asset_id = asset.id
        wf.completed_at = utc_now_iso()

        self.db.add(
            AssetValidation(
                asset_id=asset.id,
                status="warning" if render_output.get("overflow_detected") else "passed",
                checks_json=json.dumps({"format": meta["format"], "width": meta["width"], "height": meta["height"]}),
                warnings_json=json.dumps(["Text overflow detected"] if render_output.get("overflow_detected") else []),
            )
        )
        self.db.commit()
        return asset.id
