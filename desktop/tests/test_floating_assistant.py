"""Automated tests for the Windows floating desktop assistant module."""

import io
import os
from pathlib import Path
import time
import wave

import httpx
import pytest

from desktop.assistant_client import AssistantBackendClient, BackendConnectionError, RequestCancelledError
from desktop.audio_recorder import AudioRecorderError, WindowsAudioRecorder
from desktop.floating_assistant import FloatingVoiceAssistant
from desktop.startup_manager import WindowsStartupManager
from desktop.state_machine import AssistantState, AssistantStateMachine


def test_state_machine_full_lifecycle_and_duplicate_guards() -> None:
    sm = AssistantStateMachine()
    assert sm.snapshot.state == AssistantState.IDLE

    sid = sm.begin_listening()
    assert sid is not None
    assert sm.snapshot.state == AssistantState.LISTENING

    # Duplicate mic session must be rejected
    assert sm.begin_listening() is None
    assert sm.begin_processing_text("test") is None

    assert sm.begin_transcribing(sid) is True
    assert sm.snapshot.state == AssistantState.TRANSCRIBING

    assert sm.set_processing_command(sid, "Research AI agents in India") is True
    assert sm.snapshot.state == AssistantState.PROCESSING
    assert "I heard: Research AI agents in India" in sm.snapshot.bubble_text

    task = {"id": "t-1", "niche": "AI Engineering", "selected_topic": "Agents", "region": "India"}
    assert sm.set_awaiting_confirmation(sid, task) is True
    assert sm.snapshot.state == AssistantState.AWAITING_CONFIRMATION

    assert sm.begin_working(sid) is True
    assert sm.snapshot.state == AssistantState.WORKING

    assert sm.set_response(sid, "Ready for review in Dashboard", task=task) is True
    assert sm.snapshot.state == AssistantState.RESPONSE


def test_stop_command_and_cancel_invalidate_session() -> None:
    sm = AssistantStateMachine()
    assert sm.is_stop_command("Stop.") is True
    assert sm.is_stop_command("cancel") is True
    assert sm.is_stop_command("Research AI trends") is False

    sid = sm.begin_listening()
    assert sid is not None
    snap = sm.cancel_or_stop()
    assert snap.state == AssistantState.IDLE
    # Old session_id can no longer advance state
    assert sm.begin_transcribing(sid) is False
    assert sm.set_processing_command(sid, "late") is False


def test_backend_client_preserves_human_approval_gate_and_handles_offline(monkeypatch) -> None:
    called_paths: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        called_paths.append(request.url.path)
        if request.url.path == "/api/v1/health":
            return httpx.Response(200, json={"status": "ok", "ollama_available": True})
        if request.url.path == "/api/v1/tasks":
            return httpx.Response(
                201,
                json={
                    "id": "task-123",
                    "niche": "AI",
                    "specification": {"niche": "AI", "deliverables": ["research_report", "html_css_design"]},
                },
            )
        if request.url.path == "/api/v1/tasks/task-123/confirm-intent":
            return httpx.Response(200, json={"id": "task-123", "status": "queued"})
        if request.url.path == "/api/v1/tasks/task-123/run-research":
            return httpx.Response(200, json={"task_id": "task-123", "status": "waiting_for_user"})
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        AssistantBackendClient,
        "_client",
        lambda self, timeout=None: httpx.Client(base_url=self.api_base, transport=transport),
    )

    client = AssistantBackendClient()
    assert client.check_health()["ollama_available"] is True
    task = client.create_task("Research AI", input_mode="text")
    confirmed = client.confirm_intent(task)
    res = client.run_research(confirmed["id"])
    assert res["status"] == "waiting_for_user"
    assert "/api/v1/tasks/task-123/approve-content" not in called_paths

    # Offline error handling
    def fail_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    fail_transport = httpx.MockTransport(fail_handler)
    monkeypatch.setattr(
        AssistantBackendClient,
        "_client",
        lambda self, timeout=None: httpx.Client(base_url=self.api_base, transport=fail_transport),
    )
    with pytest.raises(BackendConnectionError):
        client.check_health()


