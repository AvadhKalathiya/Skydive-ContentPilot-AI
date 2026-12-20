from pathlib import Path
import io
from PIL import Image
import pytest

from app.browser.browser_manager import BrowserManager, BrowserNavigationError


@pytest.mark.asyncio
async def test_browser_manager_isolation_dedup_close_and_recovery(tmp_path, test_settings):
    profile_dir = tmp_path / "isolated_profile"
    test_settings.BROWSER_PROFILE_DIR = str(profile_dir)
    test_settings.PLAYWRIGHT_HEADLESS = True

    canva_page = tmp_path / "canva_mock.html"
    canva_page.write_text("<html><body><h1>Canva Mock</h1></body></html>", encoding="utf-8")
    gpt_page = tmp_path / "chatgpt_mock.html"
    gpt_page.write_text("<html><body><h1>ChatGPT Mock</h1></body></html>", encoding="utf-8")

    bm = BrowserManager(test_settings)
    try:
        # Disallowed external host blocked
        with pytest.raises(BrowserNavigationError):
            await bm.open_tab("task-1", "canva", "https://untrusted.example.org")

        # Open Canva tab -> waiting_for_user (never completed)
        tab1 = await bm.open_tab("task-1", "canva", canva_page.as_uri(), headless=True)
        assert tab1.status == "waiting_for_user"
        assert profile_dir.exists()

        # Duplicate tab prevention returns same tab_id
        tab1_retry = await bm.open_tab("task-1", "canva", canva_page.as_uri(), headless=True)
        assert tab1_retry.tab_id == tab1.tab_id

        # Open ChatGPT in second tab
        tab2 = await bm.open_tab("task-1", "chatgpt", gpt_page.as_uri(), headless=True)
        assert tab2.status == "waiting_for_user"
        assert len(bm.get_tabs("task-1")) == 2

        # Close tab1 and verify status becomes closed
        await bm._pages[("task-1", "canva")].close()
        assert tab1.status == "closed"

        # Re-open recovers with a new tab
        tab1_reopened = await bm.open_tab("task-1", "canva", canva_page.as_uri(), headless=True)
        assert tab1_reopened.tab_id != tab1.tab_id
        assert tab1_reopened.status == "waiting_for_user"

        # Stop session and verify recovery on next open
        await bm.stop_session()
        assert not bm.is_running
        tab_after_restart = await bm.open_tab("task-1", "canva", canva_page.as_uri(), headless=True)
        assert bm.is_running
        assert tab_after_restart.status == "waiting_for_user"
    finally:
        await bm.stop_session()


def test_browser_tab_open_never_marks_design_complete_until_import(client, tmp_path, test_settings):
    test_settings.BROWSER_PROFILE_DIR = str(tmp_path / "api_profile")
    test_settings.PLAYWRIGHT_HEADLESS = True

    t_res = client.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "AI Agents in India"})
    task_id = t_res.json()["id"]

    canva_mock = tmp_path / "canva.html"
    canva_mock.write_text("<html><body>Canva</body></html>", encoding="utf-8")

    # Open Canva tab via API
    open_res = client.post(
        f"/api/v1/tasks/{task_id}/browser/tabs/open",
        json={"tab_type": "canva", "url": canva_mock.as_uri(), "headless": True},
    )
    assert open_res.status_code == 200
    assert open_res.json()["workflow_status"] == "waiting_for_user"

    # Workflow must be waiting_for_user, NOT completed
    wf_res = client.get(f"/api/v1/tasks/{task_id}/design-workflows")
    canva_wf = [w for w in wf_res.json() if w["workflow_type"] == "canva"][0]
    assert canva_wf["status"] == "waiting_for_user"

    # Stop browser session cleanly
    stop_res = client.post(f"/api/v1/tasks/{task_id}/browser/stop")
    assert stop_res.status_code == 200

    # Now import downloaded Canva PNG -> workflow becomes completed
    img = Image.new("RGB", (1080, 1080), color=(255, 255, 255))
    for x in range(100, 300):
        for y in range(100, 300):
            img.putpixel((x, y), (37, 99, 235))
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    imp_res = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva"},
        files={"file": ("canva_export.png", io.BytesIO(buf.getvalue()), "image/png")},
    )
    assert imp_res.status_code == 200

    wf_res2 = client.get(f"/api/v1/tasks/{task_id}/design-workflows")
    canva_wf2 = [w for w in wf_res2.json() if w["workflow_type"] == "canva"][0]
    assert canva_wf2["status"] == "completed"
