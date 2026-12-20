import io
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch
from PIL import Image
import pytest

from app.services.comfyui_service import ComfyUIService


def test_creative_status_and_comfyui_unavailable_error(client):
    res = client.get("/api/v1/creative/status")
    assert res.status_code == 200
    body = res.json()
    assert body["html_css_renderer"]["available"] is True
    assert body["comfyui"]["enabled"] is False
    assert body["paid_image_apis_enabled"] is False

    # Create a task and verify ComfyUI returns 503 with clear message (no fake image)
    t_res = client.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "AI Agents in India"})
    task_id = t_res.json()["id"]

    gen_res = client.post(
        f"/api/v1/tasks/{task_id}/comfyui/generate",
        json={"prompt": "Minimalist AI network graphic", "width": 1080, "height": 1080},
    )
    assert gen_res.status_code == 503
    assert gen_res.json()["detail"]["code"] == "COMFYUI_UNAVAILABLE"


@pytest.mark.asyncio
async def test_comfyui_service_when_available_mocked(tmp_path, test_settings):
    test_settings.ENABLE_COMFYUI = True
    out_file = tmp_path / "comfy.png"

    buf = io.BytesIO()
    Image.new("RGB", (512, 512), color=(37, 99, 235)).save(buf, format="PNG")
    png_bytes = buf.getvalue()

    post_resp = MagicMock(status_code=200)
    post_resp.json.return_value = {"prompt_id": "p-123"}
    post_resp.raise_for_status = MagicMock()

    hist_resp = MagicMock(status_code=200)
    hist_resp.json.return_value = {
        "p-123": {"outputs": {"9": {"images": [{"filename": "out.png", "subfolder": "", "type": "output"}]}}}
    }

    view_resp = MagicMock(status_code=200, content=png_bytes)
    view_resp.raise_for_status = MagicMock()

    mock_client = AsyncMock()
    mock_client.post.return_value = post_resp
    mock_client.get.side_effect = [hist_resp, view_resp]
    mock_client.__aenter__.return_value = mock_client

    with patch("app.services.comfyui_service.httpx.AsyncClient", return_value=mock_client):
        result = await ComfyUIService(test_settings).generate_image("AI graphic", 512, 512, out_file)

    assert out_file.exists()
    assert result["width"] == 512
    assert result["height"] == 512


def test_html_css_render_variants_and_asset_import_validation(client, test_settings):
    t_res = client.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "Local LLMs in India"})
    task = t_res.json()
    task_id = task["id"]

    # Render 1200x1200 JPEG using stat_highlight template
    r_res = client.post(
        f"/api/v1/tasks/{task_id}/html-design/render",
        json={
            "template_id": "stat_highlight",
            "width": 1200,
            "height": 1200,
            "output_format": "jpeg",
            "title": "Local LLMs on CPU",
            "subtitle": "Zero mandatory paid APIs",
            "supporting_text": "Deterministic HTML/CSS + Playwright rendering.",
            "call_to_action": "Skydive ContentPilot AI",
        },
    )
    assert r_res.status_code == 200
    r_body = r_res.json()
    assert r_body["render"]["width"] == 1200
    assert r_body["render"]["height"] == 1200
    assert r_body["render"]["format"] == "JPEG"
    assert len(r_body["render"]["sha256"]) == 64

    # Verify preview thumbnail exists
    task_dir = Path(test_settings.WORKSPACE_ROOT) / f"projects/project_{task['project_id']}/tasks/task_{task_id}"
    assert (task_dir / r_body["render"]["preview_path"]).exists()

    # Import valid Canva PNG (non-uniform image)
    img = Image.new("RGB", (1080, 1080), color=(255, 255, 255))
    for x in range(100, 400):
        for y in range(100, 400):
            img.putpixel((x, y), (37, 99, 235))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    valid_png = buf.getvalue()

    imp_res = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva"},
        files={"file": ("my_canva_export.png", io.BytesIO(valid_png), "image/png")},
    )
    assert imp_res.status_code == 200
    imp_body = imp_res.json()
    assert imp_body["validation_status"] == "valid"
    assert imp_body["width"] == 1080
    assert imp_body["duplicate_detected"] is False

    # Re-importing same bytes detects duplicate SHA-256
    dup_res = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "chatgpt"},
        files={"file": ("dup.png", io.BytesIO(valid_png), "image/png")},
    )
    assert dup_res.status_code == 200
    assert dup_res.json()["duplicate_detected"] is True

    # Corrupted image rejected cleanly
    bad_res = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva"},
        files={"file": ("broken.png", io.BytesIO(b"not-a-real-png"), "image/png")},
    )
    assert bad_res.status_code == 400
    assert bad_res.json()["detail"]["code"] == "ASSET_VALIDATION_FAILED"

    # Design workflows reflect completed states
    wf_res = client.get(f"/api/v1/tasks/{task_id}/design-workflows")
    assert wf_res.status_code == 200
    statuses = {w["workflow_type"]: w["status"] for w in wf_res.json()}
    assert statuses["html_css"] == "completed"
    assert statuses["canva"] == "completed"
    assert statuses["chatgpt"] == "completed"
