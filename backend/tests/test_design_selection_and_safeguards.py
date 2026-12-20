import io
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient
from PIL import Image
import pytest
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, get_settings
from app.core.database import Base, create_app_engine, get_db
from app.main import create_app
from app.models.entities import AgentRun, Approval, ContentOutput, DesignWorkflow
from app.schemas.agents import AgentResult


def _png_bytes(width: int = 300, height: int = 300, color: tuple[int, int, int] = (20, 90, 200)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color).save(buf, format="PNG")
    return buf.getvalue()


def _create_and_confirm_task(client: TestClient, deliverables: list[str]) -> str:
    create_resp = client.post(
        "/api/v1/tasks",
        json={"command_text": "Research AI agent workflows in India", "input_mode": "text"},
    )
    assert create_resp.status_code == 201
    task = create_resp.json()
    task_id = task["id"]

    spec = dict(task["specification"])
    spec["deliverables"] = deliverables
    confirm_resp = client.post(
        f"/api/v1/tasks/{task_id}/confirm-intent",
        json={
            "confirmed_command": "Research AI agent workflows in India",
            "specification": spec,
        },
    )
    assert confirm_resp.status_code == 200
    return task_id


def test_design_selection_validation_rejects_empty_and_invalid(client: TestClient) -> None:
    create_resp = client.post(
        "/api/v1/tasks",
        json={"command_text": "Research cloud trends", "input_mode": "text"},
    )
    assert create_resp.status_code == 201
    task = create_resp.json()
    task_id = task["id"]

    # 5. Rejection when no design path is selected
    no_design_spec = dict(task["specification"])
    no_design_spec["deliverables"] = ["research_report", "linkedin_post"]
    resp_empty = client.post(
        f"/api/v1/tasks/{task_id}/confirm-intent",
        json={"confirmed_command": "Research cloud trends", "specification": no_design_spec},
    )
    assert resp_empty.status_code == 422

    # 6. Rejection of invalid deliverable values
    invalid_spec = dict(task["specification"])
    invalid_spec["deliverables"] = ["canva_design", "unknown_tool"]
    resp_invalid = client.post(
        f"/api/v1/tasks/{task_id}/confirm-intent",
        json={"confirmed_command": "Research cloud trends", "specification": invalid_spec},
    )
    assert resp_invalid.status_code == 422


def test_persistence_after_retrieving_task(client: TestClient) -> None:
    deliverables = ["research_report", "linkedin_post", "canva_design"]
    task_id = _create_and_confirm_task(client, deliverables)

    get_resp = client.get(f"/api/v1/tasks/{task_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["specification"]["deliverables"] == deliverables


def test_canva_only_selection_and_unselected_import_rejection(client: TestClient) -> None:
    task_id = _create_and_confirm_task(client, ["research_report", "linkedin_post", "canva_design"])

    res_resp = client.post(f"/api/v1/tasks/{task_id}/run-research")
    assert res_resp.status_code == 200

    app_resp = client.post(f"/api/v1/tasks/{task_id}/approve-content")
    assert app_resp.status_code == 200
    app_data = app_resp.json()
    assert app_data["html_render"] is None
    assert app_data["status"] == "waiting_for_user"
    assert app_data["quality_report"]["selected_workflows"] == ["canva_design"]
    assert set(app_data["quality_report"]["unselected_workflows"]) == {"chatgpt_image", "html_css_design"}
    assert app_data["quality_report"]["missing_assets"] == ["canva_design"]

    # 12. Importing an unselected workflow is rejected
    bad_import = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "chatgpt"},
        files={"file": ("gpt.png", _png_bytes(), "image/png")},
    )
    assert bad_import.status_code == 400
    assert bad_import.json()["detail"]["code"] == "ASSET_VALIDATION_FAILED"

    # Import selected Canva asset -> export completes
    good_import = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "canva"},
        files={"file": ("canva.png", _png_bytes(), "image/png")},
    )
    assert good_import.status_code == 200

    exp_resp = client.post(f"/api/v1/tasks/{task_id}/export")
    assert exp_resp.status_code == 200
    exp_data = exp_resp.json()
    assert exp_data["status"] == "completed"
    assert exp_data["quality_report"]["missing_assets"] == []
    assert exp_data["quality_report"]["completed_workflows"] == ["canva_design"]


def test_chatgpt_only_selection(client: TestClient) -> None:
    task_id = _create_and_confirm_task(client, ["research_report", "chatgpt_image"])
    assert client.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200

    app_resp = client.post(f"/api/v1/tasks/{task_id}/approve-content")
    assert app_resp.status_code == 200
    assert app_resp.json()["status"] == "waiting_for_user"
    assert app_resp.json()["quality_report"]["missing_assets"] == ["chatgpt_image"]

    imp = client.post(
        f"/api/v1/tasks/{task_id}/assets/import",
        data={"workflow_type": "chatgpt"},
        files={"file": ("gpt.png", _png_bytes(), "image/png")},
    )
    assert imp.status_code == 200

    exp = client.post(f"/api/v1/tasks/{task_id}/export")
    assert exp.status_code == 200
    assert exp.json()["status"] == "completed"


