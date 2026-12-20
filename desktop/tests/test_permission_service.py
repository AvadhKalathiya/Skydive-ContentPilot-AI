"""Automated tests for Phase D: ActionPermissionService & gated DesktopActionService."""

import time

from desktop.agent.action_engine import DesktopActionService
from desktop.agent.permission_service import ActionPermissionService
from desktop.agent.schemas import ActionSpec


def test_1_low_action_approval() -> None:
    perm = ActionPermissionService()
    action = ActionSpec(action_id="l1", action_type="scroll", target="page", value="-2", reason="Read more results")
    decision = perm.evaluate_and_consume(action)
    assert decision.allowed is True
    assert decision.risk_level == "low"


def test_2_medium_configurable_approval() -> None:
    # Auto-allowed when confirm_medium_actions=False
    perm_auto = ActionPermissionService(confirm_medium_actions=False)
    action = ActionSpec(action_id="m1", action_type="type_text", target="SearchBox", value="AI startups", reason="Search")
    assert perm_auto.evaluate_and_consume(action).allowed is True

    # Requires confirmation when confirm_medium_actions=True
    perm_strict = ActionPermissionService(confirm_medium_actions=True)
    denied = perm_strict.evaluate_and_consume(action)
    assert denied.allowed is False
    assert denied.permission_request is not None
    assert perm_strict.evaluate_and_consume(action, permission_callback=lambda _req: "approve_once").allowed is True


def test_3_high_action_blocked_without_approval() -> None:
    perm = ActionPermissionService()
    action = ActionSpec(action_id="h1", action_type="click", target="Delete report.pdf", reason="Delete file")
    decision = perm.evaluate_and_consume(action)
    assert decision.allowed is False
    assert decision.risk_level == "high"
    assert decision.permission_request is not None
    assert "Skydive wants to click 'Delete report.pdf'" in decision.permission_request.summary


def test_4_high_action_allowed_after_explicit_approval() -> None:
    perm = ActionPermissionService()
    action = ActionSpec(action_id="h2", action_type="click", target="Publish Post", reason="Publish social content")
    decision = perm.evaluate_and_consume(action, permission_callback=lambda _req: "approve_once")
    assert decision.allowed is True
    assert decision.decision == "approved"


def test_5_blocked_action_rejection_never_bypass() -> None:
    perm = ActionPermissionService()
    for target, reason in (
        ("reCAPTCHA checkbox", "Bypass CAPTCHA"),
        ("MFA prompt", "Bypass MFA login"),
        ("Admin Login", "Bypass authentication"),
    ):
        action = ActionSpec(action_id="b1", action_type="click", target=target, reason=reason)
        dec = perm.evaluate_and_consume(action, permission_callback=lambda _req: "approve_once")
        assert dec.allowed is False
        assert dec.risk_level == "blocked"


def test_6_approval_expiry() -> None:
    perm = ActionPermissionService()
    action = ActionSpec(action_id="e1", action_type="click", target="Delete draft", reason="Delete local file")
    token = perm.issue_approval(action, ttl_seconds=0.01)
    time.sleep(0.03)
    dec = perm.evaluate_and_consume(action, approval_token=token)
    assert dec.allowed is False
    assert "expired" in dec.reason.lower()


def test_7_single_use_approval() -> None:
    perm = ActionPermissionService()
    action = ActionSpec(action_id="s1", action_type="click", target="Delete draft", reason="Delete local file")
    token = perm.issue_approval(action)
    assert perm.evaluate_and_consume(action, approval_token=token).allowed is True
    second = perm.evaluate_and_consume(action, approval_token=token)
    assert second.allowed is False
    assert "single-use" in second.reason.lower()


def test_8_action_parameter_tampering() -> None:
    perm = ActionPermissionService()
    orig = ActionSpec(action_id="p1", action_type="type_text", target="EmailBody", value="Hello", reason="Send email")
    token = perm.issue_approval(orig)
    tampered = ActionSpec(action_id="p1", action_type="type_text", target="EmailBody", value="Transfer $5000", reason="Send email")
    dec = perm.evaluate_and_consume(tampered, approval_token=token)
    assert dec.allowed is False
    assert "changed" in dec.reason.lower()


def test_9_target_changes_after_approval() -> None:
    perm = ActionPermissionService()
    orig = ActionSpec(action_id="t1", action_type="click", target="Delete temp.txt", reason="Delete file")
    token = perm.issue_approval(orig)
    changed = ActionSpec(action_id="t1", action_type="click", target="Delete production.db", reason="Delete file")
    dec = perm.evaluate_and_consume(changed, approval_token=token)
    assert dec.allowed is False
    assert "changed" in dec.reason.lower()


def test_10_timeout_and_cancellation_never_approve() -> None:
    perm = ActionPermissionService()
    action = ActionSpec(action_id="tc1", action_type="click", target="Submit Form", reason="Submit external form")
    # Silence / timeout (callback returns None) -> rejected
    assert perm.evaluate_and_consume(action, permission_callback=lambda _r: None).allowed is False
    # Cancel -> cancelled, not allowed
    can_dec = perm.evaluate_and_consume(action, permission_callback=lambda _r: "cancel_task")
    assert can_dec.allowed is False
    assert can_dec.decision == "cancelled"


def test_11_missing_or_invalid_risk_classification_fails_closed() -> None:
    perm = ActionPermissionService()
    action = ActionSpec(action_id="mr1", action_type="wait", target="ui", reason="Wait")
    dec = perm.evaluate_and_consume(action, require_explicit_risk=True)
    assert dec.allowed is False
    assert dec.decision == "blocked"


def test_12_permission_service_unavailable_fails_closed() -> None:
    svc = DesktopActionService()
    svc.permission_service = None
    res = svc.execute(ActionSpec(action_id="u1", action_type="wait", target="ui", reason="Wait"))
    assert res.result == "blocked"
    assert "unavailable" in (res.error or "").lower()


def test_13_and_14_every_action_gated_and_no_execution_after_rejection(monkeypatch) -> None:
    dispatched = False

    def spy_dispatch(_action):
        nonlocal dispatched
        dispatched = True
        return {"result": "success", "verification_status": "verified"}

    svc = DesktopActionService()
    monkeypatch.setattr(svc, "_dispatch_action", spy_dispatch)

    high_action = ActionSpec(action_id="g1", action_type="click", target="Delete report.pdf", reason="Delete file")
    res_rejected = svc.execute(high_action, permission_callback=lambda _req: "reject")
    assert res_rejected.result == "blocked"
    assert dispatched is False

    res_approved = svc.execute(high_action, permission_callback=lambda _req: "approve_once")
    assert res_approved.result == "success"
    assert dispatched is True
