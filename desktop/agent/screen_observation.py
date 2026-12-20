"""Privacy-first Windows ScreenObservationService using Win32 APIs, UI Automation, and on-demand PIL.ImageGrab."""

from collections import deque
import ctypes
import ctypes.wintypes as wt
from datetime import datetime, timezone
import io
import os
import re
import threading
from typing import Any, Callable
from uuid import uuid4

from desktop.agent.schemas import ScreenObservation, UIElementInfo, WindowInfo


SENSITIVE_FIELD_RE = re.compile(
    r"(password|passcode|passphrase|otp|one[-_ ]?time|pin\b|cvv|cvc|secret|token|auth|sign[-_ ]?in|log[-_ ]?in|2fa|mfa)",
    re.IGNORECASE,
)


class ScreenObservationDeniedError(PermissionError):
    """Raised when screen observation is requested without explicit user authorization."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_foreground_window_info() -> WindowInfo:
    """Reads active foreground window metadata using Win32 ctypes APIs."""
    if os.name != "nt":
        return WindowInfo()
    try:
        user32 = ctypes.windll.user32
        k32 = ctypes.windll.kernel32
        hwnd = int(user32.GetForegroundWindow())
        if not hwnd:
            return WindowInfo()

        length = int(user32.GetWindowTextLengthW(hwnd))
        title_buf = ctypes.create_unicode_buffer(max(1, length + 1))
        user32.GetWindowTextW(hwnd, title_buf, length + 1)
        title = title_buf.value.strip()

        rect = wt.RECT()
        bounds: tuple[int, int, int, int] | None = None
        if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            bounds = (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))

        pid = wt.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        pid_val = int(pid.value)
        proc_name = ""
        if pid_val:
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid_val)
            if handle:
                try:
                    exe_buf = ctypes.create_unicode_buffer(512)
                    size = wt.DWORD(512)
                    if k32.QueryFullProcessImageNameW(handle, 0, exe_buf, ctypes.byref(size)):
                        proc_name = os.path.basename(exe_buf.value)
                finally:
                    k32.CloseHandle(handle)

        return WindowInfo(
            hwnd=hwnd,
            title=title,
            process_name=proc_name,
            pid=pid_val,
            bounds=bounds,
        )
    except Exception:
        return WindowInfo()


def _is_sensitive_text(text: str) -> bool:
    return bool(text and SENSITIVE_FIELD_RE.search(text))


def _capture_screenshot_bytes(bounds: tuple[int, int, int, int] | None = None) -> bytes:
    """Captures in-memory PNG bytes via PIL.ImageGrab (never persisted to disk)."""
    from PIL import ImageGrab

    img = ImageGrab.grab(bbox=bounds) if bounds and bounds[2] > bounds[0] and bounds[3] > bounds[1] else ImageGrab.grab()
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class ScreenObservationService:
    """Observes the active Windows application safely with explicit authorization, redaction, and bounded UIA."""

    def __init__(
        self,
        enabled: bool = False,
        max_depth: int = 4,
        max_elements: int = 60,
        default_timeout_seconds: float = 3.0,
        window_inspector: Callable[[], WindowInfo] | None = None,
        screenshot_capturer: Callable[[tuple[int, int, int, int] | None], bytes] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._enabled = enabled  # Disabled by default for privacy
        self._max_depth = max_depth
        self._max_elements = max_elements
        self._default_timeout = default_timeout_seconds
        self._window_inspector = window_inspector or get_foreground_window_info
        self._screenshot_capturer = screenshot_capturer or _capture_screenshot_bytes
        self._cancel_event = threading.Event()
        self._last_screenshot_bytes: bytes | None = None

    @property
    def is_enabled(self) -> bool:
        with self._lock:
            return self._enabled

    def authorize(self) -> None:
        with self._lock:
            self._enabled = True

    def revoke(self) -> None:
        with self._lock:
            self._enabled = False
        self.cancel()

    def cancel(self) -> None:
        self._cancel_event.set()

    @property
    def last_screenshot_bytes(self) -> bytes | None:
        """In-memory only; never persisted to disk by default."""
        return self._last_screenshot_bytes

    def observe(
        self,
        authorized: bool | None = None,
        include_screenshot: bool = False,
        timeout_seconds: float | None = None,
    ) -> ScreenObservation:
        is_auth = self.is_enabled if authorized is None else (authorized and self.is_enabled)
        if not is_auth:
            raise ScreenObservationDeniedError(
                "Screen observation is disabled or not authorized. Enable screen observation first."
            )

        self._cancel_event.clear()
        self._last_screenshot_bytes = None
        timeout = timeout_seconds if timeout_seconds is not None else self._default_timeout
        obs_id = f"obs_{uuid4().hex[:10]}"
        ts = _utc_now_iso()

        result_box: dict[str, Any] = {}
        done_event = threading.Event()

        def worker() -> None:
            try:
                result_box["data"] = self._collect_observation_sync(include_screenshot=include_screenshot)
            except Exception as exc:
                result_box["error"] = str(exc)
            finally:
                done_event.set()

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        finished = done_event.wait(timeout=timeout)

        if not finished:
            self._cancel_event.set()
            window = self._safe_window_info()
            return ScreenObservation(
                observation_id=obs_id,
                timestamp=ts,
                authorized=True,
                window=window,
                summary=f"Screen observation timed out after {timeout:.1f}s for '{window.title or 'Unknown'}'.",
                timed_out=True,
                warnings=[f"UI Automation timed out after {timeout:.1f}s; returned partial metadata."],
            )

        if self._cancel_event.is_set() and "data" not in result_box:
            return ScreenObservation(
                observation_id=obs_id,
                timestamp=ts,
                authorized=True,
                window=self._safe_window_info(),
                summary="Screen observation was cancelled.",
                cancelled=True,
            )

        if "error" in result_box:
            window = self._safe_window_info()
            return ScreenObservation(
                observation_id=obs_id,
                timestamp=ts,
                authorized=True,
                window=window,
                summary=f"Screen observation failed for '{window.title or 'Unknown'}'.",
                error=result_box["error"],
            )

        data = result_box["data"]
        if data.get("screenshot_bytes"):
            self._last_screenshot_bytes = data["screenshot_bytes"]

        return ScreenObservation(
            observation_id=obs_id,
            timestamp=ts,
            authorized=True,
            window=data["window"],
            elements=data["elements"],
            summary=data["summary"],
            screenshot_captured=bool(data.get("screenshot_bytes")),
            screenshot_bytes_len=len(data.get("screenshot_bytes") or b""),
            screenshot_persisted=False,
            redacted_count=data["redacted_count"],
            cancelled=self._cancel_event.is_set(),
            warnings=data["warnings"],
        )

    def _safe_window_info(self) -> WindowInfo:
        try:
            return self._window_inspector()
        except Exception:
            return WindowInfo()

    def _collect_observation_sync(self, include_screenshot: bool) -> dict[str, Any]:
        window = self._safe_window_info()
        warnings: list[str] = []

        if not window.hwnd and not window.title:
            warnings.append("No active foreground window is currently available.")
            return {
                "window": window,
                "elements": [],
                "summary": "No active window detected.",
                "redacted_count": 0,
                "screenshot_bytes": None,
                "warnings": warnings,
            }

        elements, redacted_count, uia_warnings = self._inspect_uia_tree(window.hwnd)
        warnings.extend(uia_warnings)

        has_sensitive_context = redacted_count > 0 or _is_sensitive_text(window.title)
        screenshot_bytes: bytes | None = None
        if include_screenshot:
            if has_sensitive_context:
                warnings.append("Screenshot skipped because sensitive/authentication fields were detected.")
            elif not self._cancel_event.is_set():
                try:
                    screenshot_bytes = self._screenshot_capturer(window.bounds)
                except Exception as exc:
                    warnings.append(f"Screenshot capture failed: {exc}")

        summary = self._build_summary(window, elements, redacted_count)
        return {
            "window": window,
            "elements": elements,
            "summary": summary,
            "redacted_count": redacted_count,
            "screenshot_bytes": screenshot_bytes,
            "warnings": warnings,
        }

    def _inspect_uia_tree(self, hwnd: int) -> tuple[list[UIElementInfo], int, list[str]]:
        if os.name != "nt" or not hwnd:
            return [], 0, []

        warnings: list[str] = []
        elements: list[UIElementInfo] = []
        redacted_count = 0

        try:
            import uiautomation as auto

            with auto.UIAutomationInitializerInThread():
                root = auto.ControlFromHandle(hwnd)
                if root is None:
                    return [], 0, ["UI Automation root control unavailable for active window."]

                queue: deque[tuple[Any, int]] = deque([(root, 0)])
                while queue and len(elements) < self._max_elements:
                    if self._cancel_event.is_set():
                        warnings.append("UI Automation traversal cancelled.")
                        break
                    ctrl, depth = queue.popleft()
                    if depth > self._max_depth:
                        continue

                    try:
                        c_type = str(getattr(ctrl, "ControlTypeName", "") or "Control")
                        name = str(getattr(ctrl, "Name", "") or "").strip()
                        auto_id = str(getattr(ctrl, "AutomationId", "") or "").strip()
                        is_pw = bool(getattr(ctrl, "IsPassword", False))
                        is_enabled = bool(getattr(ctrl, "IsEnabled", True))

                        rect = getattr(ctrl, "BoundingRectangle", None)
                        bounds = None
                        if rect is not None and hasattr(rect, "left"):
                            bounds = (int(rect.left), int(rect.top), int(rect.right), int(rect.bottom))

                        val = ""
                        if hasattr(ctrl, "GetValuePattern"):
                            try:
                                vp = ctrl.GetValuePattern()
                                if vp is not None:
                                    val = str(vp.Value or "")
                            except Exception:
                                val = ""

                        if is_pw or _is_sensitive_text(name) or _is_sensitive_text(auto_id):
                            if val or is_pw:
                                val = "[REDACTED]"
                                redacted_count += 1
                            is_pw = True

                        if name or auto_id or val or depth == 0:
                            elements.append(
                                UIElementInfo(
                                    element_id=f"el_{len(elements) + 1}",
                                    control_type=c_type,
                                    name=name[:120],
                                    automation_id=auto_id[:80],
                                    value=val[:200],
                                    is_password=is_pw,
                                    is_enabled=is_enabled,
                                    bounds=bounds,
                                    depth=depth,
                                )
                            )

                        if depth < self._max_depth and hasattr(ctrl, "GetChildren"):
                            for child in ctrl.GetChildren():
                                if len(elements) + len(queue) >= self._max_elements * 2:
                                    break
                                queue.append((child, depth + 1))
                    except Exception:
                        continue
        except Exception as exc:
            warnings.append(f"UI Automation inspection error: {exc}")

        return elements, redacted_count, warnings

    @staticmethod
    def _build_summary(window: WindowInfo, elements: list[UIElementInfo], redacted_count: int) -> str:
        buttons = sum(1 for e in elements if "Button" in e.control_type)
        edits = sum(1 for e in elements if "Edit" in e.control_type)
        menus = sum(1 for e in elements if "Menu" in e.control_type)
        tables = sum(1 for e in elements if "Table" in e.control_type or "DataGrid" in e.control_type)
        title = window.title or "Untitled Window"
        proc = f" ({window.process_name})" if window.process_name else ""
        redacted_note = f", {redacted_count} sensitive field(s) redacted" if redacted_count else ""
        return (
            f"Active window: '{title}'{proc}. "
            f"Discovered {len(elements)} UI element(s) "
            f"({buttons} buttons, {edits} inputs, {menus} menus, {tables} tables{redacted_note})."
        )

    @staticmethod
    def diff_observations(previous: ScreenObservation, current: ScreenObservation) -> dict[str, Any]:
        """Detects visible window or UI element changes between two observations."""
        prev_sig = [(e.control_type, e.name, e.value) for e in previous.elements]
        curr_sig = [(e.control_type, e.name, e.value) for e in current.elements]
        return {
            "window_changed": previous.window.title != current.window.title or previous.window.hwnd != current.window.hwnd,
            "elements_changed": prev_sig != curr_sig,
            "previous_count": len(previous.elements),
            "current_count": len(current.elements),
        }
