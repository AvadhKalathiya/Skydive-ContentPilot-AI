"""Automated tests for Phase C: DesktopActionService (UIA, Playwright DOM, Win32 fallback, verification, safety)."""

import os
import time
from types import SimpleNamespace

import pytest

from desktop.agent.action_engine import DesktopActionService
from desktop.agent.schemas import ActionSpec, ScreenObservation, UIElementInfo, WindowInfo
from desktop.agent.screen_observation import ScreenObservationService


def test_uia_click_and_type_with_verification(monkeypatch) -> None:
    clicked = False
    typed_val = ""

    class FakeInvoke:
        def Invoke(self):
            nonlocal clicked
            clicked = True

    class FakeValue:
        @property
        def Value(self):
            return typed_val

        def SetValue(self, v: str):
            nonlocal typed_val
            typed_val = v

    class FakeRoot:
        def Control(self, searchDepth=5, **kwargs):
            name = kwargs.get("Name") or kwargs.get("AutomationId")
            if name == "SearchButton":
                return SimpleNamespace(
                    Exists=lambda *_a: True,
                    GetInvokePattern=lambda: FakeInvoke(),
                )
            if name == "QueryInput":
                return SimpleNamespace(
                    Exists=lambda *_a: True,
                    IsPassword=False,
                    GetValuePattern=lambda: FakeValue(),
                )
            return SimpleNamespace(Exists=lambda *_a: False)

    class FakeAuto:
        class UIAutomationInitializerInThread:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        @staticmethod
        def ControlFromHandle(_hwnd):
            return FakeRoot()

    import sys
    monkeypatch.setitem(sys.modules, "uiautomation", FakeAuto)
    monkeypatch.setattr(
        "desktop.agent.action_engine.get_foreground_window_info",
        lambda: WindowInfo(hwnd=101, title="Test App"),
    )

    svc = DesktopActionService()

    res_click = svc.execute(
        ActionSpec(action_id="a1", action_type="click", target="SearchButton", reason="Run search")
    )
    assert clicked is True
    assert res_click.result == "success"
    assert res_click.verification_status == "verified"

    res_type = svc.execute(
        ActionSpec(action_id="a2", action_type="type_text", target="QueryInput", value="AI startups", reason="Enter query")
    )
    assert typed_val == "AI startups"
    assert res_type.result == "success"
    assert res_type.verification_status == "verified"
    assert len(svc.execution_log) == 2


def test_sensitive_password_typing_blocked_and_missing_element_fails(monkeypatch) -> None:
    svc = DesktopActionService()

    blocked = svc.execute(
        ActionSpec(action_id="a_pw", action_type="type_text", target="PasswordField", value="secret", reason="Login")
    )
    assert blocked.result == "blocked"
    assert blocked.verification_status == "failed"

    monkeypatch.setattr(
        "desktop.agent.action_engine.get_foreground_window_info",
        lambda: WindowInfo(hwnd=0, title=""),
    )
    missing = svc.execute(
        ActionSpec(action_id="a_miss", action_type="click", target="NonExistentBtn", reason="Click missing")
    )
    assert missing.result == "failed"
    assert missing.verification_status == "failed"


