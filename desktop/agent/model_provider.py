"""Local-first ModelProvider abstraction, Ollama integration, and memory/model preflight."""

from abc import ABC, abstractmethod
import ctypes
from datetime import datetime, timezone
import json
import os
import threading
from uuid import uuid4

import httpx
from pydantic import BaseModel, Field, ValidationError

from desktop.agent.schemas import ActionSpec, ExecutionPlan, ScreenObservation


class ModelUnavailableError(RuntimeError):
    """Raised when the local model or Ollama daemon is unavailable."""


class ModelCancelledError(ModelUnavailableError):
    """Raised when an in-flight model request is cancelled by the user."""


class ModelResponseError(ValueError):
    """Raised when model output fails strict JSON/schema validation."""


class PreflightError(RuntimeError):
    """Raised when system memory or model preflight fails."""


class MemoryPreflightResult(BaseModel):
    ok: bool
    total_ram_mb: float
    available_ram_mb: float
    memory_load_pct: int
    min_required_mb: float
    loaded_ollama_models: list[str] = Field(default_factory=list)
    reason: str = ""


class ModelAvailabilityResult(BaseModel):
    available: bool
    model_name: str
    supports_vision: bool = False
    cloud_fallback_enabled: bool = False
    reason: str = ""


class PlannerStepSpec(BaseModel):
    action_type: str
    target: str
    value: str | None = None
    reason: str


class PlannerOutput(BaseModel):
    goal_summary: str
    delegate_to_contentpilot: bool = False
    steps: list[PlannerStepSpec] = Field(default_factory=list)


def get_system_memory_mb() -> tuple[float, float, int]:
    """Returns (total_ram_mb, available_ram_mb, memory_load_pct) using Win32 GlobalMemoryStatusEx."""
    if os.name != "nt":
        return 16384.0, 8192.0, 50

    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    mem = MEMORYSTATUSEX()
    mem.dwLength = ctypes.sizeof(mem)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))
    return (
        round(mem.ullTotalPhys / (1024 * 1024), 1),
        round(mem.ullAvailPhys / (1024 * 1024), 1),
        int(mem.dwMemoryLoad),
    )


class ModelProvider(ABC):
    """Abstract model provider interface (local-first; cloud disabled by default)."""

    cloud_fallback_enabled: bool = False

    @abstractmethod
    def check_memory_preflight(
        self, min_available_mb: float = 1024.0, concurrent_whisper: bool = False
    ) -> MemoryPreflightResult: ...

    @abstractmethod
    def check_model_available(self, require_vision: bool = False) -> ModelAvailabilityResult: ...

    @abstractmethod
    def generate_plan(
        self,
        instruction: str,
        observation: ScreenObservation | None = None,
        previous_error: str | None = None,
    ) -> PlannerOutput: ...

    @abstractmethod
    def cancel(self) -> None: ...

    def reset_cancel(self) -> None:
        pass


