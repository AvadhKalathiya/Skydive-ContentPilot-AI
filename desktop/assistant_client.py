"""HTTP client for connecting the desktop assistant to the local FastAPI backend."""

import threading
from typing import Any
import httpx


class BackendConnectionError(RuntimeError):
    """Raised when the local FastAPI backend cannot be reached or returns an error."""


class RequestCancelledError(BackendConnectionError):
    """Raised when an in-flight backend request is cancelled by the user."""


class AssistantBackendClient:
    """Thin client over existing FastAPI endpoints (never duplicates AI orchestration)."""

    def __init__(
        self,
        api_base: str = "http://127.0.0.1:8000",
        dashboard_url: str = "http://127.0.0.1:3000/dashboard",
        timeout_seconds: float = 30.0,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        self.dashboard_url = dashboard_url
        self._timeout = timeout_seconds
        self._active_lock = threading.Lock()
        self._active_client: httpx.Client | None = None
        self._cancelled = False

    def _client(self, timeout: float | None = None) -> httpx.Client:
        t = timeout or self._timeout
        return httpx.Client(base_url=self.api_base, timeout=httpx.Timeout(t, connect=5.0))

    def cancel_active_request(self) -> None:
        """Aborts any in-flight request by closing the active HTTP client."""
        with self._active_lock:
            self._cancelled = True
            client = self._active_client
            self._active_client = None
        if client is not None:
            try:
                client.close()
            except Exception:
                pass

    def _run_cancellable(self, timeout: float, fn):
        with self._active_lock:
            self._cancelled = False
            client = self._client(timeout=timeout)
            self._active_client = client
        try:
            return fn(client)
        except httpx.TimeoutException as exc:
            raise BackendConnectionError(
                f"Local request timed out after {int(timeout)}s. Please retry or check backend logs."
            ) from exc
        except httpx.HTTPError as exc:
            with self._active_lock:
                was_cancelled = self._cancelled
            if was_cancelled:
                raise RequestCancelledError("Request cancelled by user.") from exc
            raise BackendConnectionError(f"Local backend request failed ({exc}).") from exc
        finally:
            with self._active_lock:
                if self._active_client is client:
                    self._active_client = None
            try:
                client.close()
            except Exception:
                pass

    @staticmethod
    def _extract_error(response: httpx.Response) -> str:
        try:
            data = response.json()
            detail = data.get("detail")
            if isinstance(detail, dict) and detail.get("message"):
                return str(detail["message"])
            if isinstance(detail, str):
                return detail
        except Exception:
            pass
        return f"Backend request failed ({response.status_code})."

    def check_health(self) -> dict[str, Any]:
        try:
            with self._client(timeout=5.0) as client:
                res = client.get("/api/v1/health")
            if res.status_code != 200:
                raise BackendConnectionError(self._extract_error(res))
            return res.json()
        except httpx.HTTPError as exc:
            raise BackendConnectionError(f"Local backend is offline ({exc}).") from exc

    def transcribe_audio(
        self,
        audio_bytes: bytes,
        filename: str = "recording.wav",
        language_hint: str = "en",
    ) -> dict[str, Any]:
        def _call(client: httpx.Client) -> dict[str, Any]:
            res = client.post(
                "/api/v1/voice/transcribe",
                files={"file": (filename, audio_bytes, "audio/wav")},
                data={"language_hint": language_hint},
            )
            if res.status_code != 200:
                raise BackendConnectionError(self._extract_error(res))
            return res.json()

        return self._run_cancellable(120.0, _call)

    def create_task(self, command_text: str, input_mode: str = "voice") -> dict[str, Any]:
        payload: dict[str, Any] = {
            "command_text": command_text.strip(),
            "input_mode": input_mode,
        }
        if input_mode == "voice":
            payload["transcript"] = command_text.strip()

        def _call(client: httpx.Client) -> dict[str, Any]:
            res = client.post("/api/v1/tasks", json=payload)
            if res.status_code not in (200, 201):
                raise BackendConnectionError(self._extract_error(res))
            return res.json()

        return self._run_cancellable(60.0, _call)

    def confirm_intent(self, task: dict[str, Any]) -> dict[str, Any]:
        task_id = task["id"]
        spec = task.get("specification")
        if not spec:
            raise BackendConnectionError("Task specification is missing; open Dashboard to confirm.")
        payload = {
            "confirmed_command": task.get("confirmed_command") or task.get("transcript") or task.get("title", ""),
            "specification": spec,
        }

        def _call(client: httpx.Client) -> dict[str, Any]:
            res = client.post(f"/api/v1/tasks/{task_id}/confirm-intent", json=payload)
            if res.status_code != 200:
                raise BackendConnectionError(self._extract_error(res))
            return res.json()

        return self._run_cancellable(30.0, _call)

    def run_research(self, task_id: str) -> dict[str, Any]:
        """Runs A03-A05 only; preserves human approval gate before content approval."""
        def _call(client: httpx.Client) -> dict[str, Any]:
            res = client.post(f"/api/v1/tasks/{task_id}/run-research")
            if res.status_code != 200:
                raise BackendConnectionError(self._extract_error(res))
            return res.json()

        return self._run_cancellable(180.0, _call)

    def list_tasks(self, limit: int = 20) -> list[dict[str, Any]]:
        try:
            with self._client(timeout=5.0) as client:
                res = client.get(f"/api/v1/tasks?limit={limit}")
            if res.status_code != 200:
                raise BackendConnectionError(self._extract_error(res))
            return res.json()
        except httpx.HTTPError as exc:
            raise BackendConnectionError(f"Failed to list tasks ({exc}).") from exc

    def get_task(self, task_id: str) -> dict[str, Any]:
        try:
            with self._client(timeout=5.0) as client:
                res = client.get(f"/api/v1/tasks/{task_id}")
            if res.status_code != 200:
                raise BackendConnectionError(self._extract_error(res))
            return res.json()
        except httpx.HTTPError as exc:
            raise BackendConnectionError(f"Failed to fetch task ({exc}).") from exc

    def get_task_events(self, task_id: str) -> list[dict[str, Any]]:
        try:
            with self._client(timeout=5.0) as client:
                res = client.get(f"/api/v1/tasks/{task_id}/events/list")
            if res.status_code != 200:
                return []
            return res.json()
        except httpx.HTTPError:
            return []

    def get_design_workflows(self, task_id: str) -> list[dict[str, Any]]:
        try:
            with self._client(timeout=5.0) as client:
                res = client.get(f"/api/v1/tasks/{task_id}/design-workflows")
            if res.status_code != 200:
                return []
            return res.json()
        except httpx.HTTPError:
            return []

    def get_quality_report(self, task_id: str) -> dict[str, Any] | None:
        try:
            with self._client(timeout=5.0) as client:
                res = client.get(f"/api/v1/tasks/{task_id}/quality-report")
            if res.status_code != 200:
                return None
            return res.json()
        except httpx.HTTPError:
            return None

    def export_task(self, task_id: str) -> dict[str, Any]:
        def _call(client: httpx.Client) -> dict[str, Any]:
            res = client.post(f"/api/v1/tasks/{task_id}/export")
            if res.status_code != 200:
                raise BackendConnectionError(self._extract_error(res))
            return res.json()

        return self._run_cancellable(30.0, _call)
