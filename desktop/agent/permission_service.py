"""Centralized fail-closed ActionPermissionService for Autonomous Desktop Agent V2."""

from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
import threading
import time
from typing import Any, Callable, Literal
from uuid import uuid4

from desktop.agent.schemas import (
    ActionSpec,
    ApprovalToken,
    PermissionDecision,
    PermissionRequest,
    RiskLevel,
)

PermissionCallback = Callable[[PermissionRequest], Literal["approve_once", "reject", "cancel_task"] | None]

_RISK_ORDER: dict[str, int] = {"low": 1, "medium": 2, "high": 3, "blocked": 4}

_BLOCKED_RE = re.compile(
    r"(captcha|recaptcha|hcaptcha|turnstile|bypass\s*(auth|login|mfa|2fa|security|access)|"
    r"\bmfa\b|\b2fa\b|password|passcode|otp\b|cvv\b|cvc\b|rm\s+-rf|del\s+/f|format\s+[a-z]:)",
    re.IGNORECASE,
)
_HIGH_RE = re.compile(
    r"(delete|remove|erase|send\s*(email|message|dm)|publish|post\s+to|submit\s+form|"
    r"purchase|payment|checkout|pay\b|buy\b|security\s*setting|install|uninstall|"
    r"powershell|cmd\.exe|shell\s+command|registry)",
    re.IGNORECASE,
)
_MEDIUM_RE = re.compile(
    r"(search|save|draft|create\s+folder|mkdir|rename|edit|upload|import|export)",
    re.IGNORECASE,
)