def test_browser_dom_click_type_shortcut_and_scroll() -> None:
    events: list[str] = []
    input_state = {"val": ""}

    class FakeLocator:
        def __init__(self, selector: str) -> None:
            self.selector = selector
            self.first = self

        def count(self) -> int:
            return 1 if self.selector != "#missing" else 0

        def click(self) -> None:
            events.append(f"click:{self.selector}")

        def dblclick(self) -> None:
            events.append(f"dblclick:{self.selector}")

        def fill(self, v: str) -> None:
            input_state["val"] = v

        def input_value(self) -> str:
            return input_state["val"]

    fake_page = SimpleNamespace(
        locator=lambda sel: FakeLocator(sel),
        keyboard=SimpleNamespace(press=lambda k: events.append(f"key:{k}")),
        mouse=SimpleNamespace(wheel=lambda dx, dy: events.append(f"wheel:{dy}")),
    )

    svc = DesktopActionService()
    r1 = svc.execute(ActionSpec(action_id="b1", action_type="click", target="#go", reason="Click", metadata={"browser_page": fake_page}))
    r2 = svc.execute(ActionSpec(action_id="b2", action_type="type_text", target="#q", value="hello", reason="Type", metadata={"browser_page": fake_page}))
    r3 = svc.execute(ActionSpec(action_id="b3", action_type="press_shortcut", target="Enter", reason="Submit", metadata={"browser_page": fake_page}))
    r4 = svc.execute(ActionSpec(action_id="b4", action_type="scroll", target="page", value="-2", reason="Scroll", metadata={"browser_page": fake_page}))
    r5 = svc.execute(ActionSpec(action_id="b5", action_type="click", target="#missing", reason="Missing", metadata={"browser_page": fake_page}))

    assert r1.result == "success" and r1.verification_status == "verified"
    assert r2.result == "success" and r2.verification_status == "verified"
    assert r3.result == "success" and "key:Enter" in events
    assert r4.result == "success" and "wheel:-200" in events
    assert r5.result == "failed" and r5.verification_status == "failed"


def test_verification_failure_when_no_ui_change_detected(monkeypatch) -> None:
    obs_same = ScreenObservation(
        observation_id="o1",
        timestamp="2026-01-01T00:00:00Z",
        authorized=True,
        window=WindowInfo(hwnd=5, title="Static App"),
        elements=[UIElementInfo(element_id="e1", control_type="ButtonControl", name="Apply")],
    )
    observer = ScreenObservationService(enabled=True)
    monkeypatch.setattr(observer, "observe", lambda include_screenshot=False: obs_same)

    svc = DesktopActionService(screen_observer=observer)
    monkeypatch.setattr("desktop.agent.action_engine._send_win32_mouse_click", lambda x, y, double=False: None)
    monkeypatch.setattr(
        "desktop.agent.action_engine.get_foreground_window_info",
        lambda: WindowInfo(hwnd=0, title=""),
    )

    res = svc.execute(
        ActionSpec(
            action_id="v1",
            action_type="click",
            target="Apply",
            reason="Click Apply",
            metadata={"coords": (100, 100), "verify_with_screen": True, "previous_observation": obs_same},
        )
    )
    assert res.result == "failed"
    assert res.verification_status == "failed"
    assert "no UI change detected" in (res.error or "")


def test_timeout_cancellation_and_unavailable_window(monkeypatch) -> None:
    svc = DesktopActionService(default_timeout_seconds=0.05)
    monkeypatch.setattr(svc, "_dispatch_action", lambda _a: (time.sleep(0.3), {"result": "success", "verification_status": "verified"})[1])
    res_to = svc.execute(ActionSpec(action_id="t1", action_type="wait", target="ui", value="0.3", reason="Wait"))
    assert res_to.result == "uncertain"
    assert res_to.verification_status == "unverified"

    svc2 = DesktopActionService(default_timeout_seconds=2.0)

    def cancel_wait(_a):
        svc2.cancel()
        return svc2._wait_for_change(ActionSpec(action_id="w1", action_type="wait", target="ui", value="0.5", reason="Wait"))

    monkeypatch.setattr(svc2, "_dispatch_action", cancel_wait)
    res_can = svc2.execute(ActionSpec(action_id="c1", action_type="wait", target="ui", value="0.5", reason="Wait"))
    assert res_can.result == "cancelled"

    # Unavailable window focus
    if os.name == "nt":
        res_win = DesktopActionService().execute(
            ActionSpec(action_id="f1", action_type="focus_window", target="DefinitelyNonExistentWindowTitle_XYZ_999", reason="Focus")
        )
        assert res_win.result == "failed"
        assert res_win.verification_status == "failed"


def test_screen_observation_action_remains_blocked_unless_authorized() -> None:
    svc = DesktopActionService()
    res = svc.execute(ActionSpec(action_id="o1", action_type="observe", target="screen", reason="Inspect"))
    assert res.result == "blocked"
    assert svc.screen_observer.is_enabled is False
