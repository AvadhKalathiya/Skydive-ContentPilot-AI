"""Controlled DesktopAgentController implementing OBSERVE -> PLAN -> VALIDATE -> PERMISSION -> ACT -> VERIFY -> REPLAN."""

import re
import threading
from typing import Any, Callable

from pydantic import BaseModel, Field

from desktop.agent.action_engine import DesktopActionService
from desktop.agent.model_provider import (
    ModelCancelledError,
    ModelProvider,
    ModelResponseError,
    ModelUnavailableError,
    OllamaModelProvider,
    build_execution_plan,
)
from desktop.agent.permission_service import ActionPermissionService, PermissionCallback
from desktop.agent.schemas import ActionResult, AgentStateV2, ScreenObservation
from desktop.agent.screen_observation import ScreenObservationService
from desktop.assistant_client import AssistantBackendClient, BackendConnectionError

ProgressCallback = Callable[[AgentStateV2, str], None]

_CONTENT_INTENT_RE = re.compile(
    r"\b(linkedin|instagram|content\s+package|research|design\s+prompts|canva|chatgpt\s+image|html/css|trending\s+.*topics)\b",
    re.IGNORECASE,
)


class ControllerResult(BaseModel):
    state: AgentStateV2
    summary: str
    delegated_to_contentpilot: bool = False
    task: dict[str, Any] | None = None
    action_results: list[ActionResult] = Field(default_factory=list)
    replan_count: int = 0
    error: str | None = None