def compute_action_fingerprint(action: ActionSpec) -> str:
    """Binds approval strictly to action_type, target, value, and non-ephemeral parameters."""
    safe_meta = {
        k: v
        for k, v in action.metadata.items()
        if k not in ("browser_page", "previous_observation", "timeout_seconds")
    }
    payload = {
        "action_type": action.action_type,
        "target": action.target,
        "value": action.value,
        "metadata": safe_meta,
    }
    raw = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class ActionPermissionService:
    """Evaluates risk, enforces never-bypass rules, and gates execution with single-use approvals."""

    def __init__(
        self,
        confirm_medium_actions: bool = False,
        default_approval_ttl_seconds: float = 60.0,
    ) -> None:
        self.confirm_medium_actions = confirm_medium_actions
        self.default_ttl = default_approval_ttl_seconds
        self._lock = threading.Lock()
        self._consumed_tokens: set[str] = set()
        self.audit_log: list[dict[str, Any]] = []

    def classify_risk(self, action: ActionSpec) -> RiskLevel | None:
        """Classifies action risk; returns None if uncertain/invalid so caller fails closed."""
        combined = f"{action.action_type} {action.target} {action.value or ''} {action.reason}"
        if _BLOCKED_RE.search(combined):
            return "blocked"

        detected: RiskLevel
        if _HIGH_RE.search(combined):
            detected = "high"
        elif action.action_type in ("type_text",) or _MEDIUM_RE.search(combined):
            detected = "medium"
        elif action.action_type in (
            "observe",
            "screenshot",
            "focus_window",
            "navigate_url",
            "scroll",
            "wait",
            "click",
            "double_click",
            "press_shortcut",
        ):
            detected = "low"
        else:
            return None

        # Explicit risk_level can only escalate risk, never downgrade it
        if action.risk_level is not None:
            if action.risk_level not in _RISK_ORDER:
                return None
            if _RISK_ORDER[action.risk_level] > _RISK_ORDER[detected]:
                return action.risk_level
        return detected

    def build_permission_request(self, action: ActionSpec, risk_level: RiskLevel) -> PermissionRequest:
        expires = (datetime.now(timezone.utc) + timedelta(seconds=self.default_ttl)).isoformat()
        target_desc = action.target or action.action_type
        return PermissionRequest(
            request_id=f"perm_{uuid4().hex[:10]}",
            action_id=action.action_id,
            action_type=action.action_type,
            target=action.target,
            reason=action.reason,
            risk_level=risk_level,
            summary=f"Skydive wants to {action.action_type.replace('_', ' ')} '{target_desc}'.",
            expires_at=expires,
        )

    def issue_approval(self, action: ActionSpec, ttl_seconds: float | None = None) -> ApprovalToken:
        ttl = ttl_seconds if ttl_seconds is not None else self.default_ttl
        return ApprovalToken(
            token_id=f"tok_{uuid4().hex[:10]}",
            action_fingerprint=compute_action_fingerprint(action),
            expires_at_monotonic=time.monotonic() + ttl,
            used=False,
        )

    def evaluate_and_consume(
        self,
        action: ActionSpec,
        approval_token: ApprovalToken | None = None,
        permission_callback: PermissionCallback | None = None,
        require_explicit_risk: bool = False,
    ) -> PermissionDecision:
        """Fail-closed permission gate. Never interprets silence/timeout/errors as approval."""
        try:
            if require_explicit_risk and action.risk_level is None:
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level="blocked",
                        decision="blocked",
                        reason="Missing explicit risk classification; failing closed.",
                    )
                )

            risk = self.classify_risk(action)
            if risk is None:
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level="blocked",
                        decision="blocked",
                        reason="Uncertain or invalid risk classification; failing closed.",
                    )
                )

            if risk == "blocked":
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level="blocked",
                        decision="blocked",
                        reason=f"Action '{action.action_type}' on '{action.target}' violates safety/never-bypass rules.",
                    )
                )

            if risk == "low" or (risk == "medium" and not self.confirm_medium_actions):
                return self._record(
                    PermissionDecision(
                        allowed=True,
                        risk_level=risk,
                        decision="approved",
                        reason=f"{risk.upper()} risk action permitted.",
                    )
                )

            # MEDIUM (when confirm_medium_actions=True) or HIGH always require explicit single-use approval
            if approval_token is not None:
                return self._validate_and_consume_token(action, risk, approval_token)

            req = self.build_permission_request(action, risk)
            if permission_callback is None:
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level=risk,
                        decision="rejected",
                        reason=f"{risk.upper()} risk action requires explicit user confirmation.",
                        permission_request=req,
                    )
                )

            response = permission_callback(req)
            if response == "approve_once":
                # Re-validate target & fingerprint immediately before granting
                token = self.issue_approval(action)
                return self._validate_and_consume_token(action, risk, token)
            if response == "cancel_task":
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level=risk,
                        decision="cancelled",
                        reason="User cancelled task during permission prompt.",
                        permission_request=req,
                    )
                )
            return self._record(
                PermissionDecision(
                    allowed=False,
                    risk_level=risk,
                    decision="rejected",
                    reason="User rejected or did not approve the action.",
                    permission_request=req,
                )
            )
        except Exception as exc:
            return self._record(
                PermissionDecision(
                    allowed=False,
                    risk_level="blocked",
                    decision="blocked",
                    reason=f"Permission evaluation failed closed: {exc}",
                )
            )

    def _validate_and_consume_token(
        self, action: ActionSpec, risk: RiskLevel, token: ApprovalToken
    ) -> PermissionDecision:
        with self._lock:
            if token.used or token.token_id in self._consumed_tokens:
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level=risk,
                        decision="rejected",
                        reason="Approval token has already been used (single-use only).",
                    )
                )
            if time.monotonic() > token.expires_at_monotonic:
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level=risk,
                        decision="rejected",
                        reason="Approval token has expired; request confirmation again.",
                    )
                )
            expected_fp = compute_action_fingerprint(action)
            if token.action_fingerprint != expected_fp:
                return self._record(
                    PermissionDecision(
                        allowed=False,
                        risk_level=risk,
                        decision="rejected",
                        reason="Action target or parameters changed after approval; re-approval required.",
                    )
                )
            token.used = True
            self._consumed_tokens.add(token.token_id)
            return self._record(
                PermissionDecision(
                    allowed=True,
                    risk_level=risk,
                    decision="approved",
                    reason=f"Explicit single-use approval verified for {risk.upper()} risk action.",
                )
            )

    def _record(self, decision: PermissionDecision) -> PermissionDecision:
        self.audit_log.append(decision.model_dump())
        return decision
