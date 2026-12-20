from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


CONTENT_DELIVERABLES = ("research_report", "linkedin_post", "instagram_caption")
DESIGN_DELIVERABLES = ("canva_design", "chatgpt_image", "html_css_design")
SUPPORTED_DELIVERABLES = CONTENT_DELIVERABLES + DESIGN_DELIVERABLES
DELIVERABLE_TO_WORKFLOW = {
    "canva_design": "canva",
    "chatgpt_image": "chatgpt",
    "html_css_design": "html_css",
}
WORKFLOW_TO_DELIVERABLE = {v: k for k, v in DELIVERABLE_TO_WORKFLOW.items()}


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    default_niche: str | None = Field(default=None, max_length=150)
    default_language: str = Field(default="English", max_length=50)


class ProjectOut(BaseModel):
    id: str
    name: str
    slug: str
    description: str | None = None
    default_niche: str | None = None
    default_language: str
    workspace_path: str
    status: str
    created_at: str
    updated_at: str
    task_count: int = 0


class ContentTaskSpec(BaseModel):
    niche: str = Field(min_length=1, max_length=150)
    topic: str | None = Field(default=None, max_length=250)
    topic_discovery: bool = False
    region: str = Field(default="Global", max_length=100)
    research_period: str = Field(default="Last 7 days", max_length=80)
    audience: str = Field(default="Technology professionals", max_length=150)
    platforms: list[Literal["LinkedIn", "Instagram"]] = Field(default_factory=lambda: ["LinkedIn", "Instagram"])
    language: str = Field(default="English", max_length=50)
    tone: str = Field(default="Professional", max_length=80)
    deliverables: list[str] = Field(
        default_factory=lambda: [
            "research_report",
            "linkedin_post",
            "instagram_caption",
            "canva_design",
            "chatgpt_image",
            "html_css_design",
        ]
    )
    approval_required: bool = True

    @field_validator("deliverables")
    @classmethod
    def validate_deliverables(cls, value: list[str]) -> list[str]:
        deduped: list[str] = []
        invalid: list[str] = []
        for item in value:
            cleaned = item.strip()
            if cleaned not in SUPPORTED_DELIVERABLES:
                invalid.append(cleaned)
                continue
            if cleaned not in deduped:
                deduped.append(cleaned)
        if invalid:
            raise ValueError(f"Unsupported deliverable(s): {', '.join(invalid)}")
        if not any(item in DESIGN_DELIVERABLES for item in deduped):
            raise ValueError(
                "At least one design workflow (canva_design, chatgpt_image, or html_css_design) must be selected."
            )
        return deduped

    def selected_design_workflows(self) -> set[str]:
        return {DELIVERABLE_TO_WORKFLOW[item] for item in self.deliverables if item in DELIVERABLE_TO_WORKFLOW}

    def selected_design_deliverables(self) -> list[str]:
        return [item for item in DESIGN_DELIVERABLES if item in self.deliverables]


class TaskCreate(BaseModel):
    project_id: str | None = None
    input_mode: Literal["voice", "text"] = "text"
    command_text: str = Field(min_length=1, max_length=4000)
    transcript: str | None = None
    title: str | None = Field(default=None, max_length=250)


class TaskIntentConfirmRequest(BaseModel):
    confirmed_command: str = Field(min_length=1, max_length=4000)
    specification: ContentTaskSpec


class TaskOut(BaseModel):
    id: str
    project_id: str
    title: str
    niche: str
    selected_topic: str | None = None
    region: str | None = None
    research_period: str | None = None
    platforms: list[str]
    language: str
    tone: str | None = None
    status: str
    current_stage: str | None = None
    error_summary: str | None = None
    input_mode: str | None = None
    transcript: str | None = None
    confirmed_command: str | None = None
    specification: ContentTaskSpec | None = None
    intent_confirmed: bool = False
    missing_fields: list[str] = Field(default_factory=list)
    clarification_question: str | None = None
    created_at: str
    updated_at: str


class VoiceTranscribeResponse(BaseModel):
    transcript: str
    language: str
    duration_seconds: float | None = None
    status: Literal["completed", "empty", "failed"]
    requires_user_correction: bool = False
    warning: str | None = None


class WorkflowEventOut(BaseModel):
    id: str
    task_id: str
    event_type: str
    status: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: str


class BrandSettingsSchema(BaseModel):
    brand_name: str = "Skydive ContentPilot AI"
    primary_color: str = "#2563EB"
    secondary_color: str = "#172033"
    background_color: str = "#FFFFFF"
    font_family: str = "Inter"
    default_dimensions: str = "1080x1080"
    default_platform: str = "LinkedIn"
    preferred_language: str = "English"
    default_tone: str = "Professional"


class HealthResponse(BaseModel):
    status: str
    app_env: str
    database: str
    stt_provider: str
    llm_provider: str
    ollama_available: bool
    ollama_model: str
    paid_apis_enabled: bool
