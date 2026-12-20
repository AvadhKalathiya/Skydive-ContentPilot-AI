"""Floating always-on-top Windows 11 voice assistant for Skydive ContentPilot AI."""

import argparse
import ctypes
import math
import os
from pathlib import Path
import queue
import threading
import time
import tkinter as tk
from typing import Callable
import webbrowser

from desktop.agent.action_engine import DesktopActionService
from desktop.agent.controller import DesktopAgentController, _CONTENT_INTENT_RE
from desktop.agent.model_provider import OllamaModelProvider
from desktop.agent.permission_service import ActionPermissionService
from desktop.agent.schemas import AgentStateV2, PermissionRequest
from desktop.agent.screen_observation import ScreenObservationService
from desktop.assistant_client import AssistantBackendClient, BackendConnectionError, RequestCancelledError
from desktop.audio_recorder import AudioRecorderError, WindowsAudioRecorder
from desktop.logging_config import configure_desktop_logging
from desktop.startup_manager import WindowsStartupManager
from desktop.state_machine import AssistantSnapshot, AssistantState, AssistantStateMachine

logger = configure_desktop_logging()

CHROMA_KEY = "#010203"
BUBBLE_BG = "#0F172A"
BUBBLE_BORDER = "#1E293B"
PILL_BG = "#F8FAFC"
PILL_BORDER = "#CBD5E1"
TEXT_LIGHT = "#F8FAFC"
TEXT_MUTED = "#94A3B8"
TEXT_DARK = "#0F172A"
BLUE_CORE = "#2563EB"
BLUE_GLOW = "#38BDF8"
RED_ACCENT = "#EF4444"
GREEN_ACCENT = "#22C55E"


def _set_non_focus_window(hwnd: int) -> None:
    """Applies WS_EX_NOACTIVATE on Windows so clicks on the overlay avoid stealing focus."""
    if os.name != "nt" or not hwnd:
        return
    try:
        GWL_EXSTYLE = -20
        WS_EX_NOACTIVATE = 0x08000000
        WS_EX_TOOLWINDOW = 0x00000080
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
    except Exception:
        pass


