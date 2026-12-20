"""Automated tests for Phase E: ModelProvider, memory/model preflight, and DesktopAgentController."""

import json
import httpx
import pytest

from desktop.agent.controller import DesktopAgentController
from desktop.agent.model_provider import (
    MemoryPreflightResult,
    ModelAvailabilityResult,
    ModelResponseError,
    OllamaModelProvider,
    PlannerOutput,
    PlannerStepSpec,
    build_execution_plan,
)
from desktop.agent.schemas import ActionResult, ActionSpec, AgentStateV2, ScreenObservation, WindowInfo
from desktop.agent.screen_observation import ScreenObservationService


def _mock_ollama_provider(responses: list[httpx.Response], monkeypatch) -> OllamaModelProvider:
    idx = {"i": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "qwen2.5:1.5b"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": []})
        i = min(idx["i"], len(responses) - 1)
        idx["i"] += 1
        return responses[i]

    transport = httpx.MockTransport(handler)
    provider = OllamaModelProvider()
    monkeypatch.setattr(
        provider,
        "_client",
        lambda timeout=None: httpx.Client(base_url=provider.base_url, transport=transport),
    )
    return provider


def test_1_and_13_and_14_ollama_availability_vision_and_no_cloud_fallback(monkeypatch) -> None:
    provider = _mock_ollama_provider([], monkeypatch)
    assert provider.cloud_fallback_enabled is False

    ok = provider.check_model_available(require_vision=False)
    assert ok.available is True
    assert ok.cloud_fallback_enabled is False

    # Text-only qwen2.5:1.5b must NOT claim vision capability
    vis = provider.check_model_available(require_vision=True)
    assert vis.available is False
    assert vis.supports_vision is False

    # Unreachable Ollama server
    def fail_handler(_req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    fail_t = httpx.MockTransport(fail_handler)
    monkeypatch.setattr(provider, "_client", lambda timeout=None: httpx.Client(base_url=provider.base_url, transport=fail_t))
    down = provider.check_model_available()
    assert down.available is False
    assert down.cloud_fallback_enabled is False


def test_2_and_3_invalid_model_responses_and_structured_plan_validation(monkeypatch) -> None:
    bad_resp = httpx.Response(200, json={"response": "not valid json"})
    provider = _mock_ollama_provider([bad_resp, bad_resp, bad_resp], monkeypatch)
    with pytest.raises(ModelResponseError):
        provider.generate_plan("Open Notepad")

    # Valid structured plan validation
    out = PlannerOutput(
        goal_summary="Wait briefly",
        steps=[PlannerStepSpec(action_type="wait", target="ui", value="0.01", reason="Wait")],
    )
    plan = build_execution_plan("Wait briefly", out)
    assert len(plan.steps) == 1
    assert plan.steps[0].action_type == "wait"

    # Rejects arbitrary shell command action type
    bad_out = PlannerOutput(
        goal_summary="Bad",
        steps=[PlannerStepSpec(action_type="shell_exec", target="rm -rf", reason="Unsafe")],
    )
    with pytest.raises(Exception):
        build_execution_plan("Bad", bad_out)


def test_4_memory_preflight_failure(monkeypatch) -> None:
    provider = _mock_ollama_provider([], monkeypatch)
    monkeypatch.setattr("desktop.agent.model_provider.get_system_memory_mb", lambda: (16000.0, 400.0, 97))
    ctrl = DesktopAgentController(model_provider=provider, min_available_ram_mb=1024.0)
    res = ctrl.run_instruction("Wait 1 second")
    assert res.state == AgentStateV2.FAILED
    assert "Insufficient available RAM" in res.summary


def test_5_observe_plan_act_verify_sequence(monkeypatch) -> None:
    plan_json = json.dumps(
        {
            "goal_summary": "Wait and verify",
            "delegate_to_contentpilot": False,
            "steps": [{"action_type": "wait", "target": "ui", "value": "0.01", "reason": "Pause briefly"}],
        }
    )
    provider = _mock_ollama_provider([httpx.Response(200, json={"response": plan_json})], monkeypatch)
    monkeypatch.setattr(
        provider,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )

    observer = ScreenObservationService(enabled=True, window_inspector=lambda: WindowInfo(hwnd=0, title=""))
    states: list[AgentStateV2] = []
    ctrl = DesktopAgentController(model_provider=provider, screen_observer=observer)
    res = ctrl.run_instruction("Wait briefly", progress_callback=lambda s, _m: states.append(s))

    assert res.state == AgentStateV2.COMPLETED
    assert AgentStateV2.OBSERVING_SCREEN in states
    assert AgentStateV2.PLANNING in states
    assert AgentStateV2.EXECUTING in states
    assert AgentStateV2.VERIFYING in states
    assert len(res.action_results) == 1
    assert res.action_results[0].verification_status == "verified"


def test_6_7_8_permission_integration_high_risk_and_blocked(monkeypatch) -> None:
    high_plan = json.dumps(
        {
            "goal_summary": "Delete file",
            "delegate_to_contentpilot": False,
            "steps": [{"action_type": "click", "target": "Delete report.pdf", "reason": "Delete file"}],
        }
    )
    provider = _mock_ollama_provider([httpx.Response(200, json={"response": high_plan})], monkeypatch)
    monkeypatch.setattr(
        provider,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )

    ctrl = DesktopAgentController(model_provider=provider)
    # Without approval -> blocked
    res_denied = ctrl.run_instruction("Delete report.pdf")
    assert res_denied.state == AgentStateV2.FAILED
    assert res_denied.action_results[0].result == "blocked"

    # Blocked never-bypass action even if callback tries to approve
    bypass_plan = json.dumps(
        {
            "goal_summary": "Bypass CAPTCHA",
            "delegate_to_contentpilot": False,
            "steps": [{"action_type": "click", "target": "reCAPTCHA", "reason": "Bypass CAPTCHA"}],
        }
    )
    provider2 = _mock_ollama_provider([httpx.Response(200, json={"response": bypass_plan})], monkeypatch)
    monkeypatch.setattr(
        provider2,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )
    ctrl2 = DesktopAgentController(model_provider=provider2)
    res_bypass = ctrl2.run_instruction("Solve captcha", permission_callback=lambda _r: "approve_once")
    assert res_bypass.state == AgentStateV2.FAILED
    assert res_bypass.action_results[0].result == "blocked"


def test_9_and_16_cancellation_stops_execution_with_zero_subsequent_actions(monkeypatch) -> None:
    two_steps = json.dumps(
        {
            "goal_summary": "Two waits",
            "delegate_to_contentpilot": False,
            "steps": [
                {"action_type": "wait", "target": "ui", "value": "0.01", "reason": "Step 1"},
                {"action_type": "wait", "target": "ui", "value": "0.01", "reason": "Step 2"},
            ],
        }
    )
    provider = _mock_ollama_provider([httpx.Response(200, json={"response": two_steps})], monkeypatch)
    monkeypatch.setattr(
        provider,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )
    ctrl = DesktopAgentController(model_provider=provider)
    orig_exec = ctrl.action_service.execute

    def exec_and_cancel(action, **kwargs):
        res = orig_exec(action, **kwargs)
        ctrl.cancel()
        return res

    monkeypatch.setattr(ctrl.action_service, "execute", exec_and_cancel)
    res = ctrl.run_instruction("Run two steps")
    assert res.state == AgentStateV2.CANCELLED
    assert len(res.action_results) == 1


def test_10_maximum_action_limit(monkeypatch) -> None:
    many_steps = json.dumps(
        {
            "goal_summary": "Too many steps",
            "delegate_to_contentpilot": False,
            "steps": [{"action_type": "wait", "target": "ui", "value": "0.01", "reason": f"S{i}"} for i in range(5)],
        }
    )
    provider = _mock_ollama_provider([httpx.Response(200, json={"response": many_steps})], monkeypatch)
    monkeypatch.setattr(
        provider,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )
    ctrl = DesktopAgentController(model_provider=provider, max_actions=2)
    res = ctrl.run_instruction("Run 5 steps")
    assert res.state == AgentStateV2.FAILED
    assert "maximum action limit" in res.summary
    assert len(res.action_results) == 2


def test_11_and_12_and_17_verification_failure_replanning_and_retry_limit(monkeypatch) -> None:
    fail_plan = json.dumps(
        {
            "goal_summary": "Click missing",
            "delegate_to_contentpilot": False,
            "steps": [{"action_type": "click", "target": "MissingBtn", "reason": "Click"}],
        }
    )
    ok_plan = json.dumps(
        {
            "goal_summary": "Wait instead",
            "delegate_to_contentpilot": False,
            "steps": [{"action_type": "wait", "target": "ui", "value": "0.01", "reason": "Wait"}],
        }
    )
    # 1) Fails then replans and succeeds
    provider = _mock_ollama_provider(
        [httpx.Response(200, json={"response": fail_plan}), httpx.Response(200, json={"response": ok_plan})],
        monkeypatch,
    )
    monkeypatch.setattr(
        provider,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )
    ctrl = DesktopAgentController(model_provider=provider, max_plan_retries=2)
    monkeypatch.setattr(
        ctrl.action_service,
        "execute",
        lambda action, **_kw: ActionResult(
            action_id=action.action_id,
            action_type=action.action_type,
            target=action.target,
            reason=action.reason,
            started_at="2026-01-01T00:00:00Z",
            completed_at="2026-01-01T00:00:01Z",
            result="failed" if action.action_type == "click" else "success",
            verification_status="failed" if action.action_type == "click" else "verified",
            error="MissingBtn not found" if action.action_type == "click" else None,
        ),
    )
    res = ctrl.run_instruction("Do task")
    assert res.state == AgentStateV2.COMPLETED
    assert res.replan_count == 1

    # 2) Exceeds replan retry limit -> truthful FAILED
    provider_fail = _mock_ollama_provider(
        [httpx.Response(200, json={"response": fail_plan})],
        monkeypatch,
    )
    monkeypatch.setattr(
        provider_fail,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )
    ctrl_fail = DesktopAgentController(model_provider=provider_fail, max_plan_retries=1)
    monkeypatch.setattr(
        ctrl_fail.action_service,
        "execute",
        lambda action, **_kw: ActionResult(
            action_id=action.action_id,
            action_type=action.action_type,
            target=action.target,
            reason=action.reason,
            started_at="2026-01-01T00:00:00Z",
            completed_at="2026-01-01T00:00:01Z",
            result="failed",
            verification_status="failed",
            error="MissingBtn not found",
        ),
    )
    res_fail = ctrl_fail.run_instruction("Do failing task")
    assert res_fail.state == AgentStateV2.FAILED
    assert res_fail.replan_count == 2
    assert "replan attempts" in res_fail.summary


def test_18_ollama_provider_env_config_endpoint_payload_and_404_body(monkeypatch) -> None:
    from desktop.agent.model_provider import ModelUnavailableError

    monkeypatch.delenv("OLLAMA_BASE_URL", raising=False)
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    default_p = OllamaModelProvider()
    assert default_p.base_url == "http://localhost:11434"
    assert default_p.model_name == "qwen2.5:1.5b"

    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    monkeypatch.setenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            404,
            headers={"Server": "Ollama/0.40.24"},
            json={"error": "model 'missing:tag' not found"},
        )

    provider = OllamaModelProvider()
    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        provider,
        "_client",
        lambda timeout=None: httpx.Client(base_url=provider.base_url, transport=transport),
    )

    with pytest.raises(ModelUnavailableError) as exc_info:
        provider.generate_plan("Wait briefly")

    assert captured["url"] == "http://localhost:11434/api/generate"
    assert captured["body"]["model"] == "qwen2.5:1.5b"
    assert "Ollama/0.40.24" in str(exc_info.value)
    assert "model 'missing:tag' not found" in str(exc_info.value)


