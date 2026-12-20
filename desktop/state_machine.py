"""Thread-safe state machine for the Skydive ContentPilot AI floating desktop assistant."""

from dataclasses import dataclass, field
from enum import Enum
import threading
from typing import Any

from desktop.agent.schemas import AgentStateV2, PermissionRequest


class AssistantState(str, Enum):
    IDLE = "IDLE"
    LISTENING = "LISTENING"
    TRANSCRIBING = "TRANSCRIBING"
    PROCESSING = "PROCESSING"
    AWAITING_CONFIRMATION = "AWAITING_CONFIRMATION"
    WORKING = "WORKING"
    RESPONSE = "RESPONSE"
    ERROR = "ERROR"


@dataclass
class AssistantSnapshot:
    state: AssistantState = AssistantState.IDLE
    status_label: str = "Ready"
    bubble_text: str = ""
    transcript: str = ""
    task: dict[str, Any] | None = None
    error_message: str = ""
    backend_online: bool = False
    ollama_available: bool = False
    expanded: bool = False
    session_id: int = 0
    progress_steps: list[str] = field(default_factory=list)
    v2_state: AgentStateV2 = AgentStateV2.IDLE
    active_app: str = ""
    screen_observation_enabled: bool = False
    paused: bool = False
    timeline: list[str] = field(default_factory=list)
    pending_permission: PermissionRequest | None = None


