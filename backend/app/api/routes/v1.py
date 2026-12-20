import asyncio
import json
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.agents.a07_html_css import ImageFormat, TemplateId, run_a07_html_css
from app.browser import get_browser_manager
from app.browser.browser_manager import BrowserNavigationError, TabType
from app.browser.design_workspaces import DesignWorkspaceCoordinator
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.paths import WorkspaceManager
from app.core.startup import run_preflight_checks
from app.models.entities import Asset, ContentOutput, DesignWorkflow, ResearchFinding, ResearchSource, Task
from app.schemas.agents import HtmlCssContentSchema
from app.schemas.api import (
    BrandSettingsSchema,
    HealthResponse,
    ProjectCreate,
    ProjectOut,
    TaskCreate,
    TaskIntentConfirmRequest,
    TaskOut,
    VoiceTranscribeResponse,
    WorkflowEventOut,
)
from app.services.asset_service import AssetOverwriteError, AssetService, AssetValidationError
from app.services.comfyui_service import ComfyUIService, ComfyUIUnavailableError
from app.services.intent_service import IntentService
from app.services.output_manager import OutputManager
from app.services.task_service import TaskService
from app.services.transcription_service import (
    AudioValidationError,
    TranscriptionError,
    TranscriptionService,
)
from app.services.workflow_runner import WorkflowRunnerService

router = APIRouter(prefix="/api/v1")


def get_task_service(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> TaskService:
    return TaskService(db, settings)


@router.get("/system/preflight")
async def preflight_route(settings: Annotated[Settings, Depends(get_settings)]):
    return await run_preflight_checks(settings)


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> HealthResponse:
    db.execute(text("SELECT 1"))
    ollama_ok = await IntentService(settings).check_ollama_available()
    paid = any(
        [
            settings.ENABLE_CLOUD_LLM,
            settings.ENABLE_PAID_SEARCH_API,
            settings.ENABLE_PAID_IMAGE_API,
            settings.ENABLE_CLOUD_STORAGE,
        ]
    )
    return HealthResponse(
        status="ok",
        app_env=settings.APP_ENV,
        database="ok",
        stt_provider=settings.STT_PROVIDER,
        llm_provider=settings.LLM_PROVIDER,
        ollama_available=ollama_ok,
        ollama_model=settings.OLLAMA_MODEL,
        paid_apis_enabled=paid,
    )


@router.post("/voice/transcribe", response_model=VoiceTranscribeResponse)
async def transcribe_voice(
    settings: Annotated[Settings, Depends(get_settings)],
    file: UploadFile = File(...),
    language_hint: str = Form(default="en"),
) -> VoiceTranscribeResponse:
    data = await file.read()
    service = TranscriptionService(settings)
    try:
        return await asyncio.to_thread(
            service.transcribe_bytes,
            filename=file.filename or "recording.webm",
            content_type=file.content_type,
            data=data,
            language_hint=language_hint,
        )
    except AudioValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "AUDIO_VALIDATION_FAILED", "message": str(exc)},
        ) from exc
    except TranscriptionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "TRANSCRIPTION_FAILED", "message": str(exc)},
        ) from exc


@router.get("/projects", response_model=list[ProjectOut])
def list_projects(service: Annotated[TaskService, Depends(get_task_service)]) -> list[ProjectOut]:
    service.ensure_default_project()
    return service.list_projects()