class OllamaModelProvider(ModelProvider):
    """Local Ollama provider using qwen2.5:1.5b (text-only; zero paid API fallback)."""

    VISION_MODEL_HINTS = ("llava", "qwen2-vl", "qwen2.5vl", "llama3.2-vision", "moondream", "minicpm-v")

    def __init__(
        self,
        base_url: str | None = None,
        model_name: str | None = None,
        timeout_seconds: float = 45.0,
        max_retries: int = 2,
    ) -> None:
        resolved_url = base_url or os.environ.get("OLLAMA_BASE_URL") or "http://localhost:11434"
        resolved_model = model_name or os.environ.get("OLLAMA_MODEL") or "qwen2.5:1.5b"
        self.base_url = resolved_url.rstrip("/")
        self.model_name = resolved_model
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.cloud_fallback_enabled = False
        self._lock = threading.Lock()
        self._active_client: httpx.Client | None = None
        self._cancelled = False

    def _client(self, timeout: float | None = None) -> httpx.Client:
        t = timeout or self.timeout_seconds
        return httpx.Client(base_url=self.base_url, timeout=httpx.Timeout(t, connect=3.0))

    def cancel(self) -> None:
        with self._lock:
            self._cancelled = True
            c = self._active_client
            self._active_client = None
        if c is not None:
            try:
                c.close()
            except Exception:
                pass

    def reset_cancel(self) -> None:
        with self._lock:
            self._cancelled = False

    def check_memory_preflight(
        self, min_available_mb: float = 1024.0, concurrent_whisper: bool = False
    ) -> MemoryPreflightResult:
        total_mb, avail_mb, load_pct = get_system_memory_mb()
        loaded: list[str] = []
        try:
            with self._client(timeout=3.0) as c:
                res = c.get("/api/ps")
                if res.status_code == 200:
                    loaded = [str(m.get("name", "")) for m in res.json().get("models", []) if m.get("name")]
        except Exception:
            pass

        effective_required = min_available_mb + (600.0 if concurrent_whisper else 0.0)
        ok = avail_mb >= effective_required
        reason = (
            ""
            if ok
            else (
                f"Insufficient available RAM ({avail_mb:.0f} MB free < {effective_required:.0f} MB required"
                f"{' with concurrent Whisper' if concurrent_whisper else ''})."
            )
        )
        return MemoryPreflightResult(
            ok=ok,
            total_ram_mb=total_mb,
            available_ram_mb=avail_mb,
            memory_load_pct=load_pct,
            min_required_mb=effective_required,
            loaded_ollama_models=loaded,
            reason=reason,
        )

    def check_model_available(self, require_vision: bool = False) -> ModelAvailabilityResult:
        supports_vision = any(hint in self.model_name.lower() for hint in self.VISION_MODEL_HINTS)
        if require_vision and not supports_vision:
            return ModelAvailabilityResult(
                available=False,
                model_name=self.model_name,
                supports_vision=False,
                cloud_fallback_enabled=False,
                reason=f"Model '{self.model_name}' is text-only and does not support vision.",
            )
        try:
            with self._client(timeout=4.0) as c:
                res = c.get("/api/tags")
            if res.status_code != 200:
                return ModelAvailabilityResult(
                    available=False,
                    model_name=self.model_name,
                    supports_vision=supports_vision,
                    reason=f"Ollama returned HTTP {res.status_code}.",
                )
            names = [str(m.get("name", "")) for m in res.json().get("models", [])]
            found = any(n == self.model_name or n.startswith(f"{self.model_name}:") for n in names)
            if not found:
                return ModelAvailabilityResult(
                    available=False,
                    model_name=self.model_name,
                    supports_vision=supports_vision,
                    reason=f"Model '{self.model_name}' is not installed in local Ollama.",
                )
            return ModelAvailabilityResult(
                available=True,
                model_name=self.model_name,
                supports_vision=supports_vision,
                cloud_fallback_enabled=False,
                reason="Local Ollama model available.",
            )
        except httpx.HTTPError as exc:
            return ModelAvailabilityResult(
                available=False,
                model_name=self.model_name,
                supports_vision=supports_vision,
                reason=f"Ollama server unreachable at {self.base_url}: {exc}",
            )

    def generate_plan(
        self,
        instruction: str,
        observation: ScreenObservation | None = None,
        previous_error: str | None = None,
    ) -> PlannerOutput:
        obs_summary = observation.summary if observation else "No screen observation authorized."
        elements_text = ""
        if observation and observation.elements:
            elements_text = "\nVisible UI elements: " + ", ".join(
                f"{e.control_type}('{e.name or e.automation_id}')" for e in observation.elements[:20]
            )
        err_hint = f"\nPrevious step failed with: {previous_error}. Choose a safer alternative." if previous_error else ""
        prompt = (
            "You are Skydive Desktop Agent Planner. Output ONLY valid JSON matching:\n"
            '{"goal_summary": str, "delegate_to_contentpilot": bool, '
            '"steps": [{"action_type": "focus_window|click|double_click|type_text|press_shortcut|scroll|wait|observe", '
            '"target": str, "value": str|null, "reason": str}]}\n'
            "Never include shell commands. Set delegate_to_contentpilot=true for content creation/research/LinkedIn/Instagram/design tasks.\n"
            f"User instruction: {instruction}\n"
            f"Context: {obs_summary}{elements_text}{err_hint}"
        )

        last_err: Exception | None = None
        for _attempt in range(self.max_retries + 1):
            with self._lock:
                if self._cancelled:
                    raise ModelUnavailableError("Model planning cancelled by user.")
                client = self._client()
                self._active_client = client
            try:
                res = client.post(
                    "/api/generate",
                    json={
                        "model": self.model_name,
                        "prompt": prompt,
                        "stream": False,
                        "format": "json",
                        "options": {"temperature": 0.1},
                    },
                )
                if res.status_code != 200:
                    server_hdr = res.headers.get("server", "unknown")
                    try:
                        err_detail = str(res.json().get("error") or res.text).strip()[:200]
                    except Exception:
                        err_detail = res.text.strip()[:200]
                    raise ModelUnavailableError(
                        f"Ollama HTTP {res.status_code} (server={server_hdr}) for model '{self.model_name}': {err_detail}"
                    )
                raw_text = str(res.json().get("response", "")).strip()
                parsed = json.loads(raw_text)
                return PlannerOutput.model_validate(parsed)
            except (json.JSONDecodeError, ValidationError, KeyError, TypeError) as exc:
                last_err = ModelResponseError(f"Invalid structured plan from model: {exc}")
            except httpx.HTTPError as exc:
                with self._lock:
                    was_cancelled = self._cancelled
                if was_cancelled:
                    raise ModelCancelledError("Model planning cancelled by user.") from exc
                raise ModelUnavailableError(f"Local Ollama request failed: {exc}") from exc
            finally:
                with self._lock:
                    if self._active_client is client:
                        self._active_client = None
                try:
                    client.close()
                except Exception:
                    pass

        assert last_err is not None
        raise last_err


def build_execution_plan(instruction: str, planner_out: PlannerOutput) -> ExecutionPlan:
    steps = [
        ActionSpec(
            action_id=f"act_{idx + 1}_{uuid4().hex[:6]}",
            action_type=step.action_type,  # type: ignore[arg-type]
            target=step.target,
            value=step.value,
            reason=step.reason,
        )
        for idx, step in enumerate(planner_out.steps)
    ]
    return ExecutionPlan(
        plan_id=f"plan_{uuid4().hex[:8]}",
        instruction=instruction,
        steps=steps,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