def test_html_css_only_selection_completes_automatically(client: TestClient) -> None:
    task_id = _create_and_confirm_task(client, ["research_report", "html_css_design"])
    assert client.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200

    app_resp = client.post(f"/api/v1/tasks/{task_id}/approve-content")
    assert app_resp.status_code == 200
    data = app_resp.json()
    assert data["status"] == "completed"
    assert data["html_render"] is not None
    assert data["quality_report"]["missing_assets"] == []
    assert set(data["quality_report"]["optional_assets"]) == {"canva_design", "chatgpt_image"}


@pytest.mark.parametrize(
    "deliverables,imports_needed",
    [
        (["research_report", "canva_design", "chatgpt_image"], ["canva", "chatgpt"]),
        (["research_report", "canva_design", "html_css_design"], ["canva"]),
        (["research_report", "chatgpt_image", "html_css_design"], ["chatgpt"]),
        (
            ["research_report", "canva_design", "chatgpt_image", "html_css_design"],
            ["canva", "chatgpt"],
        ),
    ],
)
def test_multiple_selected_combinations_require_all_selected(
    client: TestClient, deliverables: list[str], imports_needed: list[str]
) -> None:
    task_id = _create_and_confirm_task(client, deliverables)
    assert client.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200

    app_resp = client.post(f"/api/v1/tasks/{task_id}/approve-content")
    assert app_resp.status_code == 200
    assert app_resp.json()["status"] != "completed"

    # Import all but the last required external asset -> still not completed
    for wf in imports_needed[:-1]:
        assert (
            client.post(
                f"/api/v1/tasks/{task_id}/assets/import",
                data={"workflow_type": wf},
                files={"file": (f"{wf}.png", _png_bytes(), "image/png")},
            ).status_code
            == 200
        )
        partial_exp = client.post(f"/api/v1/tasks/{task_id}/export")
        assert partial_exp.status_code == 200
        assert partial_exp.json()["status"] != "completed"

    # Import final required asset -> completed
    last_wf = imports_needed[-1]
    assert (
        client.post(
            f"/api/v1/tasks/{task_id}/assets/import",
            data={"workflow_type": last_wf},
            files={"file": (f"{last_wf}.png", _png_bytes(), "image/png")},
        ).status_code
        == 200
    )

    final_exp = client.post(f"/api/v1/tasks/{task_id}/export")
    assert final_exp.status_code == 200
    assert final_exp.json()["status"] == "completed"
    assert final_exp.json()["quality_report"]["missing_assets"] == []

    # 15. Safe export retry
    retry_exp = client.post(f"/api/v1/tasks/{task_id}/export")
    assert retry_exp.status_code == 200
    assert retry_exp.json()["status"] == "completed"


def test_failed_selected_html_css_does_not_falsely_complete(client: TestClient) -> None:
    task_id = _create_and_confirm_task(client, ["research_report", "html_css_design"])
    assert client.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200

    failed_res = AgentResult(
        task_id=task_id,
        agent_id="A07",
        status="failed",
        output={"status": "failed", "error_message": "Simulated Playwright crash"},
        errors=["Simulated Playwright crash"],
        started_at="2026-01-01T00:00:00Z",
        completed_at="2026-01-01T00:00:01Z",
    )
    with patch("app.services.workflow_runner.run_a07_html_css", new=AsyncMock(return_value=failed_res)):
        app_resp = client.post(f"/api/v1/tasks/{task_id}/approve-content")
        assert app_resp.status_code == 200
        data = app_resp.json()
        assert data["status"] == "failed"
        assert "html_css_design" in data["quality_report"]["failed_workflows"]

    # Retry approve-content after failure is allowed and recovers
    retry_resp = client.post(f"/api/v1/tasks/{task_id}/approve-content")
    assert retry_resp.status_code == 200
    assert retry_resp.json()["status"] == "completed"