class FloatingVoiceAssistant:
    """Tkinter always-on-top floating voice assistant wired to local FastAPI + faster-whisper + Ollama."""

    def __init__(
        self,
        api_base: str = "http://127.0.0.1:8000",
        dashboard_url: str = "http://127.0.0.1:3000/dashboard",
        start_minimized: bool = False,
        master: tk.Misc | None = None,
    ) -> None:
        self.project_root = Path(__file__).resolve().parent.parent
        self.client = AssistantBackendClient(api_base=api_base, dashboard_url=dashboard_url)
        self.recorder = WindowsAudioRecorder()
        self.startup_mgr = WindowsStartupManager(self.project_root)
        self.screen_observer = ScreenObservationService(enabled=False)
        self.permission_service = ActionPermissionService()
        self.action_service = DesktopActionService(
            screen_observer=self.screen_observer,
            permission_service=self.permission_service,
        )
        self.model_provider = OllamaModelProvider()
        self.agent_controller = DesktopAgentController(
            model_provider=self.model_provider,
            screen_observer=self.screen_observer,
            action_service=self.action_service,
            permission_service=self.permission_service,
            backend_client=self.client,
        )
        self.sm = AssistantStateMachine()
        self._perm_lock = threading.Lock()
        self._perm_event = threading.Event()
        self._perm_choice: str = "reject"
        self._poll_in_flight = threading.Event()
        self._health_in_flight = threading.Event()
        self._ui_queue: queue.Queue[Callable[[], None]] = queue.Queue()
        self._closing = False
        self._anim_phase = 0.0
        self._state_started_at = time.monotonic()
        self._last_state: AssistantState | None = None
        self._drag_origin: tuple[int, int] | None = None
        self._minimized = start_minimized

        self.root: tk.Tk | tk.Toplevel = tk.Toplevel(master) if master is not None else tk.Tk()
        self.root.title("Skydive ContentPilot Assistant")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=CHROMA_KEY)
        if os.name == "nt":
            self.root.attributes("-transparentcolor", CHROMA_KEY)

        screen_w = self.root.winfo_screenwidth()
        init_x = max(20, (screen_w - 380) // 2)
        self.root.geometry(f"+{init_x}+28")
        self.root.update_idletasks()
        _set_non_focus_window(self.root.winfo_id())

        self._build_ui()
        self._render_snapshot(self.sm.snapshot)
        self._schedule_health_poll()
        self._restore_active_task_async()
        self._schedule_task_poll()
        self.root.after(50, self._drain_ui_queue)
        self.root.after(60, self._animate_loop)

    def _build_ui(self) -> None:
        self.container = tk.Frame(self.root, bg=CHROMA_KEY)
        self.container.pack(padx=6, pady=6)

        # 1. Glowing AI Orb Canvas
        self.orb_canvas = tk.Canvas(
            self.container,
            width=74,
            height=74,
            bg=CHROMA_KEY,
            highlightthickness=0,
            cursor="hand2",
            takefocus=0,
        )
        self.orb_canvas.pack(pady=(0, 4))
        self.orb_canvas.bind("<ButtonPress-1>", self._on_orb_press)
        self.orb_canvas.bind("<B1-Motion>", self._on_drag_motion)
        self.orb_canvas.bind("<ButtonRelease-1>", self._on_orb_release)

        # 2. Compact Rounded Status Pill
        self.pill_frame = tk.Frame(
            self.container,
            bg=PILL_BG,
            highlightbackground=PILL_BORDER,
            highlightthickness=1,
            padx=10,
            pady=4,
        )
        self.pill_frame.pack()
        self.pill_frame.bind("<ButtonPress-1>", self._on_drag_start)
        self.pill_frame.bind("<B1-Motion>", self._on_drag_motion)

        self.health_dot = tk.Canvas(
            self.pill_frame, width=10, height=10, bg=PILL_BG, highlightthickness=0, takefocus=0
        )
        self.health_dot.pack(side=tk.LEFT, padx=(0, 6))
        self._dot_id = self.health_dot.create_oval(1, 1, 9, 9, fill=TEXT_MUTED, outline="")

        self.status_var = tk.StringVar(value="Ready")
        self.status_lbl = tk.Label(
            self.pill_frame,
            textvariable=self.status_var,
            bg=PILL_BG,
            fg=TEXT_DARK,
            font=("Segoe UI Semibold", 9),
            cursor="fleur",
        )
        self.status_lbl.pack(side=tk.LEFT)
        self.status_lbl.bind("<ButtonPress-1>", self._on_drag_start)
        self.status_lbl.bind("<B1-Motion>", self._on_drag_motion)

        self.wave_canvas = tk.Canvas(
            self.pill_frame, width=28, height=14, bg=PILL_BG, highlightthickness=0, takefocus=0
        )
        self._wave_bars = [
            self.wave_canvas.create_rectangle(2 + i * 6, 5, 5 + i * 6, 10, fill=BLUE_CORE, outline="")
            for i in range(4)
        ]

        self.stop_btn = tk.Button(
            self.pill_frame,
            text="■",
            command=self._handle_stop_click,
            bg=TEXT_DARK,
            fg=TEXT_LIGHT,
            activebackground=RED_ACCENT,
            activeforeground=TEXT_LIGHT,
            relief=tk.FLAT,
            font=("Segoe UI", 7),
            width=2,
            cursor="hand2",
            takefocus=0,
        )

        self.pause_btn = tk.Button(
            self.pill_frame,
            text="❚❚",
            command=self._toggle_pause,
            bg="#334155",
            fg=TEXT_LIGHT,
            relief=tk.FLAT,
            font=("Segoe UI", 7),
            padx=4,
            cursor="hand2",
            takefocus=0,
        )

        self.expand_btn = tk.Button(
            self.pill_frame,
            text="▾",
            command=self._toggle_expand,
            bg=PILL_BG,
            fg=TEXT_DARK,
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            padx=4,
            cursor="hand2",
            takefocus=0,
        )
        self.expand_btn.pack(side=tk.LEFT, padx=(4, 0))

        self.min_btn = tk.Button(
            self.pill_frame,
            text="—",
            command=self._toggle_minimize,
            bg=PILL_BG,
            fg=TEXT_MUTED,
            relief=tk.FLAT,
            font=("Segoe UI", 8),
            padx=3,
            cursor="hand2",
            takefocus=0,
        )
        self.min_btn.pack(side=tk.LEFT)

        self.menu_btn = tk.Button(
            self.pill_frame,
            text="⋮",
            command=self._show_context_menu,
            bg=PILL_BG,
            fg=TEXT_MUTED,
            relief=tk.FLAT,
            font=("Segoe UI Bold", 9),
            padx=3,
            cursor="hand2",
            takefocus=0,
        )
        self.menu_btn.pack(side=tk.LEFT)

        # 3. Dark Floating Speech / Feedback Bubble
        self.bubble_frame = tk.Frame(
            self.container,
            bg=BUBBLE_BG,
            highlightbackground=BUBBLE_BORDER,
            highlightthickness=1,
            padx=16,
            pady=12,
        )

        self.header_row = tk.Frame(self.bubble_frame, bg=BUBBLE_BG)
        self.header_row.pack(fill=tk.X, pady=(0, 6))

        self.context_label = tk.Label(
            self.header_row,
            text="Skydive AI",
            bg=BUBBLE_BG,
            fg=TEXT_MUTED,
            font=("Segoe UI", 8),
            anchor=tk.W,
        )
        self.context_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.screen_obs_btn = tk.Button(
            self.header_row,
            text="Screen: OFF",
            command=self._toggle_screen_observation,
            bg="#1E293B",
            fg=TEXT_MUTED,
            relief=tk.FLAT,
            font=("Segoe UI Semibold", 7),
            padx=7,
            pady=2,
            cursor="hand2",
            takefocus=0,
        )
        self.screen_obs_btn.pack(side=tk.RIGHT)

        self.bubble_label = tk.Label(
            self.bubble_frame,
            text="",
            bg=BUBBLE_BG,
            fg=TEXT_LIGHT,
            font=("Segoe UI", 10),
            wraplength=330,
            justify=tk.LEFT,
        )
        self.bubble_label.pack(fill=tk.X)

        self.timeline_label = tk.Label(
            self.bubble_frame,
            text="",
            bg="#0B1220",
            fg=TEXT_MUTED,
            font=("Consolas", 8),
            wraplength=325,
            justify=tk.LEFT,
            padx=8,
            pady=5,
        )

        self.actions_frame = tk.Frame(self.bubble_frame, bg=BUBBLE_BG)
        self.actions_frame.pack(fill=tk.X, pady=(10, 0))

        self.text_frame = tk.Frame(self.bubble_frame, bg=BUBBLE_BG)
        self.text_entry = tk.Text(
            self.text_frame,
            height=2,
            bg="#1E293B",
            fg=TEXT_LIGHT,
            insertbackground=TEXT_LIGHT,
            relief=tk.FLAT,
            font=("Segoe UI", 9),
            wrap=tk.WORD,
            padx=6,
            pady=4,
        )
        self.text_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 6))
        self.text_entry.bind("<Return>", self._on_text_return)
        self.text_entry.bind("<Shift-Return>", lambda _e: None)

        self.send_text_btn = tk.Button(
            self.text_frame,
            text="Send",
            command=self._submit_text_command,
            bg=BLUE_CORE,
            fg=TEXT_LIGHT,
            relief=tk.FLAT,
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=4,
            cursor="hand2",
        )
        self.send_text_btn.pack(side=tk.RIGHT)

        # Context menu
        self.context_menu = tk.Menu(self.root, tearoff=0)
        self.startup_var = tk.BooleanVar(value=self.startup_mgr.is_enabled())
        self.context_menu.add_command(label="Open Dashboard", command=lambda: self._open_dashboard())
        self.context_menu.add_checkbutton(
            label="Launch on Windows Startup (Optional)",
            variable=self.startup_var,
            command=self._toggle_startup,
        )
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Close Assistant", command=self.close)

    # --- Thread-safe UI Queue ---
    def _post_ui(self, fn: Callable[[], None]) -> None:
        if not self._closing:
            self._ui_queue.put(fn)

    def _drain_ui_queue(self) -> None:
        while not self._ui_queue.empty():
            try:
                fn = self._ui_queue.get_nowait()
                fn()
            except Exception as exc:
                logger.exception("UI queue callback failed: %s", exc)
        if not self._closing:
            self.root.after(50, self._drain_ui_queue)

    # --- Drag & Window Controls ---
    def _on_drag_start(self, event: tk.Event) -> None:
        self._drag_origin = (event.x_root - self.root.winfo_x(), event.y_root - self.root.winfo_y())

    def _on_orb_press(self, event: tk.Event) -> None:
        self._orb_press_pos = (event.x_root, event.y_root)
        self._on_drag_start(event)

    def _on_drag_motion(self, event: tk.Event) -> None:
        if not self._drag_origin:
            return
        nx = event.x_root - self._drag_origin[0]
        ny = event.y_root - self._drag_origin[1]
        self.root.geometry(f"+{nx}+{ny}")

    def _on_orb_release(self, event: tk.Event) -> None:
        px, py = getattr(self, "_orb_press_pos", (event.x_root, event.y_root))
        if abs(event.x_root - px) < 5 and abs(event.y_root - py) < 5:
            self._on_orb_click()

    def _toggle_minimize(self) -> None:
        self._minimized = not self._minimized
        if self._minimized:
            self.pill_frame.pack_forget()
            self.bubble_frame.pack_forget()
        else:
            self.pill_frame.pack()
            self._render_snapshot(self.sm.snapshot)

    def _toggle_expand(self) -> None:
        snap = self.sm.snapshot
        updated = self.sm.set_expanded(not snap.expanded)
        self._render_snapshot(updated)

    def _show_context_menu(self) -> None:
        self.startup_var.set(self.startup_mgr.is_enabled())
        x = self.menu_btn.winfo_rootx()
        y = self.menu_btn.winfo_rooty() + self.menu_btn.winfo_height()
        self.context_menu.tk_popup(x, y)

    def _toggle_startup(self) -> None:
        if self.startup_var.get():
            self.startup_mgr.enable(start_minimized=True)
        else:
            self.startup_mgr.disable()

    def build_dashboard_url(self, path: str = "/dashboard", task_id: str | None = None) -> str:
        base = self.client.dashboard_url.split("/dashboard")[0].rstrip("/")
        if task_id:
            return f"{base}{path}?taskId={task_id}"
        return f"{base}{path}"

    def _open_dashboard(self, path: str = "/dashboard", require_task: bool = False) -> None:
        snap = self.sm.snapshot
        task_id = snap.task.get("id") if snap.task else None
        if require_task and not task_id:
            self._render_snapshot(
                self.sm.set_error(None, "No active task ID available to open in Dashboard.")
            )
            return
        url = self.build_dashboard_url(path, task_id=task_id)
        try:
            opened = webbrowser.open_new_tab(url)
            if opened is False:
                raise RuntimeError("Default browser refused to open a new tab.")
            self._render_snapshot(self.sm.set_opening_dashboard())
        except Exception as exc:
            self._render_snapshot(
                self.sm.set_error(None, f"Could not open browser tab ({exc}). URL: {url}")
            )

    def _open_content_review(self) -> None:
        self._open_dashboard("/content-studio", require_task=True)

    def _on_text_return(self, event: tk.Event) -> str | None:
        if getattr(event, "state", 0) & 0x0001:  # Shift held -> newline
            return None
        self._submit_text_command()
        return "break"

    # --- Voice & Workflow Actions ---
    def _on_orb_click(self) -> None:
        if self._minimized:
            self._toggle_minimize()
            return
        snap = self.sm.snapshot
        if snap.state == AssistantState.LISTENING:
            self._stop_and_transcribe(snap.session_id)
        elif snap.state in (AssistantState.IDLE, AssistantState.RESPONSE, AssistantState.ERROR):
            self._start_listening()

    def _toggle_screen_observation(self) -> None:
        if self.screen_observer.is_enabled:
            self.screen_observer.revoke()
            updated = self.sm.set_screen_observation_enabled(False)
        else:
            self.screen_observer.authorize()
            updated = self.sm.set_screen_observation_enabled(True)
        self._render_snapshot(updated)

    def _toggle_pause(self) -> None:
        if self.agent_controller.is_paused:
            self.agent_controller.resume()
            updated = self.sm.set_paused(False)
        else:
            self.agent_controller.pause()
            updated = self.sm.set_paused(True)
        self._render_snapshot(updated)

    def _resolve_permission(self, choice: str) -> None:
        with self._perm_lock:
            self._perm_choice = choice
            self._perm_event.set()
        self.sm.set_pending_permission(None)

    def _request_permission_from_ui(self, req: PermissionRequest) -> str:
        with self._perm_lock:
            self._perm_event.clear()
            self._perm_choice = "reject"
        self._post_ui(lambda r=req: self._render_snapshot(self.sm.set_pending_permission(r)))
        # Wait on event without blocking Tkinter UI thread
        while not self._perm_event.wait(0.1):
            if self._closing:
                return "cancel_task"
        with self._perm_lock:
            return self._perm_choice

    def _on_agent_progress(self, state: AgentStateV2, message: str) -> None:
        active_app = ""
        if self.screen_observer.is_enabled and state == AgentStateV2.OBSERVING_SCREEN:
            try:
                from desktop.agent.screen_observation import get_foreground_window_info

                fg = get_foreground_window_info()
                if fg.title:
                    active_app = f"{fg.process_name or 'App'}: {fg.title[:45]}"
            except Exception:
                pass
        updated = self.sm.set_v2_progress(state, message, active_app=active_app or None)
        self._post_ui(lambda u=updated: self._render_snapshot(u))

    def _handle_stop_click(self) -> None:
        snap = self.sm.snapshot
        if snap.state == AssistantState.LISTENING:
            self._stop_and_transcribe(snap.session_id)
        else:
            self.recorder.cancel()
            self.client.cancel_active_request()
            self.agent_controller.cancel()
            self._resolve_permission("cancel_task")
            updated = self.sm.cancel_or_stop()
            self._render_snapshot(updated)

    def _start_listening(self) -> None:
        session_id = self.sm.begin_listening()
        if session_id is None:
            return
        self._render_snapshot(self.sm.snapshot)

        def worker() -> None:
            try:
                self.recorder.start()
            except AudioRecorderError as exc:
                msg = str(exc)
                self._post_ui(lambda m=msg: self._render_snapshot(self.sm.set_error(session_id, m)))

        threading.Thread(target=worker, daemon=True).start()

    def _stop_and_transcribe(self, session_id: int) -> None:
        if not self.sm.begin_transcribing(session_id):
            return
        self._render_snapshot(self.sm.snapshot)

        def worker() -> None:
            try:
                wav_bytes, _dur = self.recorder.stop()
                res = self.client.transcribe_audio(wav_bytes, "recording.wav", "en")
                transcript = (res.get("transcript") or "").strip()
                if not transcript:
                    msg = res.get("warning") or "No speech detected. Retry or type your command below."
                    self._post_ui(lambda m=msg: self._render_snapshot(self.sm.set_error(session_id, m)))
                    return
                if self.sm.is_stop_command(transcript):
                    self._post_ui(lambda: self._render_snapshot(self.sm.cancel_or_stop()))
                    return

                self.sm.set_processing_command(session_id, transcript)
                self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))

                if _CONTENT_INTENT_RE.search(transcript):
                    task = self.client.create_task(transcript, input_mode="voice")
                    self.sm.set_awaiting_confirmation(session_id, task)
                    self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))
                else:
                    self._run_agent_instruction_sync(transcript, session_id)
            except RequestCancelledError:
                self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))
            except (AudioRecorderError, BackendConnectionError) as exc:
                msg = str(exc)
                self._post_ui(lambda m=msg: self._render_snapshot(self.sm.set_error(session_id, m)))
            except Exception as exc:
                msg = f"Voice pipeline error: {exc}"
                self._post_ui(lambda m=msg: self._render_snapshot(self.sm.set_error(session_id, m)))

        threading.Thread(target=worker, daemon=True).start()

    def _submit_text_command(self) -> None:
        text = self.text_entry.get("1.0", tk.END).strip()
        if not text:
            return
        if self.sm.is_stop_command(text):
            self.text_entry.delete("1.0", tk.END)
            self._handle_stop_click()
            return
        session_id = self.sm.begin_processing_text(text)
        if session_id is None:
            return
        self.text_entry.delete("1.0", tk.END)
        self._render_snapshot(self.sm.snapshot)

        def worker() -> None:
            try:
                if _CONTENT_INTENT_RE.search(text):
                    task = self.client.create_task(text, input_mode="text")
                    self.sm.set_awaiting_confirmation(session_id, task)
                    self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))
                else:
                    self._run_agent_instruction_sync(text, session_id)
            except RequestCancelledError:
                self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))
            except BackendConnectionError as exc:
                msg = str(exc)
                self._post_ui(lambda m=msg: self._render_snapshot(self.sm.set_error(session_id, m)))

        threading.Thread(target=worker, daemon=True).start()

    def _run_agent_instruction_sync(self, instruction: str, session_id: int) -> None:
        res = self.agent_controller.run_instruction(
            instruction,
            permission_callback=self._request_permission_from_ui,
            progress_callback=self._on_agent_progress,
        )
        if self.sm.snapshot.session_id != session_id:
            return
        if res.delegated_to_contentpilot and res.task is not None:
            self.sm.set_awaiting_confirmation(session_id, res.task)
            self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))
            return
        updated = self.sm.set_v2_progress(res.state, res.summary)
        self._post_ui(lambda u=updated: self._render_snapshot(u))

    def _confirm_and_run(self) -> None:
        snap = self.sm.snapshot
        if not snap.task or not self.sm.begin_working(snap.session_id):
            return
        session_id = snap.session_id
        task_snapshot = snap.task
        self._render_snapshot(self.sm.snapshot)

        def worker() -> None:
            try:
                confirmed = self.client.confirm_intent(task_snapshot)
                run_res = self.client.run_research(confirmed["id"])
                fresh_task = self.client.get_task(confirmed["id"])
                events = self.client.get_task_events(confirmed["id"])
                if self.sm.snapshot.session_id != session_id:
                    return
                if run_res.get("status") == "failed" and fresh_task.get("status") != "failed":
                    fresh_task["status"] = "failed"
                    fresh_task["error_summary"] = "; ".join(run_res.get("errors") or [])
                updated = self.sm.sync_from_backend_task(fresh_task, events, expand=True)
                self._post_ui(lambda u=updated: self._render_snapshot(u))
            except RequestCancelledError:
                self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))
            except BackendConnectionError as exc:
                msg = str(exc)
                self._post_ui(lambda m=msg: self._render_snapshot(self.sm.set_error(session_id, m)))

        threading.Thread(target=worker, daemon=True).start()

    def _run_export_for_active_task(self) -> None:
        snap = self.sm.snapshot
        task_id = snap.task.get("id") if snap.task else None
        if not task_id:
            self._render_snapshot(self.sm.set_error(None, "No active task ID available to export."))
            return
        updated_prog = self.sm.set_v2_progress(AgentStateV2.EXECUTING, "Running A08 validation & export...")
        self._render_snapshot(updated_prog)
        session_id = updated_prog.session_id

        def worker() -> None:
            try:
                self.client.export_task(task_id)
                fresh = self.client.get_task(task_id)
                events = self.client.get_task_events(task_id)
                qr = self.client.get_quality_report(task_id)
                if self.sm.snapshot.session_id != session_id:
                    return
                updated = self.sm.sync_from_backend_task(fresh, events, expand=True, quality_report=qr)
                self._post_ui(lambda u=updated: self._render_snapshot(u))
            except RequestCancelledError:
                self._post_ui(lambda: self._render_snapshot(self.sm.snapshot))
            except BackendConnectionError as exc:
                msg = str(exc)
                self._post_ui(lambda m=msg: self._render_snapshot(self.sm.set_error(session_id, m)))

        threading.Thread(target=worker, daemon=True).start()

    # --- Startup Restore & Background Polling ---
    def _restore_active_task_async(self) -> None:
        def worker() -> None:
            try:
                tasks = self.client.list_tasks(limit=20)
                recoverable = self.sm.select_recoverable_task(tasks)
                if recoverable and self.sm.snapshot.state == AssistantState.IDLE:
                    events = self.client.get_task_events(recoverable["id"])
                    qr = self.client.get_quality_report(recoverable["id"])
                    updated = self.sm.sync_from_backend_task(recoverable, events, expand=False, quality_report=qr)
                    self._post_ui(lambda u=updated: self._render_snapshot(u))
            except BackendConnectionError:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def _schedule_task_poll(self) -> None:
        if self._closing:
            return
        try:
            self.root.after(2500, self._schedule_task_poll)
        except RuntimeError:
            return

        snap = self.sm.snapshot
        task_id = snap.task.get("id") if snap.task else None
        task_status = snap.task.get("status") if snap.task else None
        if (
            not task_id
            or task_status in ("completed", "failed")
            or self._poll_in_flight.is_set()
            or self.agent_controller.is_paused
            or snap.state in (AssistantState.LISTENING, AssistantState.TRANSCRIBING, AssistantState.PROCESSING)
        ):
            return

        self._poll_in_flight.set()

        def worker() -> None:
            try:
                fresh = self.client.get_task(task_id)
                events = self.client.get_task_events(task_id)
                qr = (
                    self.client.get_quality_report(task_id)
                    if fresh.get("status") in ("partially_completed", "completed")
                    or fresh.get("current_stage") == "final_output"
                    else None
                )
                if (
                    fresh.get("status") != snap.task.get("status")
                    or fresh.get("current_stage") != snap.task.get("current_stage")
                    or fresh.get("error_summary") != snap.task.get("error_summary")
                ):
                    updated = self.sm.sync_from_backend_task(fresh, events, expand=snap.expanded, quality_report=qr)
                    self._post_ui(lambda u=updated: self._render_snapshot(u))
            except BackendConnectionError:
                pass
            finally:
                self._poll_in_flight.clear()

        threading.Thread(target=worker, daemon=True).start()

    # --- Health Poll ---
    def _schedule_health_poll(self) -> None:
        if self._closing:
            return
        try:
            self.root.after(15000, self._schedule_health_poll)
        except RuntimeError:
            return

        if self._health_in_flight.is_set():
            return
        self._health_in_flight.set()

        def worker() -> None:
            try:
                health = self.client.check_health()
                snap = self.sm.set_health(True, bool(health.get("ollama_available")))
            except BackendConnectionError:
                snap = self.sm.set_health(False, False)
            finally:
                self._health_in_flight.clear()
            self._post_ui(lambda s=snap: self._update_health_dot(s))

        threading.Thread(target=worker, daemon=True).start()

    def _update_health_dot(self, snap: AssistantSnapshot) -> None:
        color = GREEN_ACCENT if snap.backend_online else RED_ACCENT
        self.health_dot.itemconfig(self._dot_id, fill=color)

    # --- Rendering & Animation ---
    def _render_snapshot(self, snap: AssistantSnapshot) -> None:
        if snap.state != self._last_state:
            self._last_state = snap.state
            self._state_started_at = time.monotonic()
        self.status_var.set(snap.status_label)
        self._update_health_dot(snap)

        if snap.state == AssistantState.LISTENING:
            self.wave_canvas.pack(side=tk.LEFT, padx=(6, 0))
            self.pause_btn.pack_forget()
            self.stop_btn.pack(side=tk.LEFT, padx=(6, 0))
        elif snap.state in (AssistantState.TRANSCRIBING, AssistantState.PROCESSING, AssistantState.WORKING):
            self.wave_canvas.pack_forget()
            self.pause_btn.config(text="▶" if snap.paused else "❚❚")
            self.pause_btn.pack(side=tk.LEFT, padx=(6, 0))
            self.stop_btn.pack(side=tk.LEFT, padx=(4, 0))
        else:
            self.wave_canvas.pack_forget()
            self.pause_btn.pack_forget()
            self.stop_btn.pack_forget()

        for child in self.actions_frame.winfo_children():
            child.destroy()

        self.screen_obs_btn.config(
            text="Screen: ON" if snap.screen_observation_enabled else "Screen: OFF",
            bg="#0EA5E9" if snap.screen_observation_enabled else "#1E293B",
            fg=TEXT_LIGHT if snap.screen_observation_enabled else TEXT_MUTED,
        )

        if self._minimized or not snap.expanded:
            self.bubble_frame.pack_forget()
            return

        self.bubble_frame.pack(pady=(6, 0))
        ctx_text = snap.active_app or (f"Task: {snap.task.get('title')}" if snap.task else "Skydive Autonomous Agent V2")
        self.context_label.config(text=ctx_text)

        display_text = snap.bubble_text or "Click the orb to speak, or type a command below."
        self.bubble_label.config(
            text=display_text,
            fg="#FCA5A5" if snap.state == AssistantState.ERROR else TEXT_LIGHT,
        )

        if snap.timeline:
            self.timeline_label.config(text="\n".join(snap.timeline[-4:]))
            self.timeline_label.pack(fill=tk.X, pady=(6, 0))
        else:
            self.timeline_label.pack_forget()

        show_text_box = snap.state in (AssistantState.IDLE, AssistantState.ERROR, AssistantState.RESPONSE)
        if show_text_box:
            self.text_frame.pack(fill=tk.X, pady=(8, 0))
            self.text_entry.config(state=tk.NORMAL)
            self.send_text_btn.config(state=tk.NORMAL)
        else:
            self.text_frame.pack_forget()
            self.text_entry.config(state=tk.DISABLED)
            self.send_text_btn.config(state=tk.DISABLED)

        if snap.pending_permission is not None:
            self._add_action_btn("Approve Once", lambda: self._resolve_permission("approve_once"), primary=True)
            self._add_action_btn("Reject", lambda: self._resolve_permission("reject"))
            self._add_action_btn("Cancel Task", lambda: self._resolve_permission("cancel_task"))
        elif snap.state == AssistantState.AWAITING_CONFIRMATION:
            self._add_action_btn("Confirm & Run Research", self._confirm_and_run, primary=True)
            self._add_action_btn("Open Dashboard", lambda: self._open_dashboard("/dashboard"))
            self._add_action_btn("Cancel", self._handle_stop_click)
        elif snap.state == AssistantState.RESPONSE:
            t_stage = (snap.task or {}).get("current_stage")
            t_status = (snap.task or {}).get("status")
            if t_stage == "content_approval":
                self._add_action_btn("Review & Approve in Dashboard", self._open_content_review, primary=True)
            elif t_status == "partially_completed" or (t_stage == "final_output" and t_status != "completed"):
                self._add_action_btn("Open Design Studio", lambda: self._open_dashboard("/design-studio", require_task=True), primary=True)
                self._add_action_btn("Run Export", self._run_export_for_active_task)
            elif t_status == "completed":
                self._add_action_btn("Open Design Studio", lambda: self._open_dashboard("/design-studio", require_task=True), primary=True)
                self._add_action_btn("View History", lambda: self._open_dashboard("/history"))
            else:
                self._add_action_btn("Open Dashboard", lambda: self._open_dashboard("/dashboard"))
            self._add_action_btn("New Voice", self._start_listening)
        elif snap.state == AssistantState.ERROR:
            err_lower = (snap.error_message or "").lower()
            is_audio_err = any(k in err_lower for k in ("microphone", "recorded audio", "speech", "mci"))
            if not is_audio_err and snap.task and snap.task.get("status") == "failed" and snap.task.get("intent_confirmed"):
                self._add_action_btn("Retry Failed Stage", self._confirm_and_run, primary=True)
                self._add_action_btn("Open Research", lambda: self._open_dashboard("/research", require_task=True))
            else:
                self._add_action_btn("Retry Mic", self._start_listening, primary=True)
                self._add_action_btn("Open Dashboard", lambda: self._open_dashboard("/dashboard"))
        elif snap.state == AssistantState.IDLE:
            self._add_action_btn("Start Voice", self._start_listening, primary=True)
            self._add_action_btn("Open Dashboard", lambda: self._open_dashboard("/dashboard"))

    def _add_action_btn(self, text: str, command: Callable[[], None], primary: bool = False) -> None:
        btn = tk.Button(
            self.actions_frame,
            text=text,
            command=command,
            bg=BLUE_CORE if primary else "#1E293B",
            fg=TEXT_LIGHT,
            activebackground=BLUE_GLOW if primary else "#334155",
            activeforeground=TEXT_LIGHT,
            relief=tk.FLAT,
            font=("Segoe UI Semibold", 8),
            padx=10,
            pady=4,
            cursor="hand2",
            takefocus=0,
        )
        btn.pack(side=tk.LEFT, padx=(0, 6))

    def _animate_loop(self) -> None:
        if self._closing:
            return
        self._anim_phase += 0.22
        snap = self.sm.snapshot
        self.orb_canvas.delete("all")

        pulse = (math.sin(self._anim_phase) + 1.0) * 0.5
        if snap.state == AssistantState.LISTENING:
            outer_r = 28 + pulse * 6
            ring_color = "#38BDF8"
            core_color = "#2563EB"
            for i, bar_id in enumerate(self._wave_bars):
                h = 3 + int(abs(math.sin(self._anim_phase * 1.6 + i * 0.9)) * 9)
                self.wave_canvas.coords(bar_id, 2 + i * 6, 12 - h, 5 + i * 6, 12)
        elif snap.state in (AssistantState.TRANSCRIBING, AssistantState.PROCESSING, AssistantState.WORKING):
            outer_r = 26 + pulse * 7
            ring_color = "#60A5FA"
            core_color = "#1D4ED8"
            elapsed = int(time.monotonic() - self._state_started_at)
            if snap.bubble_text and not self._minimized and snap.expanded:
                self.bubble_label.config(text=f"{snap.bubble_text} ({elapsed}s)")
        elif snap.state == AssistantState.ERROR:
            outer_r = 25
            ring_color = "#FCA5A5"
            core_color = RED_ACCENT
        else:
            outer_r = 24 + pulse * 2
            ring_color = "#93C5FD"
            core_color = BLUE_CORE

        cx, cy = 37, 37
        self.orb_canvas.create_oval(cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r, fill=ring_color, outline="")
        self.orb_canvas.create_oval(cx - 20, cy - 20, cx + 20, cy + 20, fill=core_color, outline="")
        # Stylized Pilot emblem inside orb
        self.orb_canvas.create_polygon(cx - 6, cy - 7, cx + 10, cy, cx - 6, cy + 7, cx - 2, cy, fill="#FFFFFF", outline="")

        delay_ms = 200 if self._minimized else 60
        try:
            self.root.after(delay_ms, self._animate_loop)
        except RuntimeError:
            pass

    def close(self) -> None:
        self._closing = True
        self.recorder.cancel()
        self.client.cancel_active_request()
        self.agent_controller.cancel()
        self._resolve_permission("cancel_task")
        self.sm.cancel_or_stop()
        try:
            self.root.destroy()
        except Exception:
            pass

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Skydive ContentPilot AI Floating Desktop Assistant")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument("--dashboard-url", default="http://127.0.0.1:3000/dashboard")
    parser.add_argument("--minimized", action="store_true")
    args = parser.parse_args()

    app = FloatingVoiceAssistant(
        api_base=args.api_base,
        dashboard_url=args.dashboard_url,
        start_minimized=args.minimized,
    )
    app.run()


if __name__ == "__main__":
    main()
