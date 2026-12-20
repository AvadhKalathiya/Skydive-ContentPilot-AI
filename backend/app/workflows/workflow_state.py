from typing import Any, TypedDict


class ContentWorkflowState(TypedDict, total=False):
    project_id: str
    task_id: str
    task_dir: str
    input_mode: str
    command_text: str
    transcript: str
    intent: dict[str, Any]
    intent_confirmed: bool
    research_results: dict[str, Any]
    master_content: dict[str, Any]
    content_approved: bool
    brand_settings: dict[str, Any]
    design_prompts: dict[str, Any]
    design_workflow_status: dict[str, Any]
    html_render_result: dict[str, Any]
    quality_report: dict[str, Any]
    agent_results: list[dict[str, Any]]
    errors: list[str]
    current_stage: str
    overall_status: str
