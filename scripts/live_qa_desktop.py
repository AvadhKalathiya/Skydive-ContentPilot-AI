"""Opt-in live Windows QA script for Skydive Autonomous Desktop Agent V2 (does not modify user data)."""

import io
import json
import os
from pathlib import Path
import sys
import time
import wave

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(BACKEND_DIR))

from desktop.agent.model_provider import OllamaModelProvider
from desktop.agent.screen_observation import ScreenObservationDeniedError, ScreenObservationService
from desktop.assistant_client import AssistantBackendClient, BackendConnectionError
from desktop.audio_recorder import WindowsAudioRecorder


def main() -> int:
    results: dict[str, dict] = {}

    # 1. Host RAM & Model Preflight
    provider = OllamaModelProvider()
    mem = provider.check_memory_preflight(concurrent_whisper=True)
    results["memory_preflight"] = {"status": "PASSED" if mem.ok else "FAILED", "details": mem.model_dump()}

    # 2. Live Ollama qwen2.5:1.5b availability
    avail = provider.check_model_available(require_vision=False)
    results["ollama_model"] = {
        "status": "PASSED" if avail.available else "BLOCKED",
        "details": avail.model_dump(),
    }

    # 3. Live Windows Microphone & faster-whisper transcription
    if os.name == "nt" and WindowsAudioRecorder.has_input_device():
        try:
            rec = WindowsAudioRecorder()
            rec.start()
            time.sleep(1.0)
            wav_bytes, dur = rec.stop()
            with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
                wav_ok = wf.getnchannels() == 1 and wf.getframerate() == 16000
            from app.core.config import get_settings
            from app.services.transcription_service import TranscriptionService

            s = get_settings()
            s.STT_PROVIDER = "faster_whisper"
            t0 = time.perf_counter()
            tr = TranscriptionService(s).transcribe_bytes("live_qa.wav", "audio/wav", wav_bytes)
            elapsed = round(time.perf_counter() - t0, 2)
            results["mic_and_faster_whisper"] = {
                "status": "PASSED" if wav_ok else "FAILED",
                "elapsed_sec": elapsed,
                "stt_status": tr.status,
                "duration_sec": round(dur, 2),
            }
        except Exception as exc:
            results["mic_and_faster_whisper"] = {"status": "FAILED", "error": str(exc)}
    else:
        results["mic_and_faster_whisper"] = {"status": "BLOCKED", "reason": "No Windows mic detected"}

    # 4. Screen Observation Authorization & Revocation
    obs_svc = ScreenObservationService(enabled=False, max_depth=2, max_elements=15)
    try:
        try:
            obs_svc.observe()
            results["screen_observation"] = {"status": "FAILED", "reason": "Allowed observation when disabled"}
        except ScreenObservationDeniedError:
            obs_svc.authorize()
            obs = obs_svc.observe(include_screenshot=False)
            obs_svc.revoke()
            results["screen_observation"] = {
                "status": "PASSED" if obs.authorized and not obs_svc.is_enabled else "FAILED",
                "window": obs.window.title,
                "elements_count": len(obs.elements),
                "timed_out": obs.timed_out,
            }
    except Exception as exc:
        results["screen_observation"] = {"status": "FAILED", "error": str(exc)}

    # 5. Live Backend Health (read-only)
    try:
        health = AssistantBackendClient().check_health()
        results["backend_health"] = {"status": "PASSED", "details": health}
    except BackendConnectionError as exc:
        results["backend_health"] = {"status": "BLOCKED", "reason": str(exc)}

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
