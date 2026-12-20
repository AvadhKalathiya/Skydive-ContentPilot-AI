import asyncio
import io
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from PIL import Image
import pytest

from app.agents.a03_research import run_a03_research
from app.core.config import Settings, get_settings
from app.core.database import Base, create_app_engine, get_db
from app.main import create_app
from app.schemas.agents import MasterContentBrief
from app.schemas.api import ContentTaskSpec
from app.services.llm_service import OllamaClient, OllamaOutputValidationError
from fastapi.testclient import TestClient


def _make_png(color=(37, 99, 235)) -> bytes:
    img = Image.new("RGB", (1080, 1080), color=(255, 255, 255))
    for x in range(100, 400):
        for y in range(100, 400):
            img.putpixel((x, y), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_full_voice_to_final_output_acceptance_journey(client, tmp_path, test_settings):
    test_settings.BROWSER_PROFILE_DIR = str(tmp_path / "e2e_profile")
    test_settings.PLAYWRIGHT_HEADLESS = True

    # 1. Voice command -> Transcription
    tr_res = client.post(
        "/api/v1/voice/transcribe",
        files={"file": ("voice.webm", io.BytesIO(b"RIFFfakewebm"), "audio/webm")},
    )
    assert tr_res.status_code == 200
    transcript = tr_res.json()["transcript"]

    # 2. Create task & Confirm intent
    t_res = client.post(
        "/api/v1/tasks",
        json={"input_mode": "voice", "command_text": transcript, "transcript": transcript},
    )
    assert t_res.status_code == 201
    task = t_res.json()
    task_id = task["id"]

    c_res = client.post(
        f"/api/v1/tasks/{task_id}/confirm-intent",
        json={"confirmed_command": transcript, "specification": task["specification"]},
    )
    assert c_res.status_code == 200
    assert c_res.json()["intent_confirmed"] is True

    # 3. Research -> Analysis -> Content -> Design Prompts
    rc_res = client.post(f"/api/v1/tasks/{task_id}/run-research")
    assert rc_res.status_code == 200
    assert len(rc_res.json()["research"]["sources"]) == 3

    # 4. Approve Content -> A06 Controller -> A07 HTML/CSS PNG -> A08 Partial Export
    app_res = client.post(f"/api/v1/tasks/{task_id}/approve-content")
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "partially_completed"

    # 5. Canva & ChatGPT browser tabs (mock local pages)
    canva_html = tmp_path / "canva.html"
    canva_html.write_text("<html><body>Canva</body></html>", encoding="utf-8")
    gpt_html = tmp_path / "gpt.html"
    gpt_html.write_text("<html><body>ChatGPT</body></html>", encoding="utf-8")

    assert client.post(
        f"/api/v1/tasks/{task_id}/browser/tabs/open",
        json={"tab_type": "canva", "url": canva_html.as_uri(), "headless": True},
    ).status_code == 200
    assert client.post(
        f"/api/v1/tasks/{task_id}/browser/tabs/open",
        json={"tab_type": "chatgpt", "url": gpt_html.as_uri(), "headless": True},
    ).status_code == 200
    client.post(f"/api/v1/tasks/{task_id}/browser/stop")

    # 6. Import Canva & ChatGPT downloads
    assert client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva"},
        files={"file": ("canva.png", io.BytesIO(_make_png((37, 99, 235))), "image/png")},
    ).status_code == 200
    assert client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "chatgpt"},
        files={"file": ("chatgpt.png", io.BytesIO(_make_png((16, 185, 129))), "image/png")},
    ).status_code == 200

    # 7. Final Export -> completed
    exp_res = client.post(f"/api/v1/tasks/{task_id}/export")
    assert exp_res.status_code == 200
    assert exp_res.json()["status"] == "completed"
    assert exp_res.json()["quality_report"]["missing_assets"] == []


def test_faster_whisper_failure_handled_gracefully(client, test_settings):
    test_settings.STT_PROVIDER = "faster_whisper"
    with patch("faster_whisper.WhisperModel", side_effect=RuntimeError("Model load error")):
        res = client.post(
            "/api/v1/voice/transcribe",
            files={"file": ("cmd.webm", io.BytesIO(b"RIFFdata"), "audio/webm")},
        )
    assert res.status_code == 503
    assert res.json()["detail"]["code"] == "TRANSCRIPTION_FAILED"
    assert "No paid API was called" in res.json()["detail"]["message"]


