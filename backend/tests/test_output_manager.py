import io
from pathlib import Path
from PIL import Image


def _make_png(color=(37, 99, 235)) -> bytes:
    img = Image.new("RGB", (1080, 1080), color=(255, 255, 255))
    for x in range(120, 420):
        for y in range(120, 420):
            img.putpixel((x, y), color)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_output_manager_folders_partial_export_overwrite_protection_and_complete_export(client, test_settings):
    # 1. Create task, confirm intent, run research + content + approve
    t_res = client.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "AI Agents in India"})
    task = t_res.json()
    task_id = task["id"]

    client.post(
        f"/api/v1/tasks/{task_id}/confirm-intent",
        json={"confirmed_command": task["confirmed_command"], "specification": task["specification"]},
    )
    client.post(f"/api/v1/tasks/{task_id}/run-research")
    app_res = client.post(f"/api/v1/tasks/{task_id}/approve-content")
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "partially_completed"

    task_dir = Path(test_settings.WORKSPACE_ROOT) / f"projects/project_{task['project_id']}/tasks/task_{task_id}"
    for folder in ("00_Input", "01_Research", "02_Content", "03_Designs", "04_Final_Report"):
        assert (task_dir / folder).is_dir()
    assert (task_dir / "04_Final_Report" / "export_manifest.json").exists()

    # 2. Import Canva PNG -> subsequent upload without confirm_overwrite returns 409
    png1 = _make_png((37, 99, 235))
    imp1 = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva"},
        files={"file": ("canva_v1.png", io.BytesIO(png1), "image/png")},
    )
    assert imp1.status_code == 200

    png2 = _make_png((22, 163, 74))
    imp_no_confirm = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva"},
        files={"file": ("canva_v2.png", io.BytesIO(png2), "image/png")},
    )
    assert imp_no_confirm.status_code == 409
    assert imp_no_confirm.json()["detail"]["code"] == "ASSET_EXISTS_CONFIRM_REQUIRED"

    # With confirm_overwrite=true, previous file is archived safely
    imp_confirm = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva", "confirm_overwrite": "true"},
        files={"file": ("canva_v2.png", io.BytesIO(png2), "image/png")},
    )
    assert imp_confirm.status_code == 200
    archive_files = list((task_dir / "03_Designs" / "01_Canva" / "archive").glob("*.png"))
    assert len(archive_files) == 1

    # 3. Import ChatGPT PNG and run final export -> status becomes completed
    imp_gpt = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "chatgpt"},
        files={"file": ("gpt.png", io.BytesIO(_make_png((23, 32, 51))), "image/png")},
    )
    assert imp_gpt.status_code == 200

    exp_res = client.post(f"/api/v1/tasks/{task_id}/export")
    assert exp_res.status_code == 200
    assert exp_res.json()["status"] == "completed"
    assert exp_res.json()["quality_report"]["missing_assets"] == []

    # 4. Retry export is idempotent and preserves all files
    exp_retry = client.post(f"/api/v1/tasks/{task_id}/export")
    assert exp_retry.status_code == 200
    assert exp_retry.json()["status"] == "completed"

    # 5. Quality report & files endpoints return verified metadata
    qr_res = client.get(f"/api/v1/tasks/{task_id}/quality-report")
    assert qr_res.status_code == 200
    assert qr_res.json()["overall_status"] == "completed"

    files_res = client.get(f"/api/v1/tasks/{task_id}/files")
    assert files_res.status_code == 200
    rel_paths = {f["relative_path"] for f in files_res.json()}
    assert "00_Input/confirmed_command.txt" in rel_paths
    assert "01_Research/sources.json" in rel_paths
    assert "02_Content/master_content.md" in rel_paths
    assert "03_Designs/03_HTML_CSS/html_css_design.png" in rel_paths
    assert "04_Final_Report/export_manifest.json" in rel_paths
