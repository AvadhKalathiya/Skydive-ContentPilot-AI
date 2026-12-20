import json
import logging
import re
from dataclasses import dataclass

import httpx
from pydantic import ValidationError

from app.core.config import Settings
from app.schemas.api import ContentTaskSpec

logger = logging.getLogger(__name__)


@dataclass
class IntentExtractionResult:
    specification: ContentTaskSpec
    missing_fields: list[str]
    clarification_question: str | None
    used_ollama: bool
    warning: str | None = None


class IntentService:
    """A02 Intent Understanding service using local Ollama + Pydantic validation."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def check_ollama_available(self) -> bool:
        if self.settings.LLM_PROVIDER == "mock":
            return True
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False

    async def extract_intent(self, command_text: str) -> IntentExtractionResult:
        cleaned = command_text.strip()
        if self.settings.LLM_PROVIDER == "mock":
            return self._heuristic_extract(cleaned, used_ollama=False)

        if self.settings.LLM_PROVIDER == "ollama":
            try:
                spec = await self._call_ollama_with_retry(cleaned)
                missing, question = self._check_missing_fields(spec, cleaned)
                return IntentExtractionResult(
                    specification=spec,
                    missing_fields=missing,
                    clarification_question=question,
                    used_ollama=True,
                )
            except Exception as exc:
                logger.warning("Ollama unavailable or failed (%s); using local structured fallback without paid API.", exc)
                result = self._heuristic_extract(cleaned, used_ollama=False)
                result.warning = (
                    f"Ollama ({self.settings.OLLAMA_MODEL}) was unavailable at {self.settings.OLLAMA_BASE_URL}. "
                    "Extracted baseline fields locally without calling any paid API; please review and confirm."
                )
                return result

        return self._heuristic_extract(cleaned, used_ollama=False)

    async def _call_ollama_with_retry(self, command_text: str) -> ContentTaskSpec:
        system_prompt = (
            "You extract structured content task specifications as strict JSON. "
            "Never invent a user topic if they asked to discover trending topics. "
            "Keys: niche (string), topic (string or null), topic_discovery (bool), "
            "region (string), research_period (string), audience (string), "
            "platforms (list of 'LinkedIn' and/or 'Instagram'), language (string), tone (string)."
        )
        last_error: Exception | None = None
        async with httpx.AsyncClient(timeout=float(self.settings.LLM_TIMEOUT_SECONDS)) as client:
            for attempt in range(2):
                prompt = f"User command: {command_text}"
                if attempt > 0 and last_error is not None:
                    prompt += f"\nPrevious JSON failed validation: {last_error}. Return valid JSON only."
                resp = await client.post(
                    f"{self.settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate",
                    json={
                        "model": self.settings.OLLAMA_MODEL,
                        "prompt": f"{system_prompt}\n\n{prompt}",
                        "format": "json",
                        "stream": False,
                        "options": {"temperature": self.settings.LLM_TEMPERATURE, "num_ctx": 4096},
                    },
                )
                resp.raise_for_status()
                raw_response = resp.json().get("response", "")
                try:
                    parsed = json.loads(raw_response)
                    return ContentTaskSpec.model_validate(parsed)
                except (json.JSONDecodeError, ValidationError) as err:
                    last_error = err
        raise ValueError(f"Failed to parse valid intent JSON from Ollama: {last_error}")

    def _heuristic_extract(self, text: str, used_ollama: bool) -> IntentExtractionResult:
        lower = text.lower()
        topic_discovery = any(kw in lower for kw in ("trending", "discover", "find topic", "latest trends"))

        region = "Global"
        for candidate in ("India", "United States", "USA", "UK", "Europe", "Asia"):
            if candidate.lower() in lower:
                region = candidate
                break

        period = "Last 7 days"
        if "30 day" in lower or "month" in lower:
            period = "Last 30 days"
        elif "24 hour" in lower or "today" in lower:
            period = "Last 24 hours"

        platforms: list[str] = []
        if "linkedin" in lower:
            platforms.append("LinkedIn")
        if "instagram" in lower:
            platforms.append("Instagram")
        if not platforms:
            platforms = ["LinkedIn", "Instagram"]

        niche = "Technology & AI"
        if "fintech" in lower:
            niche = "Fintech"
        elif "cybersecurity" in lower or "security" in lower:
            niche = "Cybersecurity"
        elif "ai agent" in lower or "ai engineering" in lower or "llm" in lower:
            niche = "AI Engineering"
        elif "marketing" in lower:
            niche = "Marketing"

        topic: str | None = None
        m = re.search(r"topic(?:\s+i\s+provide)?\s*[:\-]\s*([^.,;\n]+)", text, re.IGNORECASE)
        if m:
            topic = m.group(1).strip()
            topic_discovery = False
        elif not topic_discovery and len(text.split()) <= 12:
            topic = text

        spec = ContentTaskSpec(
            niche=niche,
            topic=topic,
            topic_discovery=topic_discovery,
            region=region,
            research_period=period,
            audience="Technology professionals",
            platforms=platforms,  # type: ignore[arg-type]
            language="English",
            tone="Professional",
        )
        missing, question = self._check_missing_fields(spec, text)
        return IntentExtractionResult(
            specification=spec,
            missing_fields=missing,
            clarification_question=question,
            used_ollama=used_ollama,
        )

    def _check_missing_fields(self, spec: ContentTaskSpec, raw_text: str) -> tuple[list[str], str | None]:
        missing: list[str] = []
        if len(raw_text.split()) < 3 and not spec.topic:
            missing.append("niche_or_topic")
        question = (
            "Please clarify your target niche, topic, or platforms before starting research."
            if missing
            else None
        )
        return missing, question
