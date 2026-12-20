from typing import Any, Literal
from pydantic import BaseModel, Field


class AgentResult(BaseModel):
    task_id: str
    agent_id: Literal["A01", "A02", "A03", "A04", "A05", "A06", "A07", "A08"]
    status: Literal[
        "pending",
        "running",
        "waiting_for_user",
        "completed",
        "partially_completed",
        "failed",
        "skipped",
        "cancelled",
    ]
    output: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    started_at: str
    completed_at: str


class ResearchSourceSchema(BaseModel):
    source_id: str
    title: str
    url: str
    domain: str
    published_at: str | None = None
    retrieved_at: str
    source_type: str = "rss"
    summary: str = ""


class ResearchFindingSchema(BaseModel):
    source_id: str
    finding_text: str
    relevance: Literal["low", "medium", "high"] = "medium"
    confidence_note: str | None = None


class CandidateTopicSchema(BaseModel):
    topic: str
    relevance: Literal["low", "medium", "high"] = "medium"
    reason: str
    source_ids: list[str] = Field(default_factory=list)


class ResearchOutput(BaseModel):
    task_id: str
    research_status: Literal["completed", "limited_evidence", "failed"]
    region: str
    period: str
    candidate_topics: list[CandidateTopicSchema] = Field(default_factory=list)
    recommended_topic: str
    sources: list[ResearchSourceSchema] = Field(default_factory=list)
    findings: list[ResearchFindingSchema] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class MasterContentBrief(BaseModel):
    selected_topic: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    headline: str = Field(min_length=1)
    hook: str = Field(min_length=1)
    verified_facts: list[str] = Field(default_factory=list)
    ai_interpretation: list[str] = Field(default_factory=list)
    key_points: list[str] = Field(default_factory=list)
    linkedin_post: str = Field(min_length=1)
    instagram_caption: str = Field(min_length=1)
    hashtags: list[str] = Field(default_factory=list)
    call_to_action: str = Field(min_length=1)
    source_ids: list[str] = Field(default_factory=list)


class HtmlCssContentSchema(BaseModel):
    title: str = Field(min_length=1)
    subtitle: str = Field(default="")
    supporting_text: str = Field(default="")
    call_to_action: str = Field(default="")


class CanvaDesignBriefSchema(BaseModel):
    headline: str
    layout: str
    colors: list[str] = Field(default_factory=list)
    instructions: str


class DesignPromptsOutput(BaseModel):
    visual_direction: str
    canva_design_brief: CanvaDesignBriefSchema
    chatgpt_image_prompt: str = Field(min_length=10)
    html_css_content: HtmlCssContentSchema
    dimensions: dict[str, list[int]] = Field(
        default_factory=lambda: {
            "canva": [1080, 1080],
            "chatgpt": [1080, 1080],
            "html_css": [1080, 1080],
        }
    )


class DesignWorkflowStateItem(BaseModel):
    workflow_type: Literal["canva", "chatgpt", "html_css"]
    status: Literal[
        "not_started",
        "opened",
        "in_progress",
        "waiting_for_user",
        "asset_imported",
        "validating",
        "completed",
        "failed",
        "skipped",
    ]
    tab_opened: bool = False
    asset_id: str | None = None
    error_message: str | None = None


class HtmlCssRenderOutput(BaseModel):
    status: Literal["completed", "failed"]
    html_path: str | None = None
    css_path: str | None = None
    png_path: str | None = None
    width: int | None = None
    height: int | None = None
    overflow_detected: bool = False
    error_message: str | None = None


class QualityReportOutput(BaseModel):
    task_id: str
    overall_status: Literal["completed", "partially_completed", "waiting_for_user", "failed"]
    outputs: dict[str, str]
    selected_workflows: list[str] = Field(default_factory=list)
    unselected_workflows: list[str] = Field(default_factory=list)
    completed_workflows: list[str] = Field(default_factory=list)
    failed_workflows: list[str] = Field(default_factory=list)
    pending_user_actions: list[str] = Field(default_factory=list)
    missing_assets: list[str] = Field(default_factory=list)
    optional_assets: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    exported_at: str
