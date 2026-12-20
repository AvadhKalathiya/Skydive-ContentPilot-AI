"""Secure rotating file logging for Skydive Desktop Assistant (1 MB x 3 backups, sensitive redaction)."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import re

_SENSITIVE_LOG_RE = re.compile(
    r"(?i)\b(password|passcode|passphrase|otp|pin|cvv|cvc|token|secret|api[_-]?key|authorization)\b\s*[:=]\s*([^\s,;]+)"
)
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*")


def redact_sensitive_text(text: str) -> str:
    redacted = _SENSITIVE_LOG_RE.sub(lambda m: f"{m.group(1)}=[REDACTED]", text)
    return _BEARER_RE.sub("Bearer [REDACTED]", redacted)


class SensitiveDataFilter(logging.Filter):
    """Redacts credentials, OTPs, PINs, CVVs, and tokens from all desktop log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        clean = redact_sensitive_text(msg)
        if clean != msg:
            record.msg = clean
            record.args = ()
        return True


def configure_desktop_logging(log_dir: Path | None = None) -> logging.Logger:
    target_dir = log_dir or (Path(__file__).resolve().parent.parent / "data" / "temp")
    target_dir.mkdir(parents=True, exist_ok=True)
    log_path = target_dir / "desktop_assistant.log"

    logger = logging.getLogger("desktop")
    logger.setLevel(logging.INFO)

    for h in logger.handlers:
        if isinstance(h, RotatingFileHandler) and Path(h.baseFilename) == log_path.resolve():
            return logger

    handler = RotatingFileHandler(
        log_path,
        maxBytes=1_048_576,  # 1 MB
        backupCount=3,
        encoding="utf-8",
    )
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
    handler.addFilter(SensitiveDataFilter())
    logger.addHandler(handler)
    return logger
