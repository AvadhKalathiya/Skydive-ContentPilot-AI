from app.core.config import Settings
from app.models.entities import utc_now_iso
from app.schemas.agents import AgentResult
from app.services.transcription_service import (
    AudioValidationError,
    TranscriptionError,
    TranscriptionService,
)


def run_a01_voice(
    task_id: str,
    settings: Settings,
    command_text: str | None = None,
    audio_bytes: bytes | None = None,
    filename: str = "recording.webm",
    content_type: str | None = "audio/webm",
    language_hint: str = "en",
) -> AgentResult:
    """A01: Validate voice/text input and transcribe audio locally with faster-whisper."""
    started_at = utc_now_iso()

    if audio_bytes is not None:
        service = TranscriptionService(settings)
        try:
            res = service.transcribe_bytes(
                filename=filename,
                content_type=content_type,
                data=audio_bytes,
                language_hint=language_hint,
            )
            return AgentResult(
                task_id=task_id,
                agent_id="A01",
                status="waiting_for_user" if res.requires_user_correction else "completed",
                output=res.model_dump(),
                warnings=[res.warning] if res.warning else [],
                started_at=started_at,
                completed_at=utc_now_iso(),
            )
        except (AudioValidationError, TranscriptionError) as exc:
            return AgentResult(
                task_id=task_id,
                agent_id="A01",
                status="failed",
                errors=[str(exc)],
                started_at=started_at,
                completed_at=utc_now_iso(),
            )

    cleaned = (command_text or "").strip()
    if not cleaned:
        return AgentResult(
            task_id=task_id,
            agent_id="A01",
            status="failed",
            errors=["No voice audio or text command was provided."],
            started_at=started_at,
            completed_at=utc_now_iso(),
        )

    return AgentResult(
        task_id=task_id,
        agent_id="A01",
        status="completed",
        output={
            "transcript": cleaned,
            "language": language_hint,
            "status": "completed",
            "requires_user_correction": False,
        },
        started_at=started_at,
        completed_at=utc_now_iso(),
    )