def test_startup_manager_disabled_by_default_and_opt_in(tmp_path: Path) -> None:
    mgr = WindowsStartupManager(project_root=tmp_path, startup_dir=tmp_path / "Startup")
    assert mgr.is_enabled() is False

    created = mgr.enable(start_minimized=True)
    assert created.exists()
    assert mgr.is_enabled() is True
    assert "--minimized" in created.read_text(encoding="utf-8")

    assert mgr.disable() is True
    assert mgr.is_enabled() is False


def test_windows_audio_recorder_wav_capture_and_cleanup(tmp_path: Path) -> None:
    if os.name != "nt" or not WindowsAudioRecorder.has_input_device():
        pytest.skip("No Windows microphone input device available")

    rec = WindowsAudioRecorder(temp_dir=tmp_path)
    rec.start()
    assert rec.is_recording is True
    with pytest.raises(AudioRecorderError):
        rec.start()

    time.sleep(0.35)
    wav_bytes, duration = rec.stop()
    assert rec.is_recording is False
    assert duration >= 0.3
    assert list(tmp_path.glob("*.wav")) == []

    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 16000

    # Cancel cleanup
    rec.start()
    time.sleep(0.15)
    rec.cancel()
    assert rec.is_recording is False
    assert list(tmp_path.glob("*.wav")) == []

    # Cross-thread start() and stop() (simulating separate UI worker threads)
    import threading
    t1 = threading.Thread(target=rec.start)
    t1.start()
    t1.join(timeout=2.0)
    time.sleep(0.25)
    out: dict = {}
    t2 = threading.Thread(target=lambda: out.setdefault("res", rec.stop()))
    t2.start()
    t2.join(timeout=2.0)
    assert "res" in out
    assert len(out["res"][0]) > 44


def test_floating_assistant_window_launches_topmost_and_closes_cleanly() -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        app.root.update_idletasks()
        assert bool(app.root.attributes("-topmost")) is True
        assert app.sm.snapshot.state == AssistantState.IDLE
        app._toggle_expand()
        assert app.sm.snapshot.expanded is True
        app._toggle_minimize()
        assert app._minimized is True
        app._toggle_minimize()
        assert app._minimized is False
    finally:
        app.close()


def test_stop_cancels_active_request_and_timeout_surfaces_error(monkeypatch) -> None:
    client = AssistantBackendClient()

    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out")

    t_transport = httpx.MockTransport(timeout_handler)
    monkeypatch.setattr(
        AssistantBackendClient,
        "_client",
        lambda self, timeout=None: httpx.Client(base_url=self.api_base, transport=t_transport),
    )
    with pytest.raises(BackendConnectionError, match="timed out"):
        client.transcribe_audio(b"RIFF0000", "test.wav")

    # Test cancellation aborts active client cleanly
    def slow_handler(_request: httpx.Request) -> httpx.Response:
        client.cancel_active_request()
        raise httpx.ReadError("client closed")

    s_transport = httpx.MockTransport(slow_handler)
    monkeypatch.setattr(
        AssistantBackendClient,
        "_client",
        lambda self, timeout=None: httpx.Client(base_url=self.api_base, transport=s_transport),
    )
    with pytest.raises(RequestCancelledError):
        client.transcribe_audio(b"RIFF0000", "test.wav")


