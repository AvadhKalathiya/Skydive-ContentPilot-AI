import pytest
from langgraph.types import Command

from app.workflows.content_workflow import build_content_workflow


@pytest.mark.asyncio
async def test_full_langgraph_workflow_with_approval_checkpoints(tmp_path, test_settings):
    graph = build_content_workflow(test_settings)
    config = {"configurable": {"thread_id": "thread-e2e-1"}}

    initial_state = {
        "project_id": "proj-1",
        "task_id": "task-lg-1",
        "task_dir": str(tmp_path),
        "command_text": "Research trending AI agent topics in India for LinkedIn and Instagram.",
    }

    # Step 1: Runs A01 -> A02 -> interrupts at intent_confirmation
    state1 = await graph.ainvoke(initial_state, config=config)
    assert state1["current_stage"] == "intent_confirmation"
    assert state1["overall_status"] == "waiting_for_user"
    assert "__interrupt__" in state1

    # Step 2: Resume with user intent confirmation -> runs A03 -> A04 -> A05 -> interrupts at content_approval
    state2 = await graph.ainvoke(Command(resume={"specification": state1["intent"]}), config=config)
    assert state2["current_stage"] == "content_approval"
    assert state2["overall_status"] == "waiting_for_user"
    assert "master_content" in state2
    assert "design_prompts" in state2
    assert "__interrupt__" in state2

    # Step 3: Resume with content approval -> runs A06 -> A07 (Playwright PNG) -> A08 (Quality Export)
    state3 = await graph.ainvoke(
        Command(resume={"master_content": state2["master_content"]}),
        config=config,
    )
    assert state3["current_stage"] == "final_output"
    assert state3["overall_status"] == "partially_completed"
    assert state3["design_workflow_status"]["canva"]["status"] == "waiting_for_user"
    assert state3["design_workflow_status"]["chatgpt"]["status"] == "waiting_for_user"
    assert state3["design_workflow_status"]["html_css"]["status"] == "completed"
    assert (tmp_path / "03_Designs" / "03_HTML_CSS" / "html_css_design.png").exists()
    assert (tmp_path / "04_Final_Report" / "quality_report.json").exists()
    assert len(state3["agent_results"]) == 8


@pytest.mark.asyncio
async def test_api_run_research_and_approve_content_end_to_end(client):
    # Create task
    res = client.post(
        "/api/v1/tasks",
        json={"input_mode": "text", "command_text": "Research AI agent workflows in India for LinkedIn."},
    )
    assert res.status_code == 201
    task = res.json()

    # Confirm intent
    c_res = client.post(
        f"/api/v1/tasks/{task['id']}/confirm-intent",
        json={"confirmed_command": task["confirmed_command"], "specification": task["specification"]},
    )
    assert c_res.status_code == 200

    # Run research + content + prompts (A03-A05)
    rc_res = client.post(f"/api/v1/tasks/{task['id']}/run-research")
    assert rc_res.status_code == 200
    rc_body = rc_res.json()
    assert rc_body["current_stage"] == "content_approval"
    assert len(rc_body["research"]["sources"]) == 3

    # Approve content -> runs A06-A08
    app_res = client.post(f"/api/v1/tasks/{task['id']}/approve-content")
    assert app_res.status_code == 200
    app_body = app_res.json()
    assert app_body["status"] == "partially_completed"
    assert app_body["html_render"]["status"] == "completed"
    assert app_body["quality_report"]["outputs"]["html_css_design"] == "valid"
