"""Windows-native WAV audio recorder using winmm.dll MCI on a dedicated thread (zero external dependencies)."""

import ctypes
import os
from pathlib import Path
import queue
import tempfile
import threading
import time
from typing import Any
from uuid import uuid4


class AudioRecorderError(RuntimeError):
    """Raised when Windows microphone recording cannot start or save."""


class WindowsAudioRecorder:
    """Thread-safe Windows MCI WAV recorder (16 kHz, 16-bit, mono PCM).

    Windows MCI device aliases are thread-affine: open, record, stop, save, and close
    must execute on the same Win32 thread. This class owns a single dedicated worker
    thread for all MCI calls so callers can invoke start/stop/cancel from any thread.
    """

    def __init__(self, temp_dir: Path | None = None) -> None:
        self._lock = threading.Lock()
        self._recording = False
        self._alias: str | None = None
        self._temp_file: Path | None = None
        self._started_at: float = 0.0
        self._temp_dir = temp_dir or Path(tempfile.gettempdir()) / "skydive_contentpilot_audio"
        self._cmd_queue: queue.Queue[tuple[str, queue.Queue[tuple[bool, Any]]]] = queue.Queue()
        self._worker = threading.Thread(target=self._mci_loop, daemon=True, name="scp-mci-audio")
        self._worker.start()

    @property
    def is_recording(self) -> bool:
        with self._lock:
            return self._recording

    @staticmethod
    def has_input_device() -> bool:
        if os.name != "nt":
            return False
        winmm = ctypes.windll.winmm
        return int(winmm.waveInGetNumDevs()) > 0

    @staticmethod
    def _mci(command: str) -> None:
        winmm = ctypes.windll.winmm
        buf = ctypes.create_unicode_buffer(512)
        err = winmm.mciSendStringW(command, buf, 511, 0)
        if err != 0:
            err_buf = ctypes.create_unicode_buffer(512)
            winmm.mciGetErrorStringW(err, err_buf, 511)
            raise AudioRecorderError(err_buf.value or f"MCI error code {err}")

    def _mci_loop(self) -> None:
        while True:
            cmd, reply_q = self._cmd_queue.get()
            try:
                if cmd == "start":
                    self._do_start()
                    reply_q.put((True, None))
                elif cmd == "stop":
                    res = self._do_stop()
                    reply_q.put((True, res))
                elif cmd == "cancel":
                    self._do_cancel()
                    reply_q.put((True, None))
            except Exception as exc:
                reply_q.put((False, exc))

    def _dispatch(self, cmd: str, timeout: float = 10.0) -> Any:
        reply_q: queue.Queue[tuple[bool, Any]] = queue.Queue(maxsize=1)
        self._cmd_queue.put((cmd, reply_q))
        try:
            ok, payload = reply_q.get(timeout=timeout)
        except queue.Empty as exc:
            raise AudioRecorderError(f"Audio recorder timed out during '{cmd}'.") from exc
        if not ok:
            raise payload
        return payload

    def start(self) -> None:
        self._dispatch("start")

    def stop(self) -> tuple[bytes, float]:
        return self._dispatch("stop")

    def cancel(self) -> None:
        try:
            self._dispatch("cancel", timeout=3.0)
        except Exception:
            pass

    def _do_start(self) -> None:
        with self._lock:
            if self._recording:
                raise AudioRecorderError("Microphone recording is already active.")
            if os.name != "nt":
                raise AudioRecorderError("Windows native audio recorder requires Windows.")
            if not self.has_input_device():
                raise AudioRecorderError("No Windows microphone input device detected.")

            self._temp_dir.mkdir(parents=True, exist_ok=True)
            alias = f"scp_mic_{uuid4().hex[:8]}"
            out_path = self._temp_dir / f"{alias}.wav"

            try:
                self._mci(f"open new type waveaudio alias {alias}")
                self._mci(
                    f"set {alias} time format ms bitspersample 16 channels 1 "
                    "samplespersec 16000 alignment 2 bytespersec 32000 format tag pcm"
                )
                self._mci(f"record {alias}")
            except Exception as exc:
                self._close_alias_quietly(alias)
                raise AudioRecorderError(f"Failed to start Windows microphone recording: {exc}") from exc

            self._alias = alias
            self._temp_file = out_path
            self._started_at = time.monotonic()
            self._recording = True

    def _do_stop(self) -> tuple[bytes, float]:
        with self._lock:
            if not self._recording or not self._alias or not self._temp_file:
                raise AudioRecorderError("No active microphone recording to stop.")

            alias = self._alias
            out_path = self._temp_file
            duration = max(0.1, time.monotonic() - self._started_at)

            try:
                self._mci(f"stop {alias}")
                self._mci(f'save {alias} "{out_path}"')
            except Exception as exc:
                raise AudioRecorderError(f"Failed to save recorded audio: {exc}") from exc
            finally:
                self._close_alias_quietly(alias)
                self._alias = None
                self._recording = False

            try:
                data = out_path.read_bytes()
            finally:
                self._unlink_quietly(out_path)
                self._temp_file = None

            if len(data) <= 44:
                raise AudioRecorderError("Recorded audio was empty. Please speak clearly and try again.")
            return data, duration

    def _do_cancel(self) -> None:
        with self._lock:
            alias = self._alias
            out_path = self._temp_file
            self._alias = None
            self._temp_file = None
            self._recording = False
            if alias:
                try:
                    self._mci(f"stop {alias}")
                except Exception:
                    pass
                self._close_alias_quietly(alias)
            if out_path:
                self._unlink_quietly(out_path)

    def _close_alias_quietly(self, alias: str) -> None:
        try:
            self._mci(f"close {alias}")
        except Exception:
            pass

    @staticmethod
    def _unlink_quietly(path: Path) -> None:
        try:
            if path.exists():
                path.unlink()
        except Exception:
            pass
