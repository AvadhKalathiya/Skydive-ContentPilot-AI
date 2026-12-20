"""Automated reliability, thread-safety, resource, and log-redaction tests for Phase H."""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import time

from desktop.agent.model_provider import OllamaModelProvider
from desktop.assistant_client import BackendConnectionError
from desktop.floating_assistant import FloatingVoiceAssistant
from desktop.logging_config import SensitiveDataFilter, configure_desktop_logging, redact_sensitive_text


def test_clean_shutdown_no_background_root_after_calls(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    # Trigger poll ticks, then close immediately; background threads must not crash on root.after
    app._schedule_task_poll()
    app._schedule_health_poll()
    app.close()
    time.sleep(0.15)
    assert app._closing is True


def test_terminal_task_stops_polling_and_prevents_overlap(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        calls = {"n": 0}

        def fake_get_task(_tid):
            calls["n"] += 1
            return {"id": "t-done", "title": "Done", "status": "completed", "current_stage": "final_output"}

        monkeypatch.setattr(app.client, "get_task", fake_get_task)
        app.sm.sync_from_backend_task(
            {"id": "t-done", "title": "Done", "status": "completed", "current_stage": "final_output"}
        )
        app._schedule_task_poll()
        time.sleep(0.05)
        assert calls["n"] == 0  # Terminal state must not poll

        # Non-terminal with _poll_in_flight set must not spawn overlapping poll
        app.sm.sync_from_backend_task(
            {"id": "t-run", "title": "Run", "status": "running", "current_stage": "research"}
        )
        app._poll_in_flight.set()
        app._schedule_task_poll()
        time.sleep(0.05)
        assert calls["n"] == 0
        app._poll_in_flight.clear()
    finally:
        app.close()


def test_backend_disconnect_and_reconnect_health_recovery(monkeypatch) -> None:
    app = FloatingVoiceAssistant(start_minimized=False)
    try:
        state = {"online": False}

        def fake_health():
            if not state["online"]:
                raise BackendConnectionError("Offline")
            return {"status": "ok", "ollama_available": True}

        monkeypatch.setattr(app.client, "check_health", fake_health)

        app._health_in_flight.clear()
        app._schedule_health_poll()
        time.sleep(0.08)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()
        assert app.sm.snapshot.backend_online is False

        state["online"] = True
        app._health_in_flight.clear()
        app._schedule_health_poll()
        time.sleep(0.08)
        while not app._ui_queue.empty():
            app._ui_queue.get_nowait()()
        assert app.sm.snapshot.backend_online is True
        assert app.sm.snapshot.ollama_available is True
    finally:
        app.close()


def test_concurrent_whisper_ram_preflight_fails_gracefully(monkeypatch) -> None:
    monkeypatch.setattr("desktop.agent.model_provider.get_system_memory_mb", lambda: (16000.0, 1300.0, 91))
    provider = OllamaModelProvider()
    res = provider.check_memory_preflight(min_available_mb=1024.0, concurrent_whisper=True)
    assert res.ok is False
    assert "concurrent Whisper" in res.reason


def test_logging_redacts_secrets_and_configures_1mb_rotation(tmp_path: Path) -> None:
    sample = "Login failed password=MySecret99 otp=123456 pin=4321 cvv=987 token=tok_abc Bearer xyz.123"
    cleaned = redact_sensitive_text(sample)
    assert "MySecret99" not in cleaned
    assert "123456" not in cleaned
    assert "4321" not in cleaned
    assert "987" not in cleaned
    assert "tok_abc" not in cleaned
    assert "xyz.123" not in cleaned

    logger = configure_desktop_logging(log_dir=tmp_path)
    rotating = [h for h in logger.handlers if isinstance(h, RotatingFileHandler)]
    assert len(rotating) >= 1
    assert rotating[-1].maxBytes == 1_048_576
    assert rotating[-1].backupCount == 3
    assert any(isinstance(f, SensitiveDataFilter) for f in rotating[-1].filters)
