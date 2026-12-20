from app.models.entities import utc_now_iso
from app.schemas.agents import AgentResult, DesignWorkflowStateItem


def run_a06_workflow_controller(
    task_id: str,
    content_approved: bool,
    existing_statuses: dict[str, dict] | None = None,
) -> AgentResult:
    """A06: Coordinate Canva, ChatGPT (user-assisted), and HTML/CSS workflow states truthfully."""
    started_at = utc_now_iso()
    if not content_approved:
        return AgentResult(
            task_id=task_id,
            agent_id="A06",
            status="waiting_for_user",
            warnings=["Master content brief must be approved before launching design workflows."],
            started_at=started_at,
            completed_at=utc_now_iso(),
        )

    existing = existing_statuses or {}

    def _keep_or_init(wf_type: str, default_status: str) -> DesignWorkflowStateItem:
        prev = existing.get(wf_type)
        if prev and prev.get("status") in {"asset_imported", "completed", "skipped"}:
            return DesignWorkflowStateItem.model_validate(prev)
        return DesignWorkflowStateItem(
            workflow_type=wf_type,  # type: ignore[arg-type]
            status=default_status,  # type: ignore[arg-type]
            tab_opened=bool(prev.get("tab_opened")) if prev else False,
            asset_id=prev.get("asset_id") if prev else None,
        )

    workflows = {
        "canva": _keep_or_init("canva", "waiting_for_user").model_dump(),
        "chatgpt": _keep_or_init("chatgpt", "waiting_for_user").model_dump(),
        "html_css": _keep_or_init("html_css", "in_progress").model_dump(),
    }

    return AgentResult(
        task_id=task_id,
        agent_id="A06",
        status="completed",
        output={"workflows": workflows},
        started_at=started_at,
        completed_at=utc_now_iso(),
    )
