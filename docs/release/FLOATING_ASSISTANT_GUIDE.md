# Skydive ContentPilot AI — Floating Desktop Voice Assistant Guide

## Overview
The Floating Desktop Voice Assistant provides a compact, always-on-top Windows 11 voice interface (`desktop/floating_assistant.py`) without requiring you to keep the browser dashboard open. It reuses the local FastAPI backend (`:8000`), `faster-whisper` local STT, `Ollama` local LLM, and preserves all human approval gates.

## Architecture
- **`desktop/floating_assistant.py`**: Frameless, transparent, always-on-top (`-topmost`) Tkinter overlay with glowing AI orb, status pill (`Ready`, `Listening...`, `Thinking...`, `Working...`, `Confirm`, `Error`), dark floating speech bubble, drag-to-move, minimize/expand, and text fallback.
- **`desktop/audio_recorder.py`**: Native Windows `winmm.dll` MCI WAV recorder (`16 kHz`, `16-bit`, `mono PCM`) with device detection, single-session locking, and safe temp-file cleanup.
- **`desktop/state_machine.py`**: Thread-safe state machine (`IDLE`, `LISTENING`, `TRANSCRIBING`, `PROCESSING`, `AWAITING_CONFIRMATION`, `WORKING`, `RESPONSE`, `ERROR`) preventing duplicate mic/task sessions and handling `"Stop"`/`"Cancel"` commands.
- **`desktop/assistant_client.py`**: `httpx` client communicating with FastAPI `/api/v1/health`, `/api/v1/voice/transcribe`, `/api/v1/tasks`, `/api/v1/tasks/{id}/confirm-intent`, and `/api/v1/tasks/{id}/run-research`.
- **`desktop/startup_manager.py`**: Optional Windows Startup registration (`%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\SkydiveContentPilotAssistant.cmd`), **disabled by default**.

## Launching the Assistant
1. Start the backend & frontend stack (or ensure FastAPI is running on `http://127.0.0.1:8000`):
   ```powershell
   .\scripts\start.ps1
   ```
2. Launch the floating assistant:
   ```powershell
   .\scripts\start_assistant.ps1
   ```
   To start minimized to the compact orb:
   ```powershell
   .\scripts\start_assistant.ps1 -Minimized
   ```

## Controls & Human Approval Gates
- **Click Orb**: Start recording (`IDLE` / `RESPONSE` / `ERROR`) or stop recording and transcribe (`LISTENING`).
- **Drag Orb or Pill**: Reposition anywhere on your Windows 11 desktop.
- **Stop (`■`)**: Safely stops recording or cancels the active operation.
- **Expand (`▾`)**: Opens the dark feedback bubble with text-command fallback and quick actions.
- **Menu (`⋮`)**: Open the full Dashboard (`http://127.0.0.1:3000/dashboard`), toggle optional Windows Startup launch, or close the assistant without interrupting backend tasks.
- **Approval Gate**: After confirming intent, the assistant runs Research & Content Generation (`A03–A05`) and prompts you to **Review & Approve in Dashboard** (`/content-studio`). It never auto-approves content.

## Known Limitations
- **Windows-Only Audio & Chroma Transparency**: `WindowsAudioRecorder` (`winmm.dll`) and `-transparentcolor` are tailored for Windows 11.
- **Backend Dependency**: Voice transcription and task creation require the local FastAPI server (`127.0.0.1:8000`) and Ollama to be running; if offline, the pill dot turns red and displays a reconnection error with retry/text fallback.
- **Live Voice Pipeline**: Requires a working Windows microphone and `STT_PROVIDER=faster_whisper` + `LLM_PROVIDER=ollama` in the running backend.
