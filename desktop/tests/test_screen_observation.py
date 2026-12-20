"""Automated tests for Phase B: ScreenObservationService (privacy, redaction, Win32, UIA, timeouts)."""

import os
import threading
import time
from types import SimpleNamespace

import pytest

from desktop.agent.schemas import ScreenObservation, UIElementInfo, WindowInfo
from desktop.agent.screen_observation import (
    ScreenObservationDeniedError,
    ScreenObservationService,
    get_foreground_window_info,
)


def test_screen_observation_disabled_by_default_and_requires_authorization() -> None:
    svc = ScreenObservationService()
    assert svc.is_enabled is False

    with pytest.raises(ScreenObservationDeniedError):
        svc.observe()

    svc.authorize()
    assert svc.is_enabled is True
    with pytest.raises(ScreenObservationDeniedError):
        svc.observe(authorized=False)

    svc.revoke()
    assert svc.is_enabled is False
    with pytest.raises(ScreenObservationDeniedError):
        svc.observe()


def test_unavailable_window_handled_gracefully() -> None:
    svc = ScreenObservationService(
        enabled=True,
        window_inspector=lambda: WindowInfo(),
    )
    obs = svc.observe()
    assert obs.authorized is True
    assert obs.elements == []
    assert "No active window" in obs.summary
    assert any("No active foreground window" in w for w in obs.warnings)


def test_password_otp_pin_cvv_redaction_and_sensitive_screenshot_block(monkeypatch) -> None:
    class FakeValuePattern:
        def __init__(self, val: str) -> None:
            self.Value = val

    class FakeCtrl:
        def __init__(self, ctype: str, name: str, auto_id: str, val: str, is_pw: bool = False, children=None):
            self.ControlTypeName = ctype
            self.Name = name
            self.AutomationId = auto_id
            self._val = val
            self.IsPassword = is_pw
            self.IsEnabled = True
            self.BoundingRectangle = SimpleNamespace(left=0, top=0, right=100, bottom=30)
            self._children = children or []

        def GetValuePattern(self):
            return FakeValuePattern(self._val)

        def GetChildren(self):
            return self._children

    root = FakeCtrl(
        "WindowControl",
        "Account Portal",
        "mainWin",
        "",
        children=[
            FakeCtrl("EditControl", "Username", "userField", "alice@example.com"),
            FakeCtrl("EditControl", "Password", "pwField", "SuperSecret123!", is_pw=True),
            FakeCtrl("EditControl", "OTP Code", "otpInput", "492811"),
            FakeCtrl("EditControl", "Card CVV", "cvvBox", "999"),
            FakeCtrl("ButtonControl", "Continue", "btnNext", ""),
        ],
    )

    class FakeAuto:
        class UIAutomationInitializerInThread:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        @staticmethod
        def ControlFromHandle(_hwnd):
            return root

    import sys
    monkeypatch.setitem(sys.modules, "uiautomation", FakeAuto)

    screenshot_called = False

    def fake_shot(_bounds):
        nonlocal screenshot_called
        screenshot_called = True
        return b"\x89PNGfake"

    svc = ScreenObservationService(
        enabled=True,
        window_inspector=lambda: WindowInfo(hwnd=12345, title="Account Portal", process_name="chrome.exe", pid=100),
        screenshot_capturer=fake_shot,
    )
    obs = svc.observe(include_screenshot=True)

    assert obs.redacted_count == 3
    values_by_name = {e.name: e.value for e in obs.elements}
    assert values_by_name["Username"] == "alice@example.com"
    assert values_by_name["Password"] == "[REDACTED]"
    assert values_by_name["OTP Code"] == "[REDACTED]"
    assert values_by_name["Card CVV"] == "[REDACTED]"
    # Screenshot must be blocked when sensitive fields are present
    assert screenshot_called is False
    assert obs.screenshot_captured is False
    assert any("Screenshot skipped" in w for w in obs.warnings)