class AssistantStateMachine:
    """Manages valid state transitions and prevents duplicate mic or task sessions."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._snapshot = AssistantSnapshot()

    @property
    def snapshot(self) -> AssistantSnapshot:
        with self._lock:
            return AssistantSnapshot(
                state=self._snapshot.state,
                status_label=self._snapshot.status_label,
                bubble_text=self._snapshot.bubble_text,
                transcript=self._snapshot.transcript,
                task=dict(self._snapshot.task) if self._snapshot.task else None,
                error_message=self._snapshot.error_message,
                backend_online=self._snapshot.backend_online,
                ollama_available=self._snapshot.ollama_available,
                expanded=self._snapshot.expanded,
                session_id=self._snapshot.session_id,
                progress_steps=list(self._snapshot.progress_steps),
                v2_state=self._snapshot.v2_state,
                active_app=self._snapshot.active_app,
                screen_observation_enabled=self._snapshot.screen_observation_enabled,
                paused=self._snapshot.paused,
                timeline=list(self._snapshot.timeline),
                pending_permission=self._snapshot.pending_permission,
            )

    def set_health(self, backend_online: bool, ollama_available: bool) -> AssistantSnapshot:
        with self._lock:
            self._snapshot.backend_online = backend_online
            self._snapshot.ollama_available = ollama_available
            return self._copy_locked()

    def set_expanded(self, expanded: bool) -> AssistantSnapshot:
        with self._lock:
            self._snapshot.expanded = expanded
            return self._copy_locked()

    def begin_listening(self) -> int | None:
        """Transitions to LISTENING and returns a new session_id, or None if busy."""
        with self._lock:
            if self._snapshot.state not in (
                AssistantState.IDLE,
                AssistantState.RESPONSE,
                AssistantState.ERROR,
            ):
                return None
            self._snapshot.session_id += 1
            self._snapshot.state = AssistantState.LISTENING
            self._snapshot.v2_state = AgentStateV2.LISTENING
            self._snapshot.status_label = "Listening..."
            self._snapshot.bubble_text = "Listening... Speak your content command."
            self._snapshot.transcript = ""
            self._snapshot.error_message = ""
            self._snapshot.pending_permission = None
            self._snapshot.expanded = True
            return self._snapshot.session_id

    def begin_transcribing(self, session_id: int) -> bool:
        with self._lock:
            if self._snapshot.session_id != session_id or self._snapshot.state != AssistantState.LISTENING:
                return False
            self._snapshot.state = AssistantState.TRANSCRIBING
            self._snapshot.status_label = "Transcribing"
            self._snapshot.bubble_text = "Converting speech to text locally..."
            return True

    def begin_processing_text(self, command_text: str) -> int | None:
        """Starts a text-command task directly from IDLE, RESPONSE, or ERROR."""
        cleaned = command_text.strip()
        if not cleaned:
            return None
        with self._lock:
            if self._snapshot.state in (
                AssistantState.LISTENING,
                AssistantState.TRANSCRIBING,
                AssistantState.PROCESSING,
                AssistantState.WORKING,
            ):
                return None
            self._snapshot.session_id += 1
            self._snapshot.state = AssistantState.PROCESSING
            self._snapshot.status_label = "Understanding Command"
            self._snapshot.transcript = cleaned
            self._snapshot.bubble_text = f"Understanding your request: {cleaned}"
            self._snapshot.error_message = ""
            self._snapshot.expanded = True
            return self._snapshot.session_id

    def set_processing_command(self, session_id: int, transcript: str) -> bool:
        with self._lock:
            if self._snapshot.session_id != session_id:
                return False
            self._snapshot.state = AssistantState.PROCESSING
            self._snapshot.status_label = "Understanding Command"
            self._snapshot.transcript = transcript
            self._snapshot.bubble_text = f"I heard: {transcript}\nUnderstanding your request..."
            return True

    def set_awaiting_confirmation(self, session_id: int, task: dict[str, Any]) -> bool:
        with self._lock:
            if self._snapshot.session_id != session_id:
                return False
            self._snapshot.state = AssistantState.AWAITING_CONFIRMATION
            self._snapshot.status_label = "Awaiting Intent Confirmation"
            self._snapshot.task = task
            niche = task.get("niche") or "Content"
            topic = task.get("selected_topic") or "Trending discovery"
            region = task.get("region") or "Global"
            spec = task.get("specification") or {}
            design_deliv = [
                d for d in (spec.get("deliverables") or [])
                if d in ("canva_design", "chatgpt_image", "html_css_design")
            ]
            designs_note = f" | Designs: {', '.join(design_deliv)}" if design_deliv else ""
            self._snapshot.bubble_text = (
                f"Your content task is ready for confirmation.\n"
                f"Niche: {niche} | Topic: {topic} | Region: {region}{designs_note}"
            )
            self._snapshot.expanded = True
            return True

    def begin_working(self, session_id: int) -> bool:
        with self._lock:
            if (
                self._snapshot.session_id != session_id
                or self._snapshot.state not in (AssistantState.AWAITING_CONFIRMATION, AssistantState.ERROR)
            ):
                return False
            self._snapshot.state = AssistantState.WORKING
            self._snapshot.status_label = "Researching"
            self._snapshot.bubble_text = "Confirmed! Running local trend research..."
            return True

    def set_response(self, session_id: int, message: str, task: dict[str, Any] | None = None) -> bool:
        with self._lock:
            if self._snapshot.session_id != session_id:
                return False
            self._snapshot.state = AssistantState.RESPONSE
            self._snapshot.status_label = "Ready"
            if task is not None:
                self._snapshot.task = task
            self._snapshot.bubble_text = message
            self._snapshot.expanded = True
            return True

    def set_error(self, session_id: int | None, message: str) -> AssistantSnapshot:
        with self._lock:
            if session_id is not None and self._snapshot.session_id != session_id:
                return self._copy_locked()
            self._snapshot.state = AssistantState.ERROR
            self._snapshot.status_label = "Failed"
            self._snapshot.error_message = message
            self._snapshot.bubble_text = message
            self._snapshot.expanded = True
            return self._copy_locked()

    def set_opening_dashboard(self) -> AssistantSnapshot:
        with self._lock:
            self._snapshot.status_label = "Opening Dashboard"
            return self._copy_locked()

    def sync_from_backend_task(
        self,
        task: dict[str, Any],
        events: list[dict[str, Any]] | None = None,
        expand: bool = True,
        quality_report: dict[str, Any] | None = None,
    ) -> AssistantSnapshot:
        """Synchronizes assistant state strictly from backend task & event truth."""
        with self._lock:
            self._snapshot.task = task
            t_id = str(task.get("id") or "")
            short_id = t_id[:8] if t_id else "unknown"
            proj_id = str(task.get("project_id") or "")
            t_status = task.get("status") or "waiting_for_user"
            stage = task.get("current_stage") or ""
            title = task.get("title") or task.get("niche") or "Task"
            err = task.get("error_summary") or ""

            spec = task.get("specification") or {}
            all_deliv = spec.get("deliverables") or []
            design_deliv = [d for d in all_deliv if d in ("canva_design", "chatgpt_image", "html_css_design")]
            designs_note = f" | Designs: {', '.join(design_deliv)}" if design_deliv else ""
            output_loc = (
                f"data/workspaces/projects/project_{proj_id}/tasks/task_{t_id}/04_Final_Report"
                if proj_id and t_id
                else "04_Final_Report"
            )
            self._snapshot.active_app = f"Task {short_id}: {title[:32]} [{stage or t_status}]"

            ev_list = events or []
            self._snapshot.progress_steps = [str(e.get("event_type", "")) for e in ev_list[-5:]]
            for ev in ev_list[-4:]:
                ev_type = str(ev.get("event_type") or "")
                ev_st = str(ev.get("status") or "")
                if ev_type:
                    self._append_timeline_locked(f"[A01-A08] {ev_type} ({ev_st})")

            if t_status == "failed":
                self._snapshot.state = AssistantState.ERROR
                self._snapshot.v2_state = AgentStateV2.FAILED
                self._snapshot.status_label = "Failed"
                stage_label = stage or "workflow"
                msg = f"Stage '{stage_label}' failed for '{title}': {err or 'Check backend logs and retry.'}"
                self._snapshot.error_message = msg
                self._snapshot.bubble_text = msg
            elif t_status == "completed":
                self._snapshot.state = AssistantState.RESPONSE
                self._snapshot.v2_state = AgentStateV2.COMPLETED
                self._snapshot.status_label = "Completed"
                self._snapshot.error_message = ""
                self._snapshot.bubble_text = (
                    f"Task '{title}' exported & completed!\n"
                    f"Output: {output_loc}{designs_note}"
                )
            elif t_status == "partially_completed" or (t_status == "waiting_for_user" and stage == "final_output"):
                self._snapshot.state = AssistantState.RESPONSE
                self._snapshot.v2_state = AgentStateV2.EXECUTING
                self._snapshot.status_label = "Preparing Designs"
                self._snapshot.error_message = ""
                missing = (quality_report or {}).get("missing_assets") or []
                missing_note = f"\nPending assets: {', '.join(missing)}" if missing else ""
                self._snapshot.bubble_text = (
                    f"Task '{title}' is in Design Studio.{designs_note}{missing_note}"
                )
            elif t_status == "waiting_for_user" and stage == "content_approval":
                self._snapshot.state = AssistantState.RESPONSE
                self._snapshot.v2_state = AgentStateV2.AWAITING_PERMISSION
                self._snapshot.status_label = "Awaiting Content Approval"
                self._snapshot.error_message = ""
                self._snapshot.bubble_text = (
                    f"Research & content ready for '{title}'. Please review and approve content in Dashboard.{designs_note}"
                )
            elif t_status == "waiting_for_user" and stage == "intent_confirmation":
                self._snapshot.state = AssistantState.AWAITING_CONFIRMATION
                self._snapshot.v2_state = AgentStateV2.AWAITING_PERMISSION
                self._snapshot.status_label = "Awaiting Intent Confirmation"
                self._snapshot.error_message = ""
                niche = task.get("niche") or "Content"
                topic = task.get("selected_topic") or "Trending discovery"
                region = task.get("region") or "Global"
                self._snapshot.bubble_text = (
                    f"Your content task is ready for confirmation.\n"
                    f"Niche: {niche} | Topic: {topic} | Region: {region}{designs_note}"
                )
            elif t_status == "running":
                self._snapshot.state = AssistantState.WORKING
                self._snapshot.v2_state = AgentStateV2.EXECUTING
                self._snapshot.error_message = ""
                if stage == "research":
                    self._snapshot.status_label = "Researching"
                    self._snapshot.bubble_text = f"Running A03 Research for '{title}'..."
                elif stage in ("content_generation", "design_prompts"):
                    self._snapshot.status_label = "Generating Content"
                    self._snapshot.bubble_text = f"Running A04/A05 Content & Design Prompts for '{title}'..."
                elif stage == "final_output":
                    self._snapshot.status_label = "Exporting"
                    self._snapshot.bubble_text = f"Running A08 Validation & Export for '{title}'..."
                else:
                    self._snapshot.status_label = "Preparing Designs"
                    self._snapshot.bubble_text = f"Preparing designs for '{title}'..."
            elif t_status == "queued":
                self._snapshot.state = AssistantState.PROCESSING
                self._snapshot.v2_state = AgentStateV2.PLANNING
                self._snapshot.status_label = "Understanding Command"
                self._snapshot.error_message = ""
                self._snapshot.bubble_text = f"Task '{title}' is queued and ready for research."
            else:
                self._snapshot.state = AssistantState.IDLE
                self._snapshot.v2_state = AgentStateV2.IDLE
                self._snapshot.status_label = "Ready"

            if expand:
                self._snapshot.expanded = True
            return self._copy_locked()

    @staticmethod
    def select_recoverable_task(tasks: list[dict[str, Any]]) -> dict[str, Any] | None:
        """Selects the latest active/recoverable task (never blindly picking a finished task over an active one)."""
        active_statuses = {"running", "waiting_for_user", "queued", "partially_completed", "failed"}
        for task in tasks:
            if task.get("status") in active_statuses:
                return task
        return None

    def cancel_or_stop(self) -> AssistantSnapshot:
        """Safely invalidates any active session and returns to IDLE."""
        with self._lock:
            self._snapshot.session_id += 1
            self._snapshot.state = AssistantState.IDLE
            self._snapshot.v2_state = AgentStateV2.CANCELLED
            self._snapshot.status_label = "Ready"
            self._snapshot.bubble_text = ""
            self._snapshot.error_message = ""
            self._snapshot.paused = False
            self._snapshot.pending_permission = None
            self._snapshot.expanded = False
            return self._copy_locked()

    def set_screen_observation_enabled(self, enabled: bool) -> AssistantSnapshot:
        with self._lock:
            self._snapshot.screen_observation_enabled = enabled
            self._append_timeline_locked(f"Screen observation {'enabled' if enabled else 'disabled'}")
            return self._copy_locked()

    def set_paused(self, paused: bool) -> AssistantSnapshot:
        with self._lock:
            self._snapshot.paused = paused
            self._snapshot.status_label = "Paused" if paused else self._snapshot.v2_state.value
            self._append_timeline_locked("Agent paused" if paused else "Agent resumed")
            return self._copy_locked()

    def set_pending_permission(self, req: PermissionRequest | None) -> AssistantSnapshot:
        with self._lock:
            self._snapshot.pending_permission = req
            if req is not None:
                self._snapshot.v2_state = AgentStateV2.AWAITING_PERMISSION
                self._snapshot.status_label = "Awaiting Permission"
                self._snapshot.bubble_text = req.summary
                self._snapshot.expanded = True
                self._append_timeline_locked(f"Permission requested: {req.action_type} ({req.risk_level})")
            return self._copy_locked()

    def set_v2_progress(
        self,
        v2_state: AgentStateV2,
        message: str,
        active_app: str | None = None,
    ) -> AssistantSnapshot:
        with self._lock:
            self._snapshot.v2_state = v2_state
            if active_app is not None:
                self._snapshot.active_app = active_app
            self._snapshot.bubble_text = message
            self._snapshot.expanded = v2_state != AgentStateV2.IDLE
            if v2_state == AgentStateV2.IDLE:
                self._snapshot.state = AssistantState.IDLE
                self._snapshot.status_label = "Ready"
            elif v2_state == AgentStateV2.LISTENING:
                self._snapshot.state = AssistantState.LISTENING
                self._snapshot.status_label = "Listening..."
            elif v2_state == AgentStateV2.UNDERSTANDING:
                self._snapshot.state = AssistantState.PROCESSING
                self._snapshot.status_label = "Understanding"
            elif v2_state == AgentStateV2.OBSERVING_SCREEN:
                self._snapshot.state = AssistantState.WORKING
                self._snapshot.status_label = "Observing Screen"
            elif v2_state == AgentStateV2.PLANNING:
                self._snapshot.state = AssistantState.PROCESSING
                self._snapshot.status_label = "Planning"
            elif v2_state == AgentStateV2.EXECUTING:
                self._snapshot.state = AssistantState.WORKING
                self._snapshot.status_label = "Executing"
            elif v2_state == AgentStateV2.AWAITING_PERMISSION:
                self._snapshot.state = AssistantState.AWAITING_CONFIRMATION
                self._snapshot.status_label = "Awaiting Permission"
            elif v2_state == AgentStateV2.VERIFYING:
                self._snapshot.state = AssistantState.WORKING
                self._snapshot.status_label = "Verifying"
            elif v2_state == AgentStateV2.COMPLETED:
                self._snapshot.state = AssistantState.RESPONSE
                self._snapshot.status_label = "Completed"
                self._snapshot.pending_permission = None
                self._snapshot.paused = False
            elif v2_state == AgentStateV2.FAILED:
                self._snapshot.state = AssistantState.ERROR
                self._snapshot.status_label = "Failed"
                self._snapshot.error_message = message
                self._snapshot.pending_permission = None
                self._snapshot.paused = False
            elif v2_state == AgentStateV2.CANCELLED:
                self._snapshot.state = AssistantState.IDLE
                self._snapshot.status_label = "Cancelled"
                self._snapshot.pending_permission = None
                self._snapshot.paused = False
            self._append_timeline_locked(f"[{v2_state.value}] {message}")
            return self._copy_locked()

    def _append_timeline_locked(self, entry: str) -> None:
        if not self._snapshot.timeline or self._snapshot.timeline[-1] != entry:
            self._snapshot.timeline.append(entry)
            if len(self._snapshot.timeline) > 12:
                self._snapshot.timeline = self._snapshot.timeline[-12:]

    @staticmethod
    def is_stop_command(transcript: str) -> bool:
        normalized = transcript.strip().lower().rstrip(".!?")
        return normalized in {"stop", "cancel", "abort", "stop listening"}

    def _copy_locked(self) -> AssistantSnapshot:
        return AssistantSnapshot(
            state=self._snapshot.state,
            status_label=self._snapshot.status_label,
            bubble_text=self._snapshot.bubble_text,
            transcript=self._snapshot.transcript,
            task=dict(self._snapshot.task) if self._snapshot.task else None,
            error_message=self._snapshot.error_message,
            backend_online=self._snapshot.backend_online,
            ollama_available=self._snapshot.ollama_available,
            expanded=self._snapshot.expanded,
            session_id=self._snapshot.session_id,
            progress_steps=list(self._snapshot.progress_steps),
            v2_state=self._snapshot.v2_state,
            active_app=self._snapshot.active_app,
            screen_observation_enabled=self._snapshot.screen_observation_enabled,
            paused=self._snapshot.paused,
            timeline=list(self._snapshot.timeline),
            pending_permission=self._snapshot.pending_permission,
        )