def test_floating_assistant_error_surfaces_in_ui_queue_without_hanging(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        sid = app.sm.begin_listening()
        assert sid is not None
        monkeypatch.setattr(app.recorder, "stop", lambda: (_ for _ in ()).throw(AudioRecorderError("Simulated mic failure")))
        app._stop_and_transcribe(sid)
        # Wait briefly for worker thread to post UI callback, then drain on main thread
        deadline = time.monotonic() + 2.0
        while app._ui_queue.empty() and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            fn = app._ui_queue.get_nowait()
            fn()
        assert app.sm.snapshot.state == AssistantState.ERROR
        assert "Simulated mic failure" in app.sm.snapshot.error_message
    finally:
        app.close()


def test_review_button_opens_exact_task_url_and_handles_missing_or_browser_error(monkeypatch) -> None:
    opened_urls: list[str] = []
    monkeypatch.setattr("desktop.floating_assistant.webbrowser.open_new_tab", lambda url: opened_urls.append(url) or True)

    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        # Missing task ID -> error, no browser opened
        app._open_content_review()
        assert opened_urls == []
        assert app.sm.snapshot.state == AssistantState.ERROR

        # Active task -> opens exact /content-studio?taskId=... in new tab
        app.sm.sync_from_backend_task(
            {"id": "task-999", "title": "AI", "status": "waiting_for_user", "current_stage": "content_approval"}
        )
        app._open_content_review()
        assert opened_urls == ["http://127.0.0.1:3000/content-studio?taskId=task-999"]
        assert app.sm.snapshot.status_label == "Opening Dashboard"

        # Browser launch failure -> error state
        monkeypatch.setattr("desktop.floating_assistant.webbrowser.open_new_tab", lambda _url: False)
        app._open_content_review()
        assert app.sm.snapshot.state == AssistantState.ERROR
        assert "Could not open browser tab" in app.sm.snapshot.error_message
    finally:
        app.close()


def test_text_workflow_without_mic_and_research_failure_reporting(monkeypatch) -> None:
    monkeypatch.setattr(WindowsAudioRecorder, "has_input_device", staticmethod(lambda: False))
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        # Submit text without mic
        created_task = {
            "id": "task-txt-1",
            "title": "AI Agents",
            "niche": "AI",
            "region": "India",
            "status": "waiting_for_user",
            "current_stage": "intent_confirmation",
            "specification": {"niche": "AI", "deliverables": ["research_report", "html_css_design"]},
        }
        monkeypatch.setattr(app.client, "create_task", lambda text, input_mode="text": created_task)
        app.text_entry.insert("1.0", "Research AI agents in India")
        app._submit_text_command()

        deadline = time.monotonic() + 2.0
        while app.sm.snapshot.state == AssistantState.PROCESSING and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()
        assert app.sm.snapshot.state == AssistantState.AWAITING_CONFIRMATION

        # Simulate A04 failure after A03 collected sources -> must report Failed, never "Research & content generated!"
        monkeypatch.setattr(app.client, "confirm_intent", lambda t: {**t, "status": "queued", "intent_confirmed": True})
        monkeypatch.setattr(
            app.client,
            "run_research",
            lambda _id: {"status": "failed", "stage": "content_generation", "errors": ["Ollama timeout"]},
        )
        monkeypatch.setattr(
            app.client,
            "get_task",
            lambda _id: {
                "id": "task-txt-1",
                "title": "AI Agents",
                "status": "failed",
                "current_stage": "content_generation",
                "error_summary": "Ollama timeout",
            },
        )
        monkeypatch.setattr(app.client, "get_task_events", lambda _id: [{"event_type": "content.failed"}])

        app._confirm_and_run()
        deadline = time.monotonic() + 2.0
        while app.sm.snapshot.state == AssistantState.WORKING and time.monotonic() < deadline:
            time.sleep(0.02)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()

        assert app.sm.snapshot.state == AssistantState.ERROR
        assert app.sm.snapshot.status_label == "Failed"
        assert "content_generation" in app.sm.snapshot.bubble_text
        assert "Research & content ready" not in app.sm.snapshot.bubble_text
    finally:
        app.close()


def test_task_context_restores_latest_recoverable_task_and_maps_stages() -> None:
    sm = AssistantStateMachine()
    tasks = [
        {"id": "done-1", "status": "completed", "current_stage": "final_output"},
        {"id": "active-2", "title": "Agents", "status": "waiting_for_user", "current_stage": "content_approval"},
    ]
    chosen = sm.select_recoverable_task(tasks)
    assert chosen is not None and chosen["id"] == "active-2"

    snap = sm.sync_from_backend_task(chosen, [])
    assert snap.status_label == "Awaiting Content Approval"

    assert sm.sync_from_backend_task({"id": "x", "status": "running", "current_stage": "research"}).status_label == "Researching"
    assert sm.sync_from_backend_task({"id": "x", "status": "running", "current_stage": "content_generation"}).status_label == "Generating Content"
    assert sm.sync_from_backend_task({"id": "x", "status": "running", "current_stage": "final_output"}).status_label == "Exporting"
    assert sm.sync_from_backend_task({"id": "x", "status": "completed", "current_stage": "final_output"}).status_label == "Completed"
