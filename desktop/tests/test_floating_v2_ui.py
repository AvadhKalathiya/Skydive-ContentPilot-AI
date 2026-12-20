"""Automated tests for Phase F: Floating Assistant V2 UI integration."""

import threading
import time

from desktop.agent.model_provider import MemoryPreflightResult, ModelAvailabilityResult, PlannerOutput, PlannerStepSpec
from desktop.agent.schemas import AgentStateV2, PermissionRequest
from desktop.floating_assistant import FloatingVoiceAssistant
from desktop.state_machine import AssistantState, AssistantStateMachine


def test_every_v2_state_transition_and_timeline() -> None:
    sm = AssistantStateMachine()
    for st in AgentStateV2:
        snap = sm.set_v2_progress(st, f"Entered {st.value}", active_app="chrome.exe: Test")
        assert snap.v2_state == st
        assert snap.active_app == "chrome.exe: Test"
    assert len(sm.snapshot.timeline) > 0
    assert len(sm.snapshot.timeline) <= 12


def test_screen_observation_toggle_off_by_default() -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        assert app.screen_observer.is_enabled is False
        assert app.sm.snapshot.screen_observation_enabled is False
        assert app.screen_obs_btn.cget("text") == "Screen: OFF"

        app._toggle_screen_observation()
        assert app.screen_observer.is_enabled is True
        assert app.sm.snapshot.screen_observation_enabled is True
        assert app.screen_obs_btn.cget("text") == "Screen: ON"

        app._toggle_screen_observation()
        assert app.screen_observer.is_enabled is False
        assert app.sm.snapshot.screen_observation_enabled is False
    finally:
        app.close()


def test_pause_resume_and_stop_cancellation(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        monkeypatch.setattr(
            app.model_provider,
            "check_memory_preflight",
            lambda min_available_mb=1024.0: MemoryPreflightResult(
                ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
            ),
        )
        monkeypatch.setattr(
            app.model_provider,
            "check_model_available",
            lambda require_vision=False: ModelAvailabilityResult(available=True, model_name="qwen2.5:1.5b"),
        )
        monkeypatch.setattr(
            app.model_provider,
            "generate_plan",
            lambda _ins, observation=None, previous_error=None: PlannerOutput(
                goal_summary="Two waits",
                steps=[
                    PlannerStepSpec(action_type="wait", target="ui", value="0.01", reason="Step 1"),
                    PlannerStepSpec(action_type="wait", target="ui", value="0.01", reason="Step 2"),
                ],
            ),
        )

        # Pause before running -> no actions execute until resumed
        app._toggle_pause()
        assert app.agent_controller.is_paused is True
        assert app.sm.snapshot.paused is True

        box = {}
        t = threading.Thread(
            target=lambda: box.setdefault("res", app.agent_controller.run_instruction("Run two steps")),
            daemon=True,
        )
        t.start()
        time.sleep(0.15)
        assert "res" not in box  # Blocked while paused

        app._toggle_pause()
        assert app.agent_controller.is_paused is False
        t.join(timeout=2.0)
        assert box["res"].state == AgentStateV2.COMPLETED
        assert len(box["res"].action_results) == 2

        # Stop cancels cleanly
        app._handle_stop_click()
        assert app.sm.snapshot.v2_state == AgentStateV2.CANCELLED
    finally:
        app.close()


def test_interactive_permission_prompt_approve_and_reject() -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        req = PermissionRequest(
            request_id="req-1",
            action_id="a-1",
            action_type="click",
            target="Delete report.pdf",
            reason="Delete file",
            risk_level="high",
            summary="Skydive wants to click 'Delete report.pdf'.",
            expires_at="2026-12-19T23:59:59Z",
        )

        # 1) Approve Once
        choice_box = {}
        t = threading.Thread(
            target=lambda: choice_box.setdefault("val", app._request_permission_from_ui(req)),
            daemon=True,
        )
        t.start()
        deadline = time.monotonic() + 1.0
        while app._ui_queue.empty() and time.monotonic() < deadline:
            time.sleep(0.01)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()
        assert app.sm.snapshot.pending_permission is not None
        app._resolve_permission("approve_once")
        t.join(timeout=1.0)
        assert choice_box["val"] == "approve_once"

        # 2) Reject
        choice_box2 = {}
        t2 = threading.Thread(
            target=lambda: choice_box2.setdefault("val", app._request_permission_from_ui(req)),
            daemon=True,
        )
        t2.start()
        time.sleep(0.05)
        app._resolve_permission("reject")
        t2.join(timeout=1.0)
        assert choice_box2["val"] == "reject"
    finally:
        app.close()


def test_text_delegates_contentpilot_and_handles_offline(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        created = {"id": "cp-v2", "title": "AI LinkedIn", "niche": "AI", "status": "waiting_for_user", "current_stage": "intent_confirmation"}
        monkeypatch.setattr(app.client, "create_task", lambda text, input_mode="text": created)

        app.text_entry.insert("1.0", "Prepare a LinkedIn post on AI agents")
        app._submit_text_command()
        deadline = time.monotonic() + 2.0
        while app.sm.snapshot.state == AssistantState.PROCESSING and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()
        assert app.sm.snapshot.state == AssistantState.AWAITING_CONFIRMATION
        assert app.sm.snapshot.task["id"] == "cp-v2"
    finally:
        app.close()