def test_on_demand_screenshot_in_memory_not_persisted(monkeypatch) -> None:
    import sys

    class FakeAuto:
        class UIAutomationInitializerInThread:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        @staticmethod
        def ControlFromHandle(_hwnd):
            return SimpleNamespace(
                ControlTypeName="WindowControl",
                Name="Notepad",
                AutomationId="notepad",
                IsPassword=False,
                IsEnabled=True,
                BoundingRectangle=SimpleNamespace(left=0, top=0, right=500, bottom=400),
                GetChildren=lambda: [],
            )

    monkeypatch.setitem(sys.modules, "uiautomation", FakeAuto)

    svc = ScreenObservationService(
        enabled=True,
        window_inspector=lambda: WindowInfo(hwnd=777, title="Untitled - Notepad", process_name="notepad.exe", pid=200),
        screenshot_capturer=lambda _b: b"\x89PNG_TEST_BYTES",
    )

    obs_no_shot = svc.observe(include_screenshot=False)
    assert obs_no_shot.screenshot_captured is False
    assert svc.last_screenshot_bytes is None

    obs_with_shot = svc.observe(include_screenshot=True)
    assert obs_with_shot.screenshot_captured is True
    assert obs_with_shot.screenshot_bytes_len == len(b"\x89PNG_TEST_BYTES")
    assert obs_with_shot.screenshot_persisted is False
    assert svc.last_screenshot_bytes == b"\x89PNG_TEST_BYTES"


def test_timeout_recovery_and_cancellation() -> None:
    def slow_collect(include_screenshot: bool = False):
        time.sleep(0.5)
        return {
            "window": WindowInfo(hwnd=1, title="Slow App"),
            "elements": [],
            "summary": "Slow",
            "redacted_count": 0,
            "screenshot_bytes": None,
            "warnings": [],
        }

    svc = ScreenObservationService(
        enabled=True,
        window_inspector=lambda: WindowInfo(hwnd=1, title="Slow App"),
    )
    svc._collect_observation_sync = slow_collect  # type: ignore[method-assign]

    obs = svc.observe(timeout_seconds=0.05)
    assert obs.timed_out is True
    assert obs.window.title == "Slow App"

    # Cancellation during wait
    def cancellable_collect(include_screenshot: bool = False):
        svc.cancel()
        return {
            "window": WindowInfo(hwnd=1, title="Cancelled App"),
            "elements": [],
            "summary": "Cancelled",
            "redacted_count": 0,
            "screenshot_bytes": None,
            "warnings": [],
        }

    svc._collect_observation_sync = cancellable_collect  # type: ignore[method-assign]
    obs_cancel = svc.observe(timeout_seconds=1.0)
    assert obs_cancel.cancelled is True


def test_diff_observations_detects_changes() -> None:
    obs1 = ScreenObservation(
        observation_id="1",
        timestamp="2026-01-01T00:00:00Z",
        authorized=True,
        window=WindowInfo(hwnd=10, title="Browser"),
        elements=[UIElementInfo(element_id="el_1", control_type="ButtonControl", name="Search")],
    )
    obs2 = ScreenObservation(
        observation_id="2",
        timestamp="2026-01-01T00:00:01Z",
        authorized=True,
        window=WindowInfo(hwnd=10, title="Browser - Results"),
        elements=[
            UIElementInfo(element_id="el_1", control_type="ButtonControl", name="Search"),
            UIElementInfo(element_id="el_2", control_type="TextControl", name="5 Results"),
        ],
    )
    diff = ScreenObservationService.diff_observations(obs1, obs2)
    assert diff["window_changed"] is True
    assert diff["elements_changed"] is True
    assert diff["previous_count"] == 1
    assert diff["current_count"] == 2


def test_live_windows_foreground_window_and_uia_smoke() -> None:
    if os.name != "nt":
        pytest.skip("Windows-only live UIA check")
    win = get_foreground_window_info()
    assert isinstance(win, WindowInfo)
    svc = ScreenObservationService(enabled=True, max_depth=2, max_elements=15, default_timeout_seconds=3.0)
    obs = svc.observe(include_screenshot=False)
    assert obs.authorized is True
    assert obs.timed_out is False or "timed out" in obs.summary.lower()
