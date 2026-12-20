import logging
import os
import threading
import time
from pathlib import Path
from uuid import uuid4

from app.core.config import Settings
from app.core.paths import sanitize_filename
from app.schemas.api import VoiceTranscribeResponse

logger = logging.getLogger(__name__)

ALLOWED_AUDIO_EXTENSIONS = {".webm", ".wav", ".ogg", ".mp3", ".m4a", ".mp4"}
ALLOWED_AUDIO_MIME_PREFIXES = (
    "audio/",
    "video/webm",
    "application/ogg",
    "application/octet-stream",
)


class AudioValidationError(ValueError):
    """Raised when uploaded audio fails size, format, or emptiness validation."""


class TranscriptionError(RuntimeError):
    """Raised when local speech-to-text fails."""


_MODEL_CACHE_LOCK = threading.Lock()
_MODEL_CACHE: dict[tuple[str, str, str], object] = {}


class TranscriptionService:
    """Local speech-to-text service backed by faster-whisper (zero paid API)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None

    def validate_audio(self, filename: str, content_type: str | None, data: bytes) -> str:
        if not data:
            raise AudioValidationError("Audio recording is empty. Please record again or type your command.")
        if len(data) > self.settings.max_upload_bytes:
            raise AudioValidationError(
                f"Audio file exceeds the {self.settings.MAX_UPLOAD_MB} MB upload limit."
            )

        safe_name = sanitize_filename(filename or "recording.webm")
        ext = Path(safe_name).suffix.lower()
        if ext not in ALLOWED_AUDIO_EXTENSIONS:
            raise AudioValidationError(
                f"Unsupported audio format '{ext or 'unknown'}'. Supported formats: {', '.join(sorted(ALLOWED_AUDIO_EXTENSIONS))}."
            )

        if content_type:
            normalized_ct = content_type.split(";")[0].strip().lower()
            if not any(normalized_ct.startswith(prefix) for prefix in ALLOWED_AUDIO_MIME_PREFIXES):
                raise AudioValidationError(f"Unsupported audio MIME type: {normalized_ct}")

        return ext

    def _get_model(self):
        if self._model is not None:
            return self._model
        key = (
            self.settings.STT_MODEL_SIZE,
            self.settings.STT_DEVICE,
            self.settings.STT_COMPUTE_TYPE,
        )
        with _MODEL_CACHE_LOCK:
            cached = _MODEL_CACHE.get(key)
            if cached is not None:
                self._model = cached
                return cached
            from faster_whisper import WhisperModel

            t0 = time.perf_counter()
            logger.info("Loading faster-whisper model size=%s device=%s compute=%s", *key)
            model = WhisperModel(key[0], device=key[1], compute_type=key[2])
            logger.info("Loaded faster-whisper model in %.2fs", time.perf_counter() - t0)
            _MODEL_CACHE[key] = model
            self._model = model
            return model

    def transcribe_bytes(
        self,
        filename: str,
        content_type: str | None,
        data: bytes,
        language_hint: str | None = "en",
    ) -> VoiceTranscribeResponse:
        ext = self.validate_audio(filename, content_type, data)

        if self.settings.STT_PROVIDER == "mock":
            return VoiceTranscribeResponse(
                transcript="Research trending AI agent topics in India from the last 7 days and prepare a LinkedIn post and Instagram caption.",
                language=language_hint or "en",
                duration_seconds=3.2,
                status="completed",
                requires_user_correction=False,
            )

        temp_dir = self.settings.temp_root_path / "audio"
        temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = temp_dir / f"voice_{uuid4().hex}{ext}"

        try:
            temp_path.write_bytes(data)
            model = self._get_model()
            segments, info = model.transcribe(
                str(temp_path),
                language=language_hint if language_hint and language_hint != "auto" else None,
                beam_size=1,
            )
            text_parts = [seg.text.strip() for seg in segments if seg.text and seg.text.strip()]
            transcript = " ".join(text_parts).strip()
            detected_lang = getattr(info, "language", language_hint or "en") or "en"
            duration = getattr(info, "duration", None)

            if not transcript:
                return VoiceTranscribeResponse(
                    transcript="",
                    language=detected_lang,
                    duration_seconds=duration,
                    status="empty",
                    requires_user_correction=True,
                    warning="No speech was detected in the recording. Please retry or type your command.",
                )

            return VoiceTranscribeResponse(
                transcript=transcript,
                language=detected_lang,
                duration_seconds=duration,
                status="completed",
                requires_user_correction=False,
            )
        except Exception as exc:
            logger.exception("Local faster-whisper transcription failed")
            raise TranscriptionError(
                f"Local speech transcription failed ({type(exc).__name__}). No paid API was called. Please retry or use text input."
            ) from exc
        finally:
            if temp_path.exists():
                try:
                    os.remove(temp_path)
                except OSError:
                    pass