class DesktopAgentController:
    """Bounded, safety-gated autonomous desktop execution controller."""

    def __init__(
        self,
        model_provider: ModelProvider | None = None,
        screen_observer: ScreenObservationService | None = None,
        action_service: DesktopActionService | None = None,
        permission_service: ActionPermissionService | None = None,
        backend_client: AssistantBackendClient | None = None,
        max_actions: int = 8,
        max_plan_retries: int = 2,
        min_available_ram_mb: float = 1024.0,
    ) -> None:
        self.screen_observer = screen_observer or ScreenObservationService(enabled=False)
        self.permission_service = permission_service or ActionPermissionService()
        self.action_service = action_service or DesktopActionService(
            screen_observer=self.screen_observer,
            permission_service=self.permission_service,
        )
        self.model_provider = model_provider or OllamaModelProvider()
        self.backend_client = backend_client or AssistantBackendClient()
        self.max_actions = max_actions
        self.max_plan_retries = max_plan_retries
        self.min_available_ram_mb = min_available_ram_mb
        self._cancel_event = threading.Event()
        self._resume_event = threading.Event()
        self._resume_event.set()
        self._last_delegated_command: str = ""
        self._last_delegated_task: dict[str, Any] | None = None

    def pause(self) -> None:
        self._resume_event.clear()

    def resume(self) -> None:
        self._resume_event.set()

    @property
    def is_paused(self) -> bool:
        return not self._resume_event.is_set()

    def cancel(self) -> None:
        self._cancel_event.set()
        self._resume_event.set()
        self.model_provider.cancel()
        self.action_service.cancel()
        self.screen_observer.cancel()

    def run_instruction(
        self,
        instruction: str,
        permission_callback: PermissionCallback | None = None,
        progress_callback: ProgressCallback | None = None,
        require_vision: bool = False,
    ) -> ControllerResult:
        self._cancel_event.clear()
        self.model_provider.reset_cancel()
        self.action_service.reset_cancel()
        cleaned = instruction.strip()
        if not cleaned:
            return ControllerResult(state=AgentStateV2.FAILED, summary="Empty instruction.", error="Empty instruction.")

        def emit(state: AgentStateV2, msg: str) -> None:
            if progress_callback:
                progress_callback(state, msg)

        emit(AgentStateV2.UNDERSTANDING, f"Understanding command: {cleaned}")

        # 1. ContentPilot delegation check (never duplicates A01-A08)
        if _CONTENT_INTENT_RE.search(cleaned):
            return self._delegate_contentpilot(cleaned, emit)

        # 2. Memory & Model Preflight
        mem = self.model_provider.check_memory_preflight(min_available_mb=self.min_available_ram_mb)
        if not mem.ok:
            emit(AgentStateV2.FAILED, mem.reason)
            return ControllerResult(state=AgentStateV2.FAILED, summary=mem.reason, error=mem.reason)

        avail = self.model_provider.check_model_available(require_vision=require_vision)
        if not avail.available:
            emit(AgentStateV2.FAILED, avail.reason)
            return ControllerResult(state=AgentStateV2.FAILED, summary=avail.reason, error=avail.reason)

        results: list[ActionResult] = []
        replan_count = 0
        previous_error: str | None = None

        while replan_count <= self.max_plan_retries:
            if self._cancel_event.is_set():
                emit(AgentStateV2.CANCELLED, "Task cancelled by user.")
                return ControllerResult(
                    state=AgentStateV2.CANCELLED,
                    summary="Task cancelled before planning.",
                    action_results=results,
                    replan_count=replan_count,
                )

            # OBSERVE (only if authorized)
            observation: ScreenObservation | None = None
            if self.screen_observer.is_enabled:
                emit(AgentStateV2.OBSERVING_SCREEN, "Observing active window safely...")
                observation = self.screen_observer.observe(include_screenshot=False)

            # PLAN
            emit(AgentStateV2.PLANNING, "Planning next desktop steps...")
            try:
                planner_out = self.model_provider.generate_plan(
                    cleaned, observation=observation, previous_error=previous_error
                )
            except ModelCancelledError as exc:
                msg = str(exc)
                emit(AgentStateV2.CANCELLED, msg)
                return ControllerResult(
                    state=AgentStateV2.CANCELLED,
                    summary=msg,
                    action_results=results,
                    replan_count=replan_count,
                )
            except (ModelUnavailableError, ModelResponseError) as exc:
                msg = str(exc)
                emit(AgentStateV2.FAILED, msg)
                return ControllerResult(
                    state=AgentStateV2.FAILED,
                    summary=msg,
                    action_results=results,
                    replan_count=replan_count,
                    error=msg,
                )

            if planner_out.delegate_to_contentpilot:
                return self._delegate_contentpilot(cleaned, emit)

            # VALIDATE plan
            try:
                plan = build_execution_plan(cleaned, planner_out)
            except Exception as exc:
                msg = f"Invalid execution plan: {exc}"
                emit(AgentStateV2.FAILED, msg)
                return ControllerResult(
                    state=AgentStateV2.FAILED,
                    summary=msg,
                    action_results=results,
                    replan_count=replan_count,
                    error=msg,
                )

            if not plan.steps:
                emit(AgentStateV2.COMPLETED, planner_out.goal_summary or "No desktop actions needed.")
                return ControllerResult(
                    state=AgentStateV2.COMPLETED,
                    summary=planner_out.goal_summary or "Completed.",
                    action_results=results,
                    replan_count=replan_count,
                )

            # ACT + PERMISSION + VERIFY
            step_failed = False
            for step in plan.steps:
                while not self._resume_event.wait(0.05):
                    if self._cancel_event.is_set():
                        emit(AgentStateV2.CANCELLED, "Execution cancelled while paused.")
                        return ControllerResult(
                            state=AgentStateV2.CANCELLED,
                            summary="Cancelled while paused.",
                            action_results=results,
                            replan_count=replan_count,
                        )
                if self._cancel_event.is_set():
                    emit(AgentStateV2.CANCELLED, "Execution cancelled by user.")
                    return ControllerResult(
                        state=AgentStateV2.CANCELLED,
                        summary="Cancelled during execution.",
                        action_results=results,
                        replan_count=replan_count,
                    )

                if len(results) >= self.max_actions:
                    msg = f"Stopped safely after reaching maximum action limit ({self.max_actions})."
                    emit(AgentStateV2.FAILED, msg)
                    return ControllerResult(
                        state=AgentStateV2.FAILED,
                        summary=msg,
                        action_results=results,
                        replan_count=replan_count,
                        error=msg,
                    )

                # Attach previous observation for verification when screen observation is authorized
                if observation is not None and step.action_type in ("click", "double_click"):
                    step.metadata.setdefault("previous_observation", observation)
                    step.metadata.setdefault("verify_with_screen", True)

                emit(AgentStateV2.EXECUTING, f"{step.action_type}: {step.target}")
                res = self.action_service.execute(step, permission_callback=permission_callback)
                results.append(res)

                if res.result == "cancelled":
                    emit(AgentStateV2.CANCELLED, "Action cancelled by user.")
                    return ControllerResult(
                        state=AgentStateV2.CANCELLED,
                        summary="Action cancelled by user.",
                        action_results=results,
                        replan_count=replan_count,
                    )

                if res.result == "blocked":
                    emit(AgentStateV2.AWAITING_PERMISSION if "requires explicit" in (res.error or "").lower() else AgentStateV2.FAILED, res.error or "Action blocked.")
                    return ControllerResult(
                        state=AgentStateV2.FAILED,
                        summary=res.error or "Action blocked by permission policy.",
                        action_results=results,
                        replan_count=replan_count,
                        error=res.error,
                    )

                emit(AgentStateV2.VERIFYING, f"Verified {step.action_type} ({res.verification_status})")
                if res.result in ("failed", "uncertain") or res.verification_status == "failed":
                    previous_error = res.error or f"Verification failed for {step.action_type} on '{step.target}'"
                    step_failed = True
                    replan_count += 1
                    break

                if self.screen_observer.is_enabled:
                    observation = self.screen_observer.observe(include_screenshot=False)

            if not step_failed:
                emit(AgentStateV2.COMPLETED, f"Completed: {planner_out.goal_summary}")
                return ControllerResult(
                    state=AgentStateV2.COMPLETED,
                    summary=f"Completed {len(results)} verified step(s): {planner_out.goal_summary}",
                    action_results=results,
                    replan_count=replan_count,
                )

        msg = f"Stopped safely after {self.max_plan_retries} replan attempts: {previous_error}"
        emit(AgentStateV2.FAILED, msg)
        return ControllerResult(
            state=AgentStateV2.FAILED,
            summary=msg,
            action_results=results,
            replan_count=replan_count,
            error=previous_error,
        )

    def _delegate_contentpilot(self, instruction: str, emit: Callable[[AgentStateV2, str], None]) -> ControllerResult:
        normalized = " ".join(instruction.lower().split())
        if (
            self._last_delegated_task is not None
            and self._last_delegated_command == normalized
            and self._last_delegated_task.get("status") in ("waiting_for_user", "queued", "running")
        ):
            msg = f"Resuming existing ContentPilot task '{self._last_delegated_task.get('title', '')}'."
            emit(AgentStateV2.AWAITING_PERMISSION, msg)
            return ControllerResult(
                state=AgentStateV2.AWAITING_PERMISSION,
                summary=msg,
                delegated_to_contentpilot=True,
                task=self._last_delegated_task,
            )

        try:
            task = self.backend_client.create_task(instruction, input_mode="text")
            self._last_delegated_command = normalized
            self._last_delegated_task = task
            msg = f"ContentPilot task '{task.get('title', '')}' created and awaiting intent confirmation."
            emit(AgentStateV2.AWAITING_PERMISSION, msg)
            return ControllerResult(
                state=AgentStateV2.AWAITING_PERMISSION,
                summary=msg,
                delegated_to_contentpilot=True,
                task=task,
            )
        except BackendConnectionError as exc:
            msg = str(exc)
            emit(AgentStateV2.FAILED, msg)
            return ControllerResult(
                state=AgentStateV2.FAILED,
                summary=msg,
                delegated_to_contentpilot=True,
                error=msg,
            )