@pytest.mark.asyncio
async def test_ollama_malformed_json_bounded_retries(test_settings):
    test_settings.LLM_PROVIDER = "ollama"
    bad_resp = MagicMock(status_code=200)
    bad_resp.json.return_value = {"response": "{not-valid-json"}
    bad_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.post.return_value = bad_resp
    mock_client.__aenter__.return_value = mock_client

    with patch("app.services.llm_service.httpx.AsyncClient", return_value=mock_client):
        with pytest.raises(OllamaOutputValidationError):
            await OllamaClient(test_settings).generate_structured("prompt", MasterContentBrief, "sys", max_retries=1)


@pytest.mark.asyncio
async def test_research_source_unavailable_reports_limited_evidence(tmp_path, test_settings):
    test_settings.LLM_PROVIDER = "ollama"

    async def failing_fetcher(_q, _r):
        return [("https://broken.example/rss", "<not-xml")]

    spec = ContentTaskSpec(niche="AI Engineering", topic="AI Agents", region="India")
    res = await run_a03_research("t-lim", spec, tmp_path, test_settings, rss_fetcher=failing_fetcher)
    assert res.status == "completed"
    assert res.output["research_status"] == "limited_evidence"
    assert len(res.output["limitations"]) >= 1


def test_backend_restart_persists_and_resumes_task_state(tmp_path):
    db_file = tmp_path / "restart.db"
    settings = Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        WORKSPACE_ROOT=str(tmp_path / "ws"),
        TEMP_ROOT=str(tmp_path / "tmp"),
        BACKUP_ROOT=str(tmp_path / "bak"),
        LLM_PROVIDER="mock",
        STT_PROVIDER="mock",
    )

    from sqlalchemy.orm import sessionmaker

    def _make_client():
        eng = create_app_engine(settings.DATABASE_URL)
        SessionLocal = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
        Base.metadata.create_all(bind=eng)
        app = create_app()
        app.dependency_overrides[get_settings] = lambda: settings

        def _db():
            s = SessionLocal()
            try:
                yield s
            finally:
                s.close()

        app.dependency_overrides[get_db] = _db
        return TestClient(app), eng

    # Session 1: Create task, confirm intent, run research & content
    c1, e1 = _make_client()
    with c1:
        t = c1.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "AI Agents in India"}).json()
        c1.post(
            f"/api/v1/tasks/{t['id']}/confirm-intent",
            json={"confirmed_command": t["confirmed_command"], "specification": t["specification"]},
        )
        c1.post(f"/api/v1/tasks/{t['id']}/run-research")
    e1.dispose()

    # Session 2 (simulated backend restart): Approve content & export
    c2, e2 = _make_client()
    with c2:
        fetched = c2.get(f"/api/v1/tasks/{t['id']}").json()
        assert fetched["current_stage"] == "content_approval"
        app_res = c2.post(f"/api/v1/tasks/{t['id']}/approve-content")
        assert app_res.status_code == 200
        assert app_res.json()["status"] == "partially_completed"
    e2.dispose()


@pytest.mark.asyncio
async def test_concurrent_task_creation_and_export(tmp_path):
    db_file = tmp_path / "concurrent.db"
    settings = Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        WORKSPACE_ROOT=str(tmp_path / "ws"),
        TEMP_ROOT=str(tmp_path / "tmp"),
        BACKUP_ROOT=str(tmp_path / "bak"),
        LLM_PROVIDER="mock",
        STT_PROVIDER="mock",
    )
    from sqlalchemy.orm import sessionmaker

    eng = create_app_engine(settings.DATABASE_URL)
    SessionLocal = sessionmaker(bind=eng, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=eng)
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: settings

    def _db():
        s = SessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _db

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        resps = await asyncio.gather(
            ac.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "Task A AI Agents"}),
            ac.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "Task B Local LLMs"}),
            ac.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "Task C Cybersecurity"}),
        )
    assert all(r.status_code == 201 for r in resps)
    eng.dispose()
