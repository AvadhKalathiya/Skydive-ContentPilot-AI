import asyncio
import importlib.util
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings
from app.core.startup import run_preflight_checks
from desktop.agent.model_provider import OllamaModelProvider
from desktop.audio_recorder import WindowsAudioRecorder


def _desktop_v2_checks() -> dict:
    av_version = None
    av_ok = False
    if importlib.util.find_spec("av") is not None:
        import av

        av_version = av.__version__
        try:
            av_ok = 11 <= int(av_version.split(".")[0]) < 19
        except Exception:
            av_ok = False

    mem = OllamaModelProvider().check_memory_preflight(concurrent_whisper=True)
    return {
        "tkinter_available": importlib.util.find_spec("tkinter") is not None,
        "uiautomation_available": importlib.util.find_spec("uiautomation") is not None,
        "pyav_version": av_version,
        "pyav_compatible": av_ok,
        "windows_mic_detected": WindowsAudioRecorder.has_input_device(),
        "memory_preflight": mem.model_dump(),
    }


async def main() -> int:
    settings = get_settings()
    report = await run_preflight_checks(settings)
    report["desktop_v2"] = _desktop_v2_checks()
    print(json.dumps(report, indent=2))
    if not report["checks"]["workspace"]["ok"] or not report["checks"]["sqlite"]["ok"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