def test_duplicate_and_invalid_approval_safeguards(test_settings: Settings) -> None:
    engine = create_app_engine(test_settings.DATABASE_URL)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        task_id = _create_and_confirm_task(client, ["research_report", "html_css_design"])

        # 14. Invalid approval before content exists -> 404
        early_resp = client.post(f"/api/v1/tasks/{task_id}/approve-content")
        assert early_resp.status_code == 404

        assert client.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200
        first_app = client.post(f"/api/v1/tasks/{task_id}/approve-content")
        assert first_app.status_code == 200
        assert first_app.json()["status"] == "completed"

        # 13. Duplicate approval protection -> 409
        dup_app = client.post(f"/api/v1/tasks/{task_id}/approve-content")
        assert dup_app.status_code == 409
        assert dup_app.json()["detail"]["code"] == "INVALID_APPROVAL_STATE"

        with TestingSessionLocal() as db:
            approvals = list(
                db.scalars(
                    select(Approval).where(Approval.task_id == task_id, Approval.stage == "content")
                )
            )
            assert len(approvals) == 1

            # Invalid rejected state
            content = db.scalar(select(ContentOutput).where(ContentOutput.task_id == task_id))
            assert content is not None
            content.status = "rejected"
            db.commit()

        # Re-open another task or test rejected state directly on a fresh task
        task2_id = _create_and_confirm_task(client, ["research_report", "canva_design"])
        assert client.post(f"/api/v1/tasks/{task2_id}/run-research").status_code == 200
        with TestingSessionLocal() as db:
            content2 = db.scalar(select(ContentOutput).where(ContentOutput.task_id == task2_id))
            assert content2 is not None
            content2.status = "rejected"
            db.commit()
        rej_resp = client.post(f"/api/v1/tasks/{task2_id}/approve-content")
        assert rej_resp.status_code == 409

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_agent_run_attempt_number_increments(test_settings: Settings) -> None:
    engine = create_app_engine(test_settings.DATABASE_URL)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        task_id = _create_and_confirm_task(client, ["research_report", "html_css_design"])
        assert client.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200
        assert client.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200

        with TestingSessionLocal() as db:
            a03_runs = list(
                db.scalars(
                    select(AgentRun)
                    .where(AgentRun.task_id == task_id, AgentRun.agent_id == "A03")
                    .order_by(AgentRun.attempt_number.asc())
                )
            )
            assert [r.attempt_number for r in a03_runs] == [1, 2]

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_recovery_after_simulated_backend_restart_preserves_design_selection(test_settings: Settings) -> None:
    # Phase 1: create, confirm with html_css_design only, run research
    engine1 = create_app_engine(test_settings.DATABASE_URL)
    Session1 = sessionmaker(bind=engine1, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine1)

    app1 = create_app()
    app1.dependency_overrides[get_settings] = lambda: test_settings

    def get_db1():
        db = Session1()
        try:
            yield db
        finally:
            db.close()

    app1.dependency_overrides[get_db] = get_db1

    with TestClient(app1) as c1:
        task_id = _create_and_confirm_task(c1, ["research_report", "html_css_design"])
        assert c1.post(f"/api/v1/tasks/{task_id}/run-research").status_code == 200
    engine1.dispose()

    # Phase 2: fresh app/engine simulating restart
    engine2 = create_app_engine(test_settings.DATABASE_URL)
    Session2 = sessionmaker(bind=engine2, autoflush=False, autocommit=False, expire_on_commit=False)
    app2 = create_app()
    app2.dependency_overrides[get_settings] = lambda: test_settings

    def get_db2():
        db = Session2()
        try:
            yield db
        finally:
            db.close()

    app2.dependency_overrides[get_db] = get_db2

    with TestClient(app2) as c2:
        task_data = c2.get(f"/api/v1/tasks/{task_id}").json()
        assert task_data["specification"]["deliverables"] == ["research_report", "html_css_design"]
        app_resp = c2.post(f"/api/v1/tasks/{task_id}/approve-content")
        assert app_resp.status_code == 200
        assert app_resp.json()["status"] == "completed"

    Base.metadata.drop_all(bind=engine2)
    engine2.dispose()


def test_research_failure_in_a04_marks_failed_and_idempotent_retry_reuses_a03(test_settings: Settings) -> None:
    from app.models.entities import ResearchFinding, ResearchSource, Task

    engine = create_app_engine(test_settings.DATABASE_URL)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        task_id = _create_and_confirm_task(client, ["research_report", "html_css_design"])
        failed_a04 = AgentResult(
            task_id=task_id,
            agent_id="A04",
            status="failed",
            output={},
            errors=["Simulated LLM content timeout"],
            started_at="2026-01-01T00:00:00Z",
            completed_at="2026-01-01T00:00:01Z",
        )
        with patch("app.services.workflow_runner.run_a04_content", new=AsyncMock(return_value=failed_a04)):
            res1 = client.post(f"/api/v1/tasks/{task_id}/run-research")
            assert res1.status_code == 200
            assert res1.json()["status"] == "failed"
            assert res1.json()["stage"] == "content_generation"

        with TestingSessionLocal() as db:
            t = db.get(Task, task_id)
            assert t is not None
            assert t.status == "failed"
            assert t.current_stage == "content_generation"
            src_count_1 = len(list(db.scalars(select(ResearchSource).where(ResearchSource.task_id == task_id))))
            finding_count_1 = len(list(db.scalars(select(ResearchFinding).where(ResearchFinding.task_id == task_id))))
            assert src_count_1 > 0

        # Retry without failure -> reuses A03 without duplicating A03 runs or ResearchFinding rows
        res2 = client.post(f"/api/v1/tasks/{task_id}/run-research")
        assert res2.status_code == 200
        assert res2.json()["status"] == "waiting_for_user"
        assert res2.json()["current_stage"] == "content_approval"

        with TestingSessionLocal() as db:
            a03_runs = list(db.scalars(select(AgentRun).where(AgentRun.task_id == task_id, AgentRun.agent_id == "A03")))
            finding_count_2 = len(list(db.scalars(select(ResearchFinding).where(ResearchFinding.task_id == task_id))))
            assert len(a03_runs) == 1
            assert finding_count_2 == finding_count_1

    Base.metadata.drop_all(bind=engine)
    engine.dispose()
