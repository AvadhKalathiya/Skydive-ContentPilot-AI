from app.core.config import Settings
from app.models.entities import utc_now_iso
from app.schemas.agents import AgentResult
from app.services.intent_service import IntentService


async def run_a02_intent(
    task_id: str,
    command_text: str,
    settings: Settings,
) -> AgentResult:
    """A02: Extract structured ContentTaskSpec from user command and flag missing info."""
    started_at = utc_now_iso()
    service = IntentService(settings)
    extraction = await service.extract_intent(command_text)

    warnings = [extraction.warning] if extraction.warning else []
    return AgentResult(
        task_id=task_id,
        agent_id="A02",
        status="waiting_for_user",
        output={
            "specification": extraction.specification.model_dump(),
            "missing_fields": extraction.missing_fields,
            "clarification_question": extraction.clarification_question,
            "used_ollama": extraction.used_ollama,
        },
        warnings=warnings,
        started_at=started_at,
        completed_at=utc_now_iso(),
    )
