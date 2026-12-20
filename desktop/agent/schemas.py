"""Structured schemas for Skydive ContentPilot AI Autonomous Desktop Agent V2."""

from enum import Enum
from typing import Any, Literal
from pydantic import BaseModel, Field


class AgentStateV2(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    UNDERSTANDING = "UNDERSTANDING"
    OBSERVING_SCREEN = "OBSERVING_SCREEN"
    PLANNING = "PLANNING"
    EXECUTING = "EXECUTING"
    AWAITING_PERMISSION = "AWAITING_PERMISSION"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


RiskLevel = Literal["low", "medium", "high", "blocked"]


class WindowInfo(BaseModel):
    hwnd: int = 0
    title: str = ""
    process_name: str = ""
    pid: int = 0
    bounds: tuple[int, int, int, int] | None = None


class UIElementInfo(BaseModel):
    element_id: str
    control_type: str
    name: str = ""
    automation_id: str = ""
    value: str = ""
    is_password: bool = False
    is_enabled: bool = True
    bounds: tuple[int, int, int, int] | None = None
    depth: int = 0


class ScreenObservation(BaseModel):
    observation_id: str
    timestamp: str
    authorized: bool
    window: WindowInfo
    elements: list[UIElementInfo] = Field(default_factory=list)
    summary: str = ""
    screenshot_captured: bool = False
    screenshot_bytes_len: int = 0
    screenshot_persisted: bool = False
    redacted_count: int = 0
    timed_out: bool = False
    cancelled: bool = False
    warnings: list[str] = Field(default_factory=list)
    error: str | None = None


class ActionSpec(BaseModel):
    action_id: str
    action_type: Literal[
        "observe",
        "focus_window",
        "navigate_url",
        "click",
        "double_click",
        "type_text",
        "press_shortcut",
        "scroll",
        "wait",
        "screenshot",
    ]
    target: str
    value: str | None = None
    reason: str
    risk_level: RiskLevel | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ActionResult(BaseModel):
    action_id: str
    action_type: str
    target: str
    reason: str
    started_at: str
    completed_at: str
    result: Literal["success", "failed", "blocked", "cancelled", "uncertain"]
    verification_status: Literal["verified", "unverified", "failed", "not_applicable"] = "not_applicable"
    error: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class ExecutionPlan(BaseModel):
    plan_id: str
    instruction: str
    steps: list[ActionSpec] = Field(default_factory=list)
    requires_screen_observation: bool = False
    created_at: str


class PermissionRequest(BaseModel):
    request_id: str
    action_id: str
    action_type: str
    target: str
    reason: str
    risk_level: RiskLevel
    summary: str
    options: list[Literal["approve_once", "reject", "cancel_task"]] = Field(
        default_factory=lambda: ["approve_once", "reject", "cancel_task"]
    )
    expires_at: str


class ApprovalToken(BaseModel):
    token_id: str
    action_fingerprint: str
    expires_at_monotonic: float
    used: bool = False


class PermissionDecision(BaseModel):
    allowed: bool
    risk_level: RiskLevel
    decision: Literal["approved", "rejected", "blocked", "cancelled"]
    reason: str
    permission_request: PermissionRequest | None = None