def test_19_model_provider_cancel_resets_for_next_instruction(monkeypatch) -> None:
    plan_json = json.dumps(
        {
            "goal_summary": "Done",
            "delegate_to_contentpilot": False,
            "steps": [{"action_type": "wait", "target": "ui", "value": "0.01", "reason": "Wait"}],
        }
    )
    provider = _mock_ollama_provider([httpx.Response(200, json={"response": plan_json})], monkeypatch)
    monkeypatch.setattr(
        provider,
        "check_memory_preflight",
        lambda min_available_mb=1024.0: MemoryPreflightResult(
            ok=True, total_ram_mb=16000, available_ram_mb=4000, memory_load_pct=75, min_required_mb=1024
        ),
    )

    ctrl = DesktopAgentController(model_provider=provider)
    ctrl.cancel()
    res = ctrl.run_instruction("Wait briefly")
    assert res.state == AgentStateV2.COMPLETED


def test_15_contentpilot_delegation_preserves_approval_gate(monkeypatch) -> None:
    ctrl = DesktopAgentController()
    called = {"create": 0}

    def fake_create(cmd, input_mode="text"):
        called["create"] += 1
        return {"id": "cp-1", "title": "AI Agents LinkedIn", "status": "waiting_for_user"}

    monkeypatch.setattr(ctrl.backend_client, "create_task", fake_create)
    res = ctrl.run_instruction("Research trending AI topics in India and prepare a LinkedIn post")
    assert res.delegated_to_contentpilot is True
    assert res.state == AgentStateV2.AWAITING_PERMISSION
    assert called["create"] == 1
    assert res.task is not None and res.task["id"] == "cp-1"
