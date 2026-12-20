import importlib.util
import sqlite3
from pathlib import Path
import httpx

from app.core.config import Settings
from app.core.paths import find_cached_chromium


async def run_preflight_checks(settings: Settings) -> dict:
    """Inspect local directories, SQLite, faster-whisper, Playwright, Ollama, and ComfyUI."""
    checks: dict[str, dict] = {}

    # 1. Workspace & Data directories
    try:
        settings.workspace_root_path.mkdir(parents=True, exist_ok=True)
        settings.temp_root_path.mkdir(parents=True, exist_ok=True)
        checks["workspace"] = {"ok": True, "path": str(settings.workspace_root_path)}
    except Exception as exc:
        checks["workspace"] = {"ok": False, "error": str(exc)}

    # 2. SQLite database connectivity
    db_path = settings.DATABASE_URL.replace("sqlite:///", "", 1)
    try:
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(db_path) as conn:
            conn.execute("SELECT 1")
        checks["sqlite"] = {"ok": True, "database": db_path}
    except Exception as exc:
        checks["sqlite"] = {"ok": False, "error": str(exc)}

    # 3. faster-whisper availability
    fw_installed = importlib.util.find_spec("faster_whisper") is not None
    checks["faster_whisper"] = {
        "ok": fw_installed or settings.STT_PROVIDER == "mock",
        "installed": fw_installed,
        "provider": settings.STT_PROVIDER,
        "guidance": "Run 'pip install faster-whisper' in backend/.venv" if not fw_installed else "Ready",
    }

    # 4. Playwright & Chromium availability
    pw_installed = importlib.util.find_spec("playwright") is not None
    chromium_found = find_cached_chromium() is not None
    checks["playwright"] = {
        "ok": pw_installed,
        "installed": pw_installed,
        "cached_chromium": chromium_found,
        "guidance": "Run 'playwright install chromium' if no Chromium binary is found." if not chromium_found else "Ready",
    }

    # 5. Ollama service & configured model
    ollama_ok = False
    models: list[str] = []
    ollama_msg = "Not checked"
    if settings.LLM_PROVIDER == "mock":
        ollama_ok = True
        ollama_msg = "Mock LLM provider active"
    else:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags")
                if resp.status_code == 200:
                    models = [m.get("name", "") for m in resp.json().get("models", [])]
                    ollama_ok = True
                    has_model = any(settings.OLLAMA_MODEL in m for m in models)
                    ollama_msg = (
                        f"Online with model '{settings.OLLAMA_MODEL}'"
                        if has_model
                        else f"Online, but '{settings.OLLAMA_MODEL}' not pulled. Run: ollama pull {settings.OLLAMA_MODEL}"
                    )
                else:
                    ollama_msg = f"Unexpected status {resp.status_code}"
        except Exception:
            ollama_msg = (
                f"Ollama not running at {settings.OLLAMA_BASE_URL}. Start it with 'ollama serve'. "
                "No paid API fallback will be used."
            )
    checks["ollama"] = {
        "ok": ollama_ok,
        "model": settings.OLLAMA_MODEL,
        "installed_models": models,
        "message": ollama_msg,
    }

    # 6. Optional ComfyUI
    checks["comfyui"] = {
        "enabled": settings.ENABLE_COMFYUI,
        "ok": True,
        "message": "Optional and disabled by default (HTML/CSS + Playwright active)."
        if not settings.ENABLE_COMFYUI
        else f"Enabled at {settings.COMFYUI_BASE_URL}",
    }

    # 7. Zero-cost policy check
    paid_enabled = any(
        [
            settings.ENABLE_CLOUD_LLM,
            settings.ENABLE_PAID_SEARCH_API,
            settings.ENABLE_PAID_IMAGE_API,
            settings.ENABLE_CLOUD_STORAGE,
        ]
    )
    checks["zero_cost_policy"] = {"ok": not paid_enabled, "paid_apis_enabled": paid_enabled}

    return {
        "status": "ready" if checks["workspace"]["ok"] and checks["sqlite"]["ok"] else "degraded",
        "checks": checks,
    }
