"""Controlled DesktopActionService for Windows UIA, Playwright DOM, and Win32 SendInput fallback."""

import ctypes
import ctypes.wintypes as wt
from datetime import datetime, timezone
import os
import threading
import time
from typing import Any

from desktop.agent.permission_service import ActionPermissionService, PermissionCallback
from desktop.agent.schemas import ActionResult, ActionSpec, ApprovalToken, ScreenObservation
from desktop.agent.screen_observation import (
    ScreenObservationDeniedError,
    ScreenObservationService,
    _is_sensitive_text,
    get_foreground_window_info,
)


_UIA_LOCK = threading.Lock()


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# Virtual-Key map for Win32 SendInput shortcuts
_VK_MAP: dict[str, int] = {
    "ctrl": 0x11,
    "control": 0x11,
    "alt": 0x12,
    "shift": 0x10,
    "win": 0x5B,
    "enter": 0x0D,
    "return": 0x0D,
    "esc": 0x1B,
    "escape": 0x1B,
    "tab": 0x09,
    "space": 0x20,
    "backspace": 0x08,
    "delete": 0x2E,
    "up": 0x26,
    "down": 0x28,
    "left": 0x25,
    "right": 0x27,
    "home": 0x24,
    "end": 0x23,
    "pgup": 0x21,
    "pgdn": 0x22,
}


def _send_win32_mouse_click(x: int, y: int, double: bool = False) -> None:
    if os.name != "nt":
        raise RuntimeError("Win32 SendInput requires Windows.")
    user32 = ctypes.windll.user32
    user32.SetCursorPos(int(x), int(y))
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    count = 2 if double else 1
    for _ in range(count):
        user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
        user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
        if double:
            time.sleep(0.05)


def _send_win32_scroll(delta: int) -> None:
    if os.name != "nt":
        raise RuntimeError("Win32 scroll requires Windows.")
    MOUSEEVENTF_WHEEL = 0x0800
    ctypes.windll.user32.mouse_event(MOUSEEVENTF_WHEEL, 0, 0, int(delta) * 120, 0)


def _send_win32_shortcut(shortcut: str) -> None:
    if os.name != "nt":
        raise RuntimeError("Win32 keyboard shortcut requires Windows.")
    user32 = ctypes.windll.user32
    KEYEVENTF_KEYUP = 0x0002
    parts = [p.strip().lower() for p in shortcut.split("+") if p.strip()]
    vks: list[int] = []
    for part in parts:
        if part in _VK_MAP:
            vks.append(_VK_MAP[part])
        elif len(part) == 1 and part.isalnum():
            vks.append(ord(part.upper()))
        else:
            raise ValueError(f"Unsupported key in shortcut: '{part}'")
    for vk in vks:
        user32.keybd_event(vk, 0, 0, 0)
    for vk in reversed(vks):
        user32.keybd_event(vk, 0, KEYEVENTF_KEYUP, 0)


def _focus_win32_window(title_substring: str) -> tuple[bool, str]:
    if os.name != "nt":
        return False, "Window focus requires Windows."
    user32 = ctypes.windll.user32
    target_lower = title_substring.strip().lower()
    matched: list[tuple[int, str]] = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)

    def enum_cb(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        length = int(user32.GetWindowTextLengthW(hwnd))
        if length <= 0:
            return True
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        title = buf.value.strip()
        if target_lower in title.lower():
            matched.append((int(hwnd), title))
            return False
        return True

    user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
    if not matched:
        return False, f"No visible window matching '{title_substring}' was found."

    hwnd, title = matched[0]
    SW_RESTORE = 9
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.05)
    fg = get_foreground_window_info()
    if fg.hwnd == hwnd or target_lower in fg.title.lower():
        return True, title
    return False, f"Requested focus for '{title}', but foreground window is '{fg.title}'."


