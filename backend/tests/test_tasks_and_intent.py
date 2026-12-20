import pytest
from app.core.paths import WorkspaceManager


def test_health_zero_cost_defaults(client):
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["database"] == "ok"
    assert body["paid_apis_enabled"] is False


def test_project_and_task_lifecycle_and_intent_confirmation(client):
    # Create project
    proj_res = client.post(
        "/api/v1/projects",
        json={"name": "AI Content Sprint", "default_niche": "AI Engineering"},
    )
    assert proj_res.status_code == 201
    project = proj_res.json()

    # Create task with explicit topic
    task_res = client.post(
        f"/api/v1/projects/{project['id']}/tasks",
        json={
            "input_mode": "text",
            "command_text": "Use the topic I provide: Local LLMs. Create content for LinkedIn and Instagram in India.",
        },
    )
    assert task_res.status_code == 201
    task = task_res.json()
    assert task["status"] == "waiting_for_user"
    assert task["current_stage"] == "intent_confirmation"
    assert task["specification"]["topic"] == "Local LLMs"
    assert task["region"] == "India"
    assert task["intent_confirmed"] is False

    # Confirm intent
    spec = task["specification"]
    spec["tone"] = "Technical"
    confirm_res = client.post(
        f"/api/v1/tasks/{task['id']}/confirm-intent",
        json={"confirmed_command": task["confirmed_command"], "specification": spec},
    )
    assert confirm_res.status_code == 200
    confirmed = confirm_res.json()
    assert confirmed["intent_confirmed"] is True
    assert confirmed["status"] == "queued"
    assert confirmed["current_stage"] == "research_ready"
    assert confirmed["tone"] == "Technical"

    # Verify events logged
    ev_res = client.get(f"/api/v1/tasks/{task['id']}/events/list")
    assert ev_res.status_code == 200
    event_types = [e["event_type"] for e in ev_res.json()]
    assert "intent.extracted" in event_types
    assert "intent.validation.completed" in event_types


def test_brand_settings_roundtrip(client):
    res = client.get("/api/v1/settings")
    assert res.status_code == 200
    settings = res.json()
    settings["brand_name"] = "Skydive Studio"
    settings["default_dimensions"] = "1200x1200"

    put_res = client.put("/api/v1/settings", json=settings)
    assert put_res.status_code == 200
    assert put_res.json()["brand_name"] == "Skydive Studio"


def test_workspace_path_traversal_blocked(tmp_path):
    wm = WorkspaceManager(tmp_path / "ws", tmp_path / "tmp")
    with pytest.raises(ValueError):
        wm.resolve_safe_path("../../etc/passwd")
    with pytest.raises(ValueError):
        wm.resolve_safe_path("C:/Windows/System32")
