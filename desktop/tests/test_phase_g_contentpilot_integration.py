"""Automated tests for Phase G: ContentPilot A01-A08 Workflow Integration."""

import threading
import time

from desktop.agent.controller import DesktopAgentController
from desktop.agent.schemas import AgentStateV2
from desktop.assistant_client import BackendConnectionError
from desktop.floating_assistant import FloatingVoiceAssistant
from desktop.state_machine import AssistantState, AssistantStateMachine


def test_content_intent_classification_and_duplicate_task_prevention(monkeypatch) -> None:
    ctrl = DesktopAgentController()
    create_calls = {"n": 0}

    def fake_create(cmd, input_mode="text"):
        create_calls["n"] += 1
        return {
            "id": "cp-task-1",
            "project_id": "proj-1",
            "title": "AI Trends LinkedIn",
            "niche": "AI",
            "status": "waiting_for_user",
            "current_stage": "intent_confirmation",
            "specification": {"niche": "AI", "deliverables": ["research_report", "linkedin_post", "html_css_design"]},
        }

    monkeypatch.setattr(ctrl.backend_client, "create_task", fake_create)
    cmd = "Research current AI trends, prepare a LinkedIn post, generate design prompts, and export the final content."
    r1 = ctrl.run_instruction(cmd)
    r2 = ctrl.run_instruction(cmd)
    assert r1.delegated_to_contentpilot is True
    assert r2.delegated_to_contentpilot is True
    assert create_calls["n"] == 1  # Duplicate task creation prevented


def test_end_to_end_content_workflow_preserves_approval_gate_and_export_output(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        task_base = {
            "id": "cp-e2e-1",
            "project_id": "proj-9",
            "title": "AI Startups India",
            "niche": "AI",
            "region": "India",
            "status": "waiting_for_user",
            "current_stage": "intent_confirmation",
            "intent_confirmed": False,
            "specification": {"niche": "AI", "deliverables": ["research_report", "linkedin_post", "canva_design", "html_css_design"]},
        }
        monkeypatch.setattr(app.client, "create_task", lambda txt, input_mode="text": dict(task_base))
        monkeypatch.setattr(app.client, "confirm_intent", lambda t: {**t, "status": "queued", "current_stage": "research_ready", "intent_confirmed": True})
        monkeypatch.setattr(app.client, "run_research", lambda _tid: {"status": "waiting_for_user", "current_stage": "content_approval"})
        monkeypatch.setattr(
            app.client,
            "get_task",
            lambda _tid: {
                **task_base,
                "status": "waiting_for_user",
                "current_stage": "content_approval",
                "intent_confirmed": True,
            },
        )
        monkeypatch.setattr(
            app.client,
            "get_task_events",
            lambda _tid: [
                {"event_type": "research.completed", "status": "completed"},
                {"event_type": "content.generated", "status": "waiting_for_user"},
                {"event_type": "approval.required", "status": "waiting_for_user"},
            ],
        )

        # 1. Text command -> Intent confirmation
        app.text_entry.insert("1.0", "Research AI startups in India and prepare a LinkedIn post")
        app._submit_text_command()
        deadline = time.monotonic() + 2.0
        while app.sm.snapshot.state == AssistantState.PROCESSING and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()
        assert app.sm.snapshot.state == AssistantState.AWAITING_CONFIRMATION
        assert "canva_design, html_css_design" in app.sm.snapshot.bubble_text

        # 2. Confirm intent -> A03-A05 -> pauses at content_approval (never auto-approves!)
        app._confirm_and_run()
        deadline = time.monotonic() + 2.0
        while app.sm.snapshot.state == AssistantState.WORKING and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()

        snap = app.sm.snapshot
        assert snap.status_label == "Awaiting Content Approval"
        assert snap.v2_state == AgentStateV2.AWAITING_PERMISSION
        assert "cp-e2e-1"[:8] in snap.active_app
        assert any("research.completed" in line for line in snap.timeline)

        # 3. Export after dashboard approval -> Completed with output location
        monkeypatch.setattr(app.client, "export_task", lambda _tid: {"status": "completed", "quality_report": {"overall_status": "completed", "missing_assets": []}})
        monkeypatch.setattr(
            app.client,
            "get_task",
            lambda _tid: {**task_base, "status": "completed", "current_stage": "final_output", "intent_confirmed": True},
        )
        monkeypatch.setattr(app.client, "get_quality_report", lambda _tid: {"overall_status": "completed", "missing_assets": []})

        app._run_export_for_active_task()
        deadline = time.monotonic() + 2.0
        while app.sm.snapshot.v2_state != AgentStateV2.COMPLETED and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()

        done_snap = app.sm.snapshot
        assert done_snap.status_label == "Completed"
        assert "04_Final_Report" in done_snap.bubble_text
    finally:
        app.close()


def test_export_failure_and_backend_disconnect_recovery(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        app.sm.sync_from_backend_task(
            {"id": "cp-exp-fail", "project_id": "p1", "title": "Export Fail", "status": "partially_completed", "current_stage": "final_output"}
        )

        # Export failure surfaces truthfully
        monkeypatch.setattr(app.client, "export_task", lambda _tid: (_ for _ in ()).throw(BackendConnectionError("Backend offline during export")))
        app._run_export_for_active_task()
        deadline = time.monotonic() + 2.0
        while app.sm.snapshot.state != AssistantState.ERROR and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()
        assert app.sm.snapshot.state == AssistantState.ERROR
        assert "Backend offline during export" in app.sm.snapshot.error_message
    finally:
        app.close()


def test_timeline_and_design_selection_sync_in_state_machine() -> None:
    sm = AssistantStateMachine()
    snap = sm.sync_from_backend_task(
        {
            "id": "t-partial-1",
            "project_id": "p-1",
            "title": "Design Task",
            "status": "partially_completed",
            "current_stage": "final_output",
            "specification": {"deliverables": ["research_report", "canva_design", "html_css_design"]},
        },
        events=[{"event_type": "design.render.completed", "status": "completed"}],
        quality_report={"overall_status": "partially_completed", "missing_assets": ["canva_design"]},
    )
    assert snap.status_label == "Preparing Designs"
    assert "Pending assets: canva_design" in snap.bubble_text
    assert any("design.render.completed" in t for t in snap.timeline)