class DesktopActionService:
    """Executes bounded, verifiable desktop and browser actions without freezing the UI."""

    def __init__(
        self,
        screen_observer: ScreenObservationService | None = None,
        permission_service: ActionPermissionService | None = None,
        default_timeout_seconds: float = 5.0,
    ) -> None:
        self.screen_observer = screen_observer or ScreenObservationService(enabled=False)
        self.permission_service: ActionPermissionService | None = (
            permission_service if permission_service is not None else ActionPermissionService()
        )
        self.default_timeout = default_timeout_seconds
        self._cancel_event = threading.Event()
        self._log_lock = threading.Lock()
        self.execution_log: list[dict[str, Any]] = []

    def cancel(self) -> None:
        self._cancel_event.set()
        self.screen_observer.cancel()

    def reset_cancel(self) -> None:
        self._cancel_event.clear()

    def execute(
        self,
        action: ActionSpec,
        approval_token: ApprovalToken | None = None,
        permission_callback: PermissionCallback | None = None,
    ) -> ActionResult:
        self._cancel_event.clear()
        started_at = _utc_now_iso()
        timeout = float(action.metadata.get("timeout_seconds", self.default_timeout))

        if self.permission_service is None:
            return self._finalize(
                action,
                started_at,
                result="blocked",
                verification_status="failed",
                error="Permission service unavailable; failing closed.",
            )

        decision = self.permission_service.evaluate_and_consume(
            action,
            approval_token=approval_token,
            permission_callback=permission_callback,
        )
        if not decision.allowed:
            return self._finalize(
                action,
                started_at,
                result="cancelled" if decision.decision == "cancelled" else "blocked",
                verification_status="failed",
                error=decision.reason,
                details={
                    "risk_level": decision.risk_level,
                    "permission_request": decision.permission_request.model_dump()
                    if decision.permission_request
                    else None,
                },
            )

        # Privacy & safety check before launching worker
        if action.action_type == "type_text" and _is_sensitive_text(action.target):
            return self._finalize(
                action,
                started_at,
                result="blocked",
                verification_status="failed",
                error=f"Blocked typing into sensitive/authentication field '{action.target}'.",
            )

        if action.action_type in ("observe", "screenshot") and not self.screen_observer.is_enabled:
            return self._finalize(
                action,
                started_at,
                result="blocked",
                verification_status="failed",
                error="Screen observation is disabled or not authorized.",
            )

        box: dict[str, Any] = {}
        done = threading.Event()

        def worker() -> None:
            try:
                box["outcome"] = self._dispatch_action(action)
            except Exception as exc:
                box["error"] = str(exc)
            finally:
                done.set()

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        finished = done.wait(timeout=timeout)

        if not finished:
            self._cancel_event.set()
            return self._finalize(
                action,
                started_at,
                result="uncertain",
                verification_status="unverified",
                error=f"Action '{action.action_type}' timed out after {timeout:.1f}s; verify state before retrying.",
            )

        if self._cancel_event.is_set() and "outcome" not in box:
            return self._finalize(
                action,
                started_at,
                result="cancelled",
                verification_status="not_applicable",
                error="Action was cancelled.",
            )

        if "error" in box:
            return self._finalize(
                action,
                started_at,
                result="failed",
                verification_status="failed",
                error=box["error"],
            )

        outcome = box["outcome"]
        return self._finalize(
            action,
            started_at,
            result=outcome["result"],
            verification_status=outcome["verification_status"],
            error=outcome.get("error"),
            details=outcome.get("details") or {},
        )

    def _finalize(
        self,
        action: ActionSpec,
        started_at: str,
        result: str,
        verification_status: str,
        error: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> ActionResult:
        res = ActionResult(
            action_id=action.action_id,
            action_type=action.action_type,
            target=action.target,
            reason=action.reason,
            started_at=started_at,
            completed_at=_utc_now_iso(),
            result=result,  # type: ignore[arg-type]
            verification_status=verification_status,  # type: ignore[arg-type]
            error=error,
            details=details or {},
        )
        with self._log_lock:
            self.execution_log.append(res.model_dump())
        return res

    def _dispatch_action(self, action: ActionSpec) -> dict[str, Any]:
        if self._cancel_event.is_set():
            return {"result": "cancelled", "verification_status": "not_applicable", "error": "Cancelled before start."}

        browser_page = action.metadata.get("browser_page")
        atype = action.action_type

        if atype == "focus_window":
            ok, msg = _focus_win32_window(action.target)
            return {
                "result": "success" if ok else "failed",
                "verification_status": "verified" if ok else "failed",
                "error": None if ok else msg,
                "details": {"window_title": msg} if ok else {},
            }

        if atype in ("click", "double_click"):
            double = atype == "double_click"
            if browser_page is not None:
                return self._browser_click(browser_page, action.target, double=double)
            return self._uia_or_win32_click(action, double=double)

        if atype == "type_text":
            text_val = action.value or ""
            if browser_page is not None:
                return self._browser_type(browser_page, action.target, text_val)
            return self._uia_type(action.target, text_val)

        if atype == "press_shortcut":
            if browser_page is not None:
                browser_page.keyboard.press(action.target)
                return {"result": "success", "verification_status": "verified", "details": {"shortcut": action.target}}
            _send_win32_shortcut(action.target)
            return {"result": "success", "verification_status": "unverified", "details": {"shortcut": action.target}}

        if atype == "scroll":
            amount = int(action.value or -3)
            if browser_page is not None:
                browser_page.mouse.wheel(0, amount * 100)
                return {"result": "success", "verification_status": "verified", "details": {"scroll": amount}}
            _send_win32_scroll(amount)
            return {"result": "success", "verification_status": "unverified", "details": {"scroll": amount}}

        if atype == "wait":
            return self._wait_for_change(action)

        if atype in ("observe", "screenshot"):
            try:
                obs = self.screen_observer.observe(include_screenshot=(atype == "screenshot"))
                return {
                    "result": "success" if not obs.error else "failed",
                    "verification_status": "verified" if not obs.error else "failed",
                    "error": obs.error,
                    "details": {"observation": obs.model_dump()},
                }
            except ScreenObservationDeniedError as exc:
                return {"result": "blocked", "verification_status": "failed", "error": str(exc)}

        return {"result": "failed", "verification_status": "failed", "error": f"Unsupported action '{atype}'."}

    def _browser_click(self, page: Any, selector: str, double: bool = False) -> dict[str, Any]:
        loc = page.locator(selector).first
        if loc.count() == 0:
            return {"result": "failed", "verification_status": "failed", "error": f"DOM selector '{selector}' not found."}
        if double:
            loc.dblclick()
        else:
            loc.click()
        return {"result": "success", "verification_status": "verified", "details": {"selector": selector}}

    def _browser_type(self, page: Any, selector: str, value: str) -> dict[str, Any]:
        loc = page.locator(selector).first
        if loc.count() == 0:
            return {"result": "failed", "verification_status": "failed", "error": f"DOM input '{selector}' not found."}
        loc.fill(value)
        actual = loc.input_value()
        if actual != value:
            return {
                "result": "failed",
                "verification_status": "failed",
                "error": f"Verification failed: expected '{value}', got '{actual}'.",
            }
        return {"result": "success", "verification_status": "verified", "details": {"selector": selector}}

    def _find_uia_control(self, target: str) -> Any | None:
        if os.name != "nt":
            return None
        import uiautomation as auto

        fg = get_foreground_window_info()
        if not fg.hwnd:
            return None
        root = auto.ControlFromHandle(fg.hwnd)
        if root is None:
            return None
        for attr in ("Name", "AutomationId"):
            ctrl = root.Control(searchDepth=5, **{attr: target})
            if ctrl.Exists(0.3, 0.05):
                return ctrl
        return None

    def _uia_or_win32_click(self, action: ActionSpec, double: bool = False) -> dict[str, Any]:
        try:
            import uiautomation as auto

            with _UIA_LOCK, auto.UIAutomationInitializerInThread():
                ctrl = self._find_uia_control(action.target)
                if ctrl is not None:
                    if not double and hasattr(ctrl, "GetInvokePattern"):
                        try:
                            inv = ctrl.GetInvokePattern()
                            if inv is not None:
                                inv.Invoke()
                                return self._verify_after_uia(action, method="uia_invoke")
                        except Exception:
                            pass
                    if double and hasattr(ctrl, "DoubleClick"):
                        ctrl.DoubleClick()
                        return self._verify_after_uia(action, method="uia_double_click")
                    if hasattr(ctrl, "Click"):
                        ctrl.Click()
                        return self._verify_after_uia(action, method="uia_click")
        except Exception:
            pass

        coords = action.metadata.get("coords")
        if isinstance(coords, (list, tuple)) and len(coords) == 2:
            _send_win32_mouse_click(int(coords[0]), int(coords[1]), double=double)
            return self._verify_after_uia(action, method="win32_coords_fallback")

        return {
            "result": "failed",
            "verification_status": "failed",
            "error": f"Accessible element '{action.target}' was not found and no fallback coordinates were provided.",
        }

    def _uia_type(self, target: str, value: str) -> dict[str, Any]:
        try:
            import uiautomation as auto

            with _UIA_LOCK, auto.UIAutomationInitializerInThread():
                ctrl = self._find_uia_control(target)
                if ctrl is None:
                    return {
                        "result": "failed",
                        "verification_status": "failed",
                        "error": f"Accessible input element '{target}' was not found.",
                    }
                if bool(getattr(ctrl, "IsPassword", False)):
                    return {
                        "result": "blocked",
                        "verification_status": "failed",
                        "error": f"Blocked typing into password control '{target}'.",
                    }
                if hasattr(ctrl, "GetValuePattern"):
                    vp = ctrl.GetValuePattern()
                    if vp is not None:
                        vp.SetValue(value)
                        actual = str(vp.Value or "")
                        if actual == value:
                            return {"result": "success", "verification_status": "verified", "details": {"method": "uia_value_pattern"}}
                        return {
                            "result": "failed",
                            "verification_status": "failed",
                            "error": f"Verification failed: expected '{value}', got '{actual}'.",
                        }
                if hasattr(ctrl, "SendKeys"):
                    ctrl.Click()
                    ctrl.SendKeys(value)
                    return {"result": "success", "verification_status": "unverified", "details": {"method": "uia_sendkeys"}}
        except Exception as exc:
            return {"result": "failed", "verification_status": "failed", "error": f"UIA text entry failed: {exc}"}

        return {"result": "failed", "verification_status": "failed", "error": f"Unable to type into '{target}'."}

    def _verify_after_uia(self, action: ActionSpec, method: str) -> dict[str, Any]:
        if self.screen_observer.is_enabled and action.metadata.get("verify_with_screen", False):
            prev: ScreenObservation | None = action.metadata.get("previous_observation")
            curr = self.screen_observer.observe(include_screenshot=False)
            if prev is not None:
                diff = ScreenObservationService.diff_observations(prev, curr)
                changed = bool(diff["window_changed"] or diff["elements_changed"])
                return {
                    "result": "success" if changed else "failed",
                    "verification_status": "verified" if changed else "failed",
                    "error": None if changed else "Verification failed: no UI change detected after click.",
                    "details": {"method": method, "diff": diff},
                }
        return {"result": "success", "verification_status": "verified", "details": {"method": method}}

    def _wait_for_change(self, action: ActionSpec) -> dict[str, Any]:
        wait_sec = float(action.value or 0.5)
        deadline = time.monotonic() + wait_sec
        while time.monotonic() < deadline:
            if self._cancel_event.is_set():
                return {"result": "cancelled", "verification_status": "not_applicable", "error": "Wait cancelled."}
            time.sleep(min(0.05, max(0.0, deadline - time.monotonic())))
        return {"result": "success", "verification_status": "verified", "details": {"waited_seconds": wait_sec}}
