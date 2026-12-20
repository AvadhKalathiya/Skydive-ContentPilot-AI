def test_m02_content_editing_creates_new_version_without_overwriting(client):
    t = client.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "AI Agents in India"}).json()
    task_id = t["id"]

    client.post(
        f"/api/v1/tasks/{task_id}/confirm-intent",
        json={"confirmed_command": t["confirmed_command"], "specification": t["specification"]},
    )
    client.post(f"/api/v1/tasks/{task_id}/run-research")

    # v1 generated
    c1 = client.get(f"/api/v1/tasks/{task_id}/content").json()
    assert c1["version"] == 1

    # Edit content -> creates v2
    edit_res = client.put(
        f"/api/v1/tasks/{task_id}/content",
        json={
            "headline": "Edited Headline for AI Agents",
            "hook": "Updated opening hook.",
            "linkedin_post": "Updated LinkedIn post body.",
            "instagram_caption": "Updated Instagram caption.",
            "call_to_action": "Share your thoughts.",
        },
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["version"] == 2
    assert edit_res.json()["content"]["headline"] == "Edited Headline for AI Agents"


def test_m03_design_prompts_and_asset_preview_serving(client):
    t = client.post("/api/v1/tasks", json={"input_mode": "text", "command_text": "Local LLMs in India"}).json()
    task_id = t["id"]

    client.post(
        f"/api/v1/tasks/{task_id}/confirm-intent",
        json={"confirmed_command": t["confirmed_command"], "specification": t["specification"]},
    )
    client.post(f"/api/v1/tasks/{task_id}/run-research")

    prompts_res = client.get(f"/api/v1/tasks/{task_id}/design-prompts")
    assert prompts_res.status_code == 200
    assert "canva" in prompts_res.json()
    assert "chatgpt" in prompts_res.json()

    # Render HTML/CSS and fetch preview thumbnail via API
    render_res = client.post(f"/api/v1/tasks/{task_id}/html-design/render", json={})
    assert render_res.status_code == 200
    asset_id = render_res.json()["asset_id"]

    prev_res = client.get(f"/api/v1/tasks/{task_id}/assets/{asset_id}/preview")
    assert prev_res.status_code == 200
    assert prev_res.headers["content-type"] == "image/png"
    assert len(prev_res.content) > 100


def test_preflight_endpoint_confirms_zero_paid_apis(client):
    res = client.get("/api/v1/system/preflight")
    assert res.status_code == 200
    body = res.json()
    assert body["checks"]["zero_cost_policy"]["ok"] is True
    assert body["checks"]["zero_cost_policy"]["paid_apis_enabled"] is False