@router.post("/projects", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> ProjectOut:
    project = service.create_project(payload)
    return service.get_project(project.id)  # type: ignore[return-value]


@router.get("/projects/{project_id}", response_model=ProjectOut)
def get_project(
    project_id: str,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> ProjectOut:
    project = service.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail={"code": "PROJECT_NOT_FOUND", "message": "Project not found"})
    return project


@router.get("/tasks", response_model=list[TaskOut])
def list_tasks(
    service: Annotated[TaskService, Depends(get_task_service)],
    project_id: str | None = None,
) -> list[TaskOut]:
    return service.list_tasks(project_id=project_id)


@router.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(
    payload: TaskCreate,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> TaskOut:
    try:
        return await service.create_task(payload)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PROJECT_NOT_FOUND", "message": str(exc)},
        ) from exc


@router.post("/projects/{project_id}/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_project_task(
    project_id: str,
    payload: TaskCreate,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> TaskOut:
    payload.project_id = project_id
    return await create_task(payload, service)


@router.get("/tasks/{task_id}", response_model=TaskOut)
def get_task(
    task_id: str,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> TaskOut:
    task = service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    return task


@router.post("/tasks/{task_id}/confirm-intent", response_model=TaskOut)
def confirm_intent(
    task_id: str,
    payload: TaskIntentConfirmRequest,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> TaskOut:
    task = service.confirm_intent(task_id, payload)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    return task


@router.get("/tasks/{task_id}/events/list", response_model=list[WorkflowEventOut])
def get_task_events_list(
    task_id: str,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> list[WorkflowEventOut]:
    if not service.get_task(task_id):
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    return service.list_events(task_id)


@router.get("/tasks/{task_id}/events")
async def stream_task_events(
    task_id: str,
    service: Annotated[TaskService, Depends(get_task_service)],
):
    if not service.get_task(task_id):
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})

    events = service.list_events(task_id)

    async def event_generator():
        for ev in events:
            yield f"event: {ev.event_type}\ndata: {json.dumps(ev.model_dump())}\n\n"
            await asyncio.sleep(0.01)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get("/settings", response_model=BrandSettingsSchema)
def get_settings_route(
    service: Annotated[TaskService, Depends(get_task_service)],
) -> BrandSettingsSchema:
    return service.get_brand_settings()


@router.put("/settings", response_model=BrandSettingsSchema)
def update_settings_route(
    payload: BrandSettingsSchema,
    service: Annotated[TaskService, Depends(get_task_service)],
) -> BrandSettingsSchema:
    return service.update_brand_settings(payload)


@router.post("/tasks/{task_id}/run-research")
async def run_research_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    runner = WorkflowRunnerService(db, settings)
    try:
        return await runner.run_research_and_content(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": str(exc)}) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=400, detail={"code": "APPROVAL_REQUIRED", "message": str(exc)}) from exc


@router.post("/tasks/{task_id}/approve-content")
async def approve_content_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    runner = WorkflowRunnerService(db, settings)
    try:
        return await runner.approve_content_and_run_designs(task_id)
    except PermissionError as exc:
        raise HTTPException(status_code=409, detail={"code": "INVALID_APPROVAL_STATE", "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": str(exc)}) from exc


class HtmlRenderRequest(BaseModel):
    template_id: TemplateId = "editorial_card"
    width: int = Field(default=1080, ge=300, le=2400)
    height: int = Field(default=1080, ge=300, le=2400)
    output_format: ImageFormat = "png"
    title: str | None = None
    subtitle: str | None = None
    supporting_text: str | None = None
    call_to_action: str | None = None


@router.get("/creative/status")
async def creative_status(settings: Annotated[Settings, Depends(get_settings)]):
    comfy = await ComfyUIService(settings).get_status()
    return {
        "html_css_renderer": {"available": True, "engine": "playwright_chromium"},
        "comfyui": comfy,
        "paid_image_apis_enabled": settings.ENABLE_PAID_IMAGE_API,
    }


@router.post("/tasks/{task_id}/html-design/render")
async def render_html_design_route(
    task_id: str,
    payload: HtmlRenderRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})

    wm = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)
    task_dir = wm.ensure_task_dir(task.project_id, task.id)
    brand = TaskService(db, settings).get_brand_settings()

    content = HtmlCssContentSchema(
        title=payload.title or task.selected_topic or task.title,
        subtitle=payload.subtitle or f"{task.niche} ({task.region or 'Global'})",
        supporting_text=payload.supporting_text or "Generated locally with HTML, CSS, and Playwright.",
        call_to_action=payload.call_to_action or "Skydive ContentPilot AI",
    )
    res = await run_a07_html_css(
        task.id,
        content,
        brand,
        task_dir,
        width=payload.width,
        height=payload.height,
        template_id=payload.template_id,
        output_format=payload.output_format,
    )
    if res.status != "completed":
        raise HTTPException(
            status_code=500,
            detail={"code": "HTML_RENDER_FAILED", "message": "; ".join(res.errors)},
        )

    asset_id = AssetService(db, settings).register_local_html_assets(task, res.output)
    return {"asset_id": asset_id, "render": res.output}


@router.post("/tasks/{task_id}/assets/import")
async def import_asset_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
    workflow_type: str = Form(...),
    confirm_overwrite: bool = Form(default=False),
    file: UploadFile = File(...),
):
    data = await file.read()
    try:
        return AssetService(db, settings).import_design_upload(
            task_id=task_id,
            workflow_type=workflow_type,
            original_filename=file.filename or "upload.png",
            data=data,
            confirm_overwrite=confirm_overwrite,
        )
    except AssetOverwriteError as exc:
        raise HTTPException(
            status_code=409,
            detail={"code": "ASSET_EXISTS_CONFIRM_REQUIRED", "message": str(exc)},
        ) from exc
    except AssetValidationError as exc:
        raise HTTPException(status_code=400, detail={"code": "ASSET_VALIDATION_FAILED", "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": str(exc)}) from exc


@router.post("/tasks/{task_id}/export")
def export_task_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    try:
        return OutputManager(db, settings).export_task_package(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": str(exc)}) from exc


@router.get("/tasks/{task_id}/quality-report")
def get_quality_report_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    try:
        report = OutputManager(db, settings).get_quality_report(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": str(exc)}) from exc
    if not report:
        raise HTTPException(status_code=404, detail={"code": "REPORT_NOT_FOUND", "message": "Quality report not yet generated"})
    return report


@router.get("/tasks/{task_id}/files")
def list_task_files_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    try:
        return OutputManager(db, settings).list_task_files(task_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": str(exc)}) from exc


@router.get("/tasks/{task_id}/research")
def get_task_research_route(task_id: str, db: Annotated[Session, Depends(get_db)]):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    sources = list(db.scalars(select(ResearchSource).where(ResearchSource.task_id == task_id)))
    findings = list(db.scalars(select(ResearchFinding).where(ResearchFinding.task_id == task_id)))
    return {
        "task_id": task_id,
        "selected_topic": task.selected_topic,
        "sources": [
            {
                "id": s.id,
                "title": s.title,
                "url": s.url,
                "domain": s.domain,
                "published_at": s.published_at,
                "retrieved_at": s.retrieved_at,
                "summary": s.summary,
            }
            for s in sources
        ],
        "findings": [
            {
                "id": f.id,
                "source_id": f.source_id,
                "finding_text": f.finding_text,
                "relevance": f.relevance,
            }
            for f in findings
        ],
    }


@router.get("/tasks/{task_id}/content")
def get_task_content_route(task_id: str, db: Annotated[Session, Depends(get_db)]):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    latest = db.scalar(
        select(ContentOutput)
        .where(ContentOutput.task_id == task_id, ContentOutput.content_type == "master")
        .order_by(ContentOutput.version.desc())
    )
    if not latest:
        return {"task_id": task_id, "content": None, "status": "not_started"}
    return {
        "task_id": task_id,
        "version": latest.version,
        "status": latest.status,
        "content": json.loads(latest.content_json) if latest.content_json else None,
    }


class ContentUpdateRequest(BaseModel):
    headline: str = Field(min_length=1)
    hook: str = Field(min_length=1)
    linkedin_post: str = Field(min_length=1)
    instagram_caption: str = Field(min_length=1)
    call_to_action: str = Field(min_length=1)


@router.put("/tasks/{task_id}/content")
def update_task_content_route(
    task_id: str,
    payload: ContentUpdateRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    latest = db.scalar(
        select(ContentOutput)
        .where(ContentOutput.task_id == task_id, ContentOutput.content_type == "master")
        .order_by(ContentOutput.version.desc())
    )
    if not latest or not latest.content_json:
        raise HTTPException(status_code=404, detail={"code": "CONTENT_NOT_FOUND", "message": "No generated content found"})

    data = json.loads(latest.content_json)
    data["headline"] = payload.headline
    data["hook"] = payload.hook
    data["linkedin_post"] = payload.linkedin_post
    data["instagram_caption"] = payload.instagram_caption
    data["call_to_action"] = payload.call_to_action

    if latest.status == "approved":
        latest.status = "superseded"

    new_version = ContentOutput(
        task_id=task_id,
        content_type="master",
        version=latest.version + 1,
        content_text=payload.linkedin_post,
        content_json=json.dumps(data),
        source_ids_json=latest.source_ids_json,
        status="awaiting_approval",
    )
    db.add(new_version)
    db.commit()

    wm = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)
    task_dir = wm.ensure_task_dir(task.project_id, task.id)
    content_dir = task_dir / "02_Content"
    content_dir.mkdir(parents=True, exist_ok=True)
    (content_dir / "linkedin_post.md").write_text(payload.linkedin_post, encoding="utf-8")
    (content_dir / "instagram_caption.md").write_text(payload.instagram_caption, encoding="utf-8")

    return {"task_id": task_id, "version": new_version.version, "status": new_version.status, "content": data}


@router.get("/tasks/{task_id}/design-prompts")
def get_design_prompts_route(task_id: str, db: Annotated[Session, Depends(get_db)]):
    if not db.get(Task, task_id):
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    wfs = list(db.scalars(select(DesignWorkflow).where(DesignWorkflow.task_id == task_id)))
    out: dict = {}
    for w in wfs:
        out[w.workflow_type] = json.loads(w.instructions_json) if w.instructions_json else None
    return out


@router.get("/tasks/{task_id}/assets/{asset_id}/preview")
def get_asset_preview_route(
    task_id: str,
    asset_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    asset = db.get(Asset, asset_id)
    if not asset or asset.task_id != task_id:
        raise HTTPException(status_code=404, detail={"code": "ASSET_NOT_FOUND", "message": "Asset not found"})
    wm = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)
    try:
        full_path = wm.resolve_safe_path(asset.relative_path)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"code": "INVALID_PATH", "message": str(exc)}) from exc

    preview_candidates = [
        full_path.parent / "preview_thumb.png",
        full_path.parent / "canva_preview.png",
        full_path.parent / "chatgpt_preview.png",
        full_path,
    ]
    for cand in preview_candidates:
        if cand.exists() and cand.is_file():
            return FileResponse(cand)
    raise HTTPException(status_code=404, detail={"code": "FILE_NOT_FOUND", "message": "Asset file missing on disk"})


@router.get("/tasks/{task_id}/assets")
def list_task_assets(task_id: str, db: Annotated[Session, Depends(get_db)]):
    assets = list(db.scalars(select(Asset).where(Asset.task_id == task_id).order_by(Asset.created_at.desc())))
    return [
        {
            "id": a.id,
            "asset_type": a.asset_type,
            "original_filename": a.original_filename,
            "stored_filename": a.stored_filename,
            "mime_type": a.mime_type,
            "width": a.width,
            "height": a.height,
            "file_size_bytes": a.file_size_bytes,
            "sha256": a.sha256,
            "validation_status": a.validation_status,
        }
        for a in assets
    ]


@router.get("/tasks/{task_id}/design-workflows")
def list_design_workflows(task_id: str, db: Annotated[Session, Depends(get_db)]):
    wfs = list(db.scalars(select(DesignWorkflow).where(DesignWorkflow.task_id == task_id)))
    return [
        {
            "id": w.id,
            "workflow_type": w.workflow_type,
            "status": w.status,
            "asset_id": w.asset_id,
            "error_message": w.error_message,
            "updated_at": w.updated_at,
        }
        for w in wfs
    ]


class ComfyGenerateRequest(BaseModel):
    prompt: str = Field(min_length=3)
    width: int = Field(default=1080, ge=512, le=2048)
    height: int = Field(default=1080, ge=512, le=2048)


@router.post("/tasks/{task_id}/comfyui/generate")
async def generate_comfyui_route(
    task_id: str,
    payload: ComfyGenerateRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    task = db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    wm = WorkspaceManager(settings.workspace_root_path, settings.temp_root_path)
    task_dir = wm.ensure_task_dir(task.project_id, task.id)
    out_path = task_dir / "03_Designs" / "04_ComfyUI" / "comfyui_generated.png"
    try:
        return await ComfyUIService(settings).generate_image(
            prompt=payload.prompt,
            width=payload.width,
            height=payload.height,
            output_path=out_path,
        )
    except ComfyUIUnavailableError as exc:
        raise HTTPException(
            status_code=503,
            detail={"code": "COMFYUI_UNAVAILABLE", "message": str(exc)},
        ) from exc


class BrowserTabOpenRequest(BaseModel):
    tab_type: TabType
    url: str | None = None
    headless: bool | None = None


@router.post("/tasks/{task_id}/browser/start")
async def start_browser_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    if not db.get(Task, task_id):
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    return await get_browser_manager(settings).start_session()


@router.get("/tasks/{task_id}/browser/tabs")
def get_browser_tabs_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    if not db.get(Task, task_id):
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    return get_browser_manager(settings).get_tabs(task_id)


@router.post("/tasks/{task_id}/browser/tabs/open")
async def open_browser_tab_route(
    task_id: str,
    payload: BrowserTabOpenRequest,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    bm = get_browser_manager(settings)
    if payload.tab_type in ("canva", "chatgpt"):
        coord = DesignWorkspaceCoordinator(db, settings, bm)
        try:
            return await coord.open_external_workspace(
                task_id,
                payload.tab_type,
                target_url=payload.url,
                headless=payload.headless,
            )
        except BrowserNavigationError as exc:
            raise HTTPException(status_code=400, detail={"code": "INVALID_URL", "message": str(exc)}) from exc
        except ValueError as exc:
            raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": str(exc)}) from exc

    if not db.get(Task, task_id):
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    if not payload.url:
        raise HTTPException(status_code=400, detail={"code": "URL_REQUIRED", "message": "URL is required for local_preview"})
    try:
        tab = await bm.open_tab(task_id, "local_preview", payload.url, headless=payload.headless)
        return {"workflow_status": tab.status, "tab": tab.to_dict()}
    except BrowserNavigationError as exc:
        raise HTTPException(status_code=400, detail={"code": "INVALID_URL", "message": str(exc)}) from exc


@router.post("/tasks/{task_id}/browser/stop")
async def stop_browser_route(
    task_id: str,
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    if not db.get(Task, task_id):
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": "Task not found"})
    return await get_browser_manager(settings).stop_session()


@router.post("/tasks/{task_id}/design-workflows/{workflow_type}/skip")
def skip_design_workflow_route(
    task_id: str,
    workflow_type: Literal["canva", "chatgpt", "html_css"],
    db: Annotated[Session, Depends(get_db)],
    settings: Annotated[Settings, Depends(get_settings)],
):
    coord = DesignWorkspaceCoordinator(db, settings, get_browser_manager(settings))
    try:
        return coord.skip_workflow(task_id, workflow_type)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND", "message": str(exc)}) from exc

