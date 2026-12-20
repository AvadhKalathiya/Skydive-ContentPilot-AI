import json
import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class OllamaUnavailableError(RuntimeError):
    """Raised when Ollama is offline or model is missing. Never falls back to paid APIs."""


class OllamaOutputValidationError(ValueError):
    """Raised when Ollama returns malformed JSON after bounded retries."""


class OllamaClient:
    """Local-only LLM client for Ollama with bounded retries and strict Pydantic validation."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def check_available(self) -> bool:
        if self.settings.LLM_PROVIDER == "mock":
            return True
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False

    async def generate_structured(
        self,
        prompt: str,
        schema: type[T],
        system_prompt: str,
        max_retries: int = 2,
    ) -> T:
        if self.settings.LLM_PROVIDER != "ollama":
            raise OllamaUnavailableError(
                f"LLM_PROVIDER is '{self.settings.LLM_PROVIDER}', not 'ollama'."
            )

        last_error: Exception | None = None
        url = f"{self.settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"

        try:
            async with httpx.AsyncClient(timeout=float(self.settings.LLM_TIMEOUT_SECONDS)) as client:
                for attempt in range(max_retries + 1):
                    full_prompt = f"{system_prompt}\n\n{prompt}"
                    if attempt > 0 and last_error is not None:
                        full_prompt += (
                            f"\n\nYour previous JSON failed schema validation: {last_error}. "
                            "Return ONLY valid JSON matching the required keys."
                        )

                    resp = await client.post(
                        url,
                        json={
                            "model": self.settings.OLLAMA_MODEL,
                            "prompt": full_prompt,
                            "format": "json",
                            "stream": False,
                            "options": {
                                "temperature": self.settings.LLM_TEMPERATURE,
                                "num_ctx": 4096,
                            },
                        },
                    )
                    if resp.status_code >= 400:
                        server_hdr = resp.headers.get("server", "unknown")
                        err_detail = ""
                        try:
                            err_detail = str(resp.json().get("error") or resp.text)
                        except Exception:
                            err_detail = resp.text
                        err_detail = err_detail.strip()[:200]
                        logger.error(
                            "Ollama HTTP %s (server=%s) at %s for model '%s': %s",
                            resp.status_code,
                            server_hdr,
                            url,
                            self.settings.OLLAMA_MODEL,
                            err_detail,
                        )
                        raise OllamaUnavailableError(
                            f"Ollama HTTP {resp.status_code} (server={server_hdr}) for model "
                            f"'{self.settings.OLLAMA_MODEL}' at {url}: {err_detail or 'Unknown error'}. "
                            "No paid API was called."
                        )
                    raw_text = resp.json().get("response", "")
                    try:
                        parsed = json.loads(raw_text)
                        return schema.model_validate(parsed)
                    except (json.JSONDecodeError, ValidationError) as err:
                        last_error = err
                        logger.warning("Ollama JSON validation attempt %d failed: %s", attempt + 1, err)
        except httpx.HTTPError as exc:
            raise OllamaUnavailableError(
                f"Ollama service at {self.settings.OLLAMA_BASE_URL} is unavailable ({exc}). "
                "No paid API was called."
            ) from exc

        raise OllamaOutputValidationError(
            f"Ollama failed to return valid {schema.__name__} JSON after {max_retries + 1} attempts: {last_error}"
        )
