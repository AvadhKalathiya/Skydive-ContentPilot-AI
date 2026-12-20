<div align="center">

# Skydive ContentPilot AI

**Voice-Controlled Autonomous AI Desktop Assistant & Multi-Agent Content Creation Platform**

**Version:** `V2 / v0.1.0-rc1` · **Platform:** Windows 11 (`AMD64`) · **Repository:** [AvadhKalathiya/Skydive-ContentPilot-AI](https://github.com/AvadhKalathiya/Skydive-ContentPilot-AI)

[![Platform](https://img.shields.io/badge/Platform-Windows%2011%20(AMD64)-0078D4?style=flat-square)](https://github.com/AvadhKalathiya/Skydive-ContentPilot-AI)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square)](backend/pyproject.toml)
[![Next.js](https://img.shields.io/badge/Next.js-15-000000?style=flat-square)](frontend/package.json)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109%2B-009688?style=flat-square)](backend/pyproject.toml)
[![Ollama](https://img.shields.io/badge/Local%20LLM-Ollama%20(qwen2.5%3A1.5b)-111827?style=flat-square)](https://ollama.com/)

Skydive ContentPilot AI is a **local-first** Windows 11 desktop assistant and multi-agent content studio. It combines an always-on-top **Tkinter floating desktop assistant** (voice, text, opt-in screen observation, and permission-gated UI automation) with a **FastAPI + LangGraph (`A01`–`A08`) backend**, **Next.js 15 web dashboard**, **Ollama (`qwen2.5:1.5b`)**, **faster-whisper**, **Playwright**, and **SQLite**—with **zero mandatory paid APIs**.

</div>

---

## Table of Contents

- [A. Hero & Quick Links](#skydive-contentpilot-ai)
- [B. Product Overview](#b-product-overview)
- [C. Screenshots and Demo](#c-screenshots-and-demo)
- [D. Key Features](#d-key-features)
- [E. How It Works](#e-how-it-works)
- [F. Architecture](#f-architecture)
- [G. Multi-Agent Architecture (`A01`–`A08`)](#g-multi-agent-architecture-a01a08)
- [H. Autonomous Desktop Agent V2](#h-autonomous-desktop-agent-v2)
- [I. Technology Stack](#i-technology-stack)
- [J. Project Structure](#j-project-structure)
- [K. System Requirements](#k-system-requirements)
- [L. Installation Guide](#l-installation-guide)
- [M. Configuration](#m-configuration)
- [N. Usage Guide](#n-usage-guide)
- [O. API Documentation](#o-api-documentation)
- [P. Security and Privacy](#p-security-and-privacy)
- [Q. Testing and Quality](#q-testing-and-quality)
- [R. Limitations](#r-limitations)
- [S. Roadmap](#s-roadmap)
- [T. Documentation and Contribution](#t-documentation-and-contribution)
- [U. License and Disclaimer](#u-license-and-disclaimer)

---

## B. Product Overview

**Skydive ContentPilot AI** unifies two complementary local-first workflows in a single Windows 11 application:

1. **Multi-Agent Content Creation Pipeline (`A01`–`A08`):** Converts a voice or text command into a researched, human-approved social media content package—including verified public-source research, structured LinkedIn/Instagram copy, aligned design briefs, automated HTML/CSS renders, user-assisted Canva/ChatGPT asset imports, Pillow quality checks, and an organized export folder.
2. **Autonomous Desktop Agent V2 (`desktop/`):** Provides a compact, always-on-top floating desktop assistant that accepts quick voice or text commands, observes the active Windows application only when explicitly enabled by the user, plans bounded desktop actions using local Ollama, enforces risk-based user permissions, and coordinates ContentPilot tasks without keeping the browser dashboard open.

### Why Local-First?
- **Zero Mandatory Paid APIs:** `ENABLE_CLOUD_LLM=false`, `ENABLE_PAID_SEARCH_API=false`, `ENABLE_PAID_IMAGE_API=false`, and `ENABLE_CLOUD_STORAGE=false` by default. Speech recognition (`faster-whisper`) and LLM reasoning (`Ollama` + `qwen2.5:1.5b`) run on your machine with no silent cloud fallback.
- **Explicit Human Control:** Intent extraction, master content drafts, and `HIGH`-risk desktop actions all pause for explicit human approval before proceeding.
- **Privacy by Default:** Screen observation starts `OFF`, screenshots are not saved to disk by default, and sensitive fields/tokens are redacted from observations and logs.

### Implementation Status
- **Implemented:** FastAPI backend, SQLite + Alembic persistence, Next.js 15 dashboard (8 workspace views), LangGraph `A01`–`A08` pipeline, Ollama (`qwen2.5:1.5b`) integration, `faster-whisper` transcription, Playwright Chromium rendering & user-assisted Canva/ChatGPT workspaces, Tkinter floating assistant, and Desktop Agent V2 (`ScreenObservationService`, `DesktopActionService`, `ActionPermissionService`, `OllamaModelProvider`, `DesktopAgentController`).
- **Optional / Partial:** ComfyUI local image generation (`ENABLE_COMFYUI=false` by default, modular service); live hardware microphone quality depends on the host Windows audio device.
- **Planned:** Signed native Windows installer (`.exe`/`.msi`) replacing archive/PowerShell packaging.

---

## C. Screenshots and Demo

All screenshots below are genuine captures from the live Windows 11 floating assistant and Next.js 15 application UI.

### Floating Desktop Assistant (Live Windows Overlay)

![Floating Desktop Assistant](docs/assets/screenshots/floating-assistant.png)

### Desktop Dashboard & Voice Interface

| Dashboard Overview | Voice Command Interface |
|---|---|
| ![Dashboard Overview](docs/assets/screenshots/dashboard.png) | ![Voice Command Interface](docs/assets/screenshots/voice-interface.png) |

### Content Creation Workflow

| Research Workspace | Content Studio |
|---|---|
| ![Research Workspace](docs/assets/screenshots/research-workspace.png) | ![Content Studio](docs/assets/screenshots/content-studio.png) |

### Design Studio, Assets, History & Settings

| Design Studio | Asset Manager |
|---|---|
| ![Design Studio](docs/assets/screenshots/design-studio.png) | ![Asset Manager](docs/assets/screenshots/asset-manager.png) |

| Project History | Brand Settings |
|---|---|
| ![Project History](docs/assets/screenshots/history.png) | ![Brand Settings](docs/assets/screenshots/settings.png) |

> **Additional Agent V2 Overlays:** Captures of the interactive `HIGH`-risk permission approval dialog (`permission-dialog.png`) and multi-step execution state (`agent-execution.png`) can be added under `docs/assets/screenshots/`.

### Demo Video
*Placeholder — no recorded demo video is bundled in this release. A walkthrough video link can be added here after recording on a live Windows 11 host.*

---

## D. Key Features

- **Voice and Text Interaction:** Native Windows `winmm.dll` MCI WAV recording (`16 kHz` mono PCM) plus multiline text input (`Enter` to submit, `Shift+Enter` for newline) in both the floating assistant and web dashboard.
- **Local LLM Integration (Ollama):** `OllamaClient` and `OllamaModelProvider` connect to `http://localhost:11434` (`qwen2.5:1.5b` default) with strict Pydantic JSON validation and HTTP error diagnostics.
- **Faster-Whisper Speech Recognition:** Local STT (`small`, `cpu`, `int8`) via `faster-whisper` with `av>=11,<19` compatibility.
- **Screen Observation (Opt-In Only):** `ScreenObservationService` inspects foreground Win32 windows and UI Automation trees only after explicit user authorization (`Screen: OFF` by default).
- **Windows Desktop & UI Automation:** `DesktopActionService` focuses windows, clicks/double-clicks UIA elements, types into non-sensitive fields, sends keyboard shortcuts, and scrolls with structured `ActionResult` verification.
- **Browser Automation (Playwright):** Managed Chromium sessions for local HTML/CSS screenshot rendering and user-assisted Canva/ChatGPT design tabs.
- **Action Verification & Replanning:** `DesktopAgentController` verifies UI state after each action and replans within bounded retry/action limits.
- **Risk-Based Permission System:** `ActionPermissionService` classifies actions as `LOW`, `MEDIUM`, `HIGH`, or `BLOCKED` and issues single-use, expiring, SHA-256-fingerprinted approval tokens for `HIGH`-risk actions.
- **Pause, Resume, and Stop Controls:** Thread-safe cancellation and pause/resume controls in the floating assistant and controller.
- **Multi-Agent Content Workflow (`A01`–`A08`):** Stateful LangGraph pipeline covering voice/text intake, intent extraction, public RSS/Atom research, fact-separated content drafting, design prompt generation, workflow coordination, HTML/CSS rendering, and quality export.
- **Quality Reports & Sandboxed Export:** Pillow image verification, SHA-256 duplicate detection, path-traversal protection, and `quality_report.json` / `export_manifest.json` generation.
- **Local SQLite Persistence:** `WAL`-mode SQLite database with Alembic migrations, task history, workflow events, and recoverable task restoration.
- **Zero Mandatory Paid APIs:** All cloud LLM, search, image, and storage flags are disabled by default.

---

## E. How It Works

### 1. Content Creation Workflow (`A01`–`A08`)

1. **Voice or Text Command:** Speak into the floating assistant/dashboard or type a command.
2. **Intent Understanding (`A02`):** Local Ollama extracts a structured `ContentTaskSpec` (niche, topic, region, audience, selected design deliverables).
3. **User Intent Confirmation:** You review, edit, and confirm the task specification and design workflows (`canva_design`, `chatgpt_image`, `html_css_design`).
4. **Research (`A03`):** Fetches public RSS/Atom feeds, sanitizes untrusted HTML/prompt-injection text, and preserves source URLs and timestamps.
5. **Content Generation (`A04` + `A05`):** Synthesizes a `MasterContentBrief` separating `verified_facts` from `ai_interpretation`, plus aligned design prompts.
6. **Content Approval:** You inspect/edit the draft in **Content Studio** and explicitly approve it.
7. **Design Selection & Generation (`A06` + `A07`):** Local HTML/CSS designs render automatically via Playwright Chromium; Canva and ChatGPT open user-assisted browser tabs for manual generation and image import.
8. **Quality Verification (`A08`):** Validates research, content, and all selected design assets via Pillow and SHA-256 checksums.
9. **Export (`OutputManager`):** Writes `04_Final_Report/quality_report.json` and `export_manifest.json` inside the sandboxed task folder.

### 2. Autonomous Desktop Agent V2 Lifecycle

```mermaid
flowchart LR
    O["1. OBSERVE<br/>(ScreenObservationService)"] --> P["2. PLAN<br/>(OllamaModelProvider)"]
    P --> V["3. VALIDATE<br/>(ActionPlan Schema)"]
    V --> Perm["4. PERMISSION<br/>(ActionPermissionService)"]
    Perm -->|Approved / LOW| A["5. ACT<br/>(DesktopActionService)"]
    Perm -->|Denied / BLOCKED| Stop["Stop & Report"]
    A --> Ver["6. VERIFY<br/>(UIA / State Check)"]
    Ver -->|Replan or Next Step| O
    Ver -->|Goal Met| Done["Completed"]
```

---

## F. Architecture

Skydive ContentPilot AI keeps UI surfaces, HTTP orchestration, local AI runtimes, and desktop automation decoupled while sharing one SQLite database and sandboxed workspace:

- **Frontend (`frontend/`):** Next.js 15, TypeScript, Tailwind CSS—provides the 8-page workspace dashboard (`/dashboard`, `/voice`, `/research`, `/content-studio`, `/design-studio`, `/assets`, `/history`, `/settings`) communicating with FastAPI over HTTP and SSE.
- **Backend (`backend/`):** Python, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, LangGraph—hosts `/api/v1` endpoints, task state, workflow runner, asset/output managers, and agents `A01`–`A08`.
- **Desktop (`desktop/`):** Python, Tkinter floating overlay, Win32 APIs (`ctypes`, `winmm.dll`), Windows UI Automation (`uiautomation`), and `httpx`—provides the always-on-top assistant, voice capture, and Desktop Agent V2 controller.
- **AI & Automation:** Ollama (`qwen2.5:1.5b`), `faster-whisper`, Playwright Chromium, Pillow, and SQLite (`WAL` mode).

```mermaid
flowchart TB
    User["User (Voice / Text / Approvals)"]

    subgraph Desktop["Windows 11 Floating Assistant (desktop/)"]
        UI["Tkinter Overlay (floating_assistant.py)"]
        SM["AssistantStateMachine (state_machine.py)"]
        Mic["WinMM MCI Recorder (audio_recorder.py)"]
        Client["AssistantBackendClient (assistant_client.py)"]
        V2["DesktopAgentController (desktop/agent/)"]
    end

    subgraph Web["Web Dashboard (frontend/)"]
        Next["Next.js 15 + TypeScript + Tailwind CSS"]
    end

    subgraph Backend["FastAPI Backend (backend/)"]
        API["FastAPI Routes (/api/v1)"]
        Services["TaskService / WorkflowRunner / OutputManager / AssetService"]
        LG["LangGraph Agents (A01–A08)"]
        DB["SQLite (WAL) + Alembic"]
        WS["Sandboxed Workspace (data/workspaces/)"]
    end

    subgraph Local["Local Runtimes & Windows OS"]
        Ollama["Ollama (localhost:11434, qwen2.5:1.5b)"]
        Whisper["faster-whisper (small, cpu, int8)"]
        PW["Playwright Chromium"]
        UIA["Windows UI Automation & Win32"]
    end

    User --> UI
    User --> Next
    UI <--> SM
    UI --> Mic
    UI --> Client
    UI --> V2
    Client -->|HTTP / JSON| API
    Next -->|HTTP / SSE| API
    API --> Services
    Services --> LG
    Services --> DB
    Services --> WS
    LG --> Ollama
    LG --> Whisper
    LG --> PW
    V2 -->|When authorized| UIA
    V2 --> Ollama
    V2 -->|Content requests| Client
```

---

## G. Multi-Agent Architecture (`A01`–`A08`)

Implemented in [backend/app/agents/](backend/app/agents/):

| Agent | Module | Responsibility & Handoff |
|---|---|---|
| **A01 — Voice** | [a01_voice.py](backend/app/agents/a01_voice.py) | Validates text or audio bytes and transcribes speech locally via `TranscriptionService` (`faster-whisper`). Hands transcript to A02. |
| **A02 — Intent** | [a02_intent.py](backend/app/agents/a02_intent.py) | Extracts structured `ContentTaskSpec` via `IntentService` + Ollama and returns `waiting_for_user` for human confirmation. |
| **A03 — Research** | [a03_research.py](backend/app/agents/a03_research.py) | Fetches public RSS/Atom feeds, filters HTML and prompt-injection patterns, and writes `01_Research/` (`research.json`, `sources.json`, `topic_analysis.json`, `research_report.md`). |
| **A04 — Content** | [a04_content.py](backend/app/agents/a04_content.py) | Synthesizes research into a `MasterContentBrief` separating `verified_facts` from `ai_interpretation` and writes `02_Content/` drafts. |
| **A05 — Design Prompts** | [a05_design_prompts.py](backend/app/agents/a05_design_prompts.py) | Generates aligned Canva briefs, ChatGPT image prompts, and HTML/CSS copy using `BrandSettingsSchema` (`02_Content/design_prompts.md`). |
| **A06 — Workflow Controller** | [a06_workflow_controller.py](backend/app/agents/a06_workflow_controller.py) | Requires `content_approved=True`; initializes and tracks truthful states for Canva, ChatGPT, and HTML/CSS workflows. |
| **A07 — HTML/CSS** | [a07_html_css.py](backend/app/agents/a07_html_css.py) | Builds XSS-safe HTML/CSS templates (`editorial_card`, `stat_highlight`, `minimal_quote`), renders PNG/JPEG/WEBP via Playwright Chromium, and checks overflow/Pillow integrity. |
| **A08 — Quality Export** | [a08_quality_export.py](backend/app/agents/a08_quality_export.py) | Validates research, content, and design assets via Pillow & SHA-256 and writes `04_Final_Report/quality_report.json` (coordinated with `OutputManager` for selected deliverables). |

---

## H. Autonomous Desktop Agent V2

Implemented in [desktop/agent/](desktop/agent/):

- **Screen Observation ([screen_observation.py](desktop/agent/screen_observation.py)):** **Disabled (`OFF`) by default.** Requires explicit user authorization before reading foreground Win32 window metadata, traversing bounded UI Automation trees, or capturing on-demand in-memory screenshots (`PIL.ImageGrab`). Screenshots are not persisted by default.
- **Action Planning ([model_provider.py](desktop/agent/model_provider.py)):** `OllamaModelProvider` uses local `qwen2.5:1.5b` (text-only; does not auto-load vision models) with available-RAM preflight checks, strict Pydantic `ActionPlan` validation, and no cloud fallback.
- **Action Execution ([action_engine.py](desktop/agent/action_engine.py)):** `DesktopActionService` executes `focus_window`, `click`, `double_click`, `type_text`, `shortcut`, `scroll`, and `wait` via UI Automation patterns (with controlled Win32 `SendInput` fallback) and returns structured `ActionResult` records.
- **Verification & Replanning ([controller.py](desktop/agent/controller.py)):** `DesktopAgentController` runs `OBSERVE → PLAN → VALIDATE → PERMISSION → ACT → VERIFY → REPLAN` with bounded maximum actions and planning retries, delegating content creation requests to the ContentPilot FastAPI backend.
- **Permission Service ([permission_service.py](desktop/agent/permission_service.py)):**
  - `LOW`: Read-only UIA observation, tab navigation, non-submitting text entry.
  - `MEDIUM`: Non-sensitive search submission, local draft updates, folder/file creation.
  - `HIGH`: File deletion, sending emails/messages, publishing social content, external form submissions, payments, security/install actions — requires explicit user confirmation bound to a single-use, expiring SHA-256 action fingerprint.
  - `BLOCKED`: Arbitrary shell/Python execution, CAPTCHA/MFA/auth bypass, hidden destructive actions — unconditionally rejected.
- **Cancellation & Pause/Resume:** `Stop` cancels active model/controller execution and prevents subsequent actions; `Pause`/`Resume` halts new steps safely until resumed.

---

## I. Technology Stack

| Layer | Technology | Purpose | Component |
|---|---|---|---|
| **Frontend** | Next.js (`^15.1.0`), React (`^19.0.0`), TypeScript (`^5.7.2`), Tailwind CSS (`^3.4.16`) | Web dashboard, 8 workflow views, SSE status updates | `frontend/` |
| **Backend API** | Python (`>=3.11`), FastAPI (`>=0.109.0`), Uvicorn (`>=0.27.0`), Pydantic (`>=2.6.0`) | REST + SSE endpoints, schema validation, service orchestration | `backend/app/api/` |
| **AI Orchestration** | LangGraph (`>=0.2.0`) | Stateful `A01`–`A08` workflow and human approval checkpoints | `backend/app/workflows/` |
| **Local LLM** | Ollama (`http://localhost:11434`), `qwen2.5:1.5b` | Intent extraction, content synthesis, design prompts, V2 planning | `backend/` & `desktop/` |
| **Speech-to-Text** | `faster-whisper` (`>=1.0.3`), `av` (`>=11,<19`) | Local CPU (`int8`) speech transcription | `backend/app/services/` |
| **Desktop Overlay** | Tkinter, `ctypes` (`winmm.dll` MCI), `httpx` (`>=0.27.0`) | Always-on-top floating UI, WAV recording, backend client | `desktop/` |
| **UI Automation** | `uiautomation` (`>=2.0.18`), Win32 APIs, Pillow (`>=10.0.0`) | Window discovery, UIA controls, on-demand screenshots, image checks | `desktop/agent/`, `backend/` |
| **Browser Automation** | Playwright (`>=1.50.0`), Chromium | Local HTML/CSS screenshot rendering & user-assisted Canva/ChatGPT | `backend/app/browser/` |
| **Persistence** | SQLite (`WAL` mode), SQLAlchemy (`>=2.0.25`), Alembic (`>=1.13.1`) | Task/project persistence, workflow events, migrations | `backend/app/models/` |
| **Testing** | `pytest` (`>=8.0.0`), `pytest-asyncio`, Vitest (`^2.1.8`), `@playwright/test` | Unit, integration, desktop, and frontend test suites | `backend/tests/`, `desktop/tests/`, `frontend/` |

---

## J. Project Structure

```text
Skydive ContentPilot AI/
├── backend/
│   ├── alembic/                    # SQLite migrations
│   ├── app/
│   │   ├── agents/                 # A01–A08 logical agents
│   │   ├── api/routes/v1.py        # FastAPI /api/v1 endpoints
│   │   ├── browser/                # Playwright manager & workspace coordinator
│   │   ├── core/                   # Settings, SQLite engine, path safety, startup checks
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   ├── schemas/                # Pydantic API & agent schemas
│   │   ├── services/               # Task, WorkflowRunner, OutputManager, Asset, LLM, STT
│   │   ├── workflows/              # LangGraph workflow definition
│   │   └── main.py                 # FastAPI entrypoint
│   ├── tests/                      # Backend pytest suite
│   ├── pyproject.toml
│   └── requirements.txt
├── desktop/
│   ├── agent/                      # V2 Autonomous Agent (controller, UIA, permissions, Ollama)
│   ├── tests/                      # Desktop pytest suite
│   ├── assistant_client.py         # HTTPX client for FastAPI backend
│   ├── audio_recorder.py           # Windows winmm.dll MCI WAV recorder
│   ├── floating_assistant.py       # Tkinter floating desktop overlay
│   ├── logging_config.py           # Rotating redacted logger (1 MB x 3)
│   ├── startup_manager.py          # Opt-in Windows Startup manager (off by default)
│   └── state_machine.py            # Thread-safe V1/V2 state machine
├── frontend/
│   ├── src/
│   │   ├── app/                    # Next.js pages (dashboard, voice, research, etc.)
│   │   ├── components/             # Reusable UI & workflow components
│   │   ├── hooks/                  # Client hooks (audio recorder)
│   │   └── lib/                    # Typed API client & shared types
│   └── package.json
├── docs/
│   ├── assets/screenshots/         # Application UI screenshots
│   ├── specifications/             # 13 core specification documents
│   ├── phase-1/                    # Phase 1 audits, PRD, and architecture plans
│   ├── phase-9/                    # Final engineering audit report
│   ├── phase-12/                   # Live host acceptance testing report
│   └── release/                    # Install, config, user, troubleshooting & backup guides
├── scripts/
│   ├── install.ps1                 # Windows automated setup
│   ├── start.ps1                   # Start FastAPI backend & Next.js frontend
│   ├── start_assistant.ps1         # Launch floating desktop assistant
│   ├── doctor.py                   # System & runtime diagnostics
│   ├── live_qa_desktop.py          # Live Windows QA verification
│   ├── backup.py / restore.py      # SQLite & workspace backup/restore
│   └── package_release.py          # Release archive packager
├── .env.example                    # Environment configuration template
├── CONTRIBUTING.md                 # Contribution workflow & local-first rules
├── SECURITY.md                     # Built-in safety controls & vulnerability reporting
└── README.md
```

---

## K. System Requirements

Verified against [docs/release/SYSTEM_REQUIREMENTS.md](docs/release/SYSTEM_REQUIREMENTS.md) and [docs/phase-12/live_host_acceptance_report.md](docs/phase-12/live_host_acceptance_report.md):

| Component | Minimum | Recommended / Verified Host |
|---|---|---|
| **OS** | Windows 11 (`AMD64`) | Windows 11 (`AMD64`, tested `10.0.26300`) |
| **CPU** | 4-core x64 CPU | Intel Core i5-12500H (16 logical cores) or equivalent |
| **RAM** | 8 GB (tight for concurrent LLM + STT + browser) | **16 GB RAM** (host tested at `15.69 GB`) |
| **GPU** | Not required (CPU-only supported) | Optional; tested on Intel Iris Xe (`0 GB` CUDA VRAM) |
| **Disk Space** | ~5–10 GB free (dependencies + models + Chromium) | 20+ GB free NVMe SSD |
| **Python** | Python `3.11+` | Python `3.14.2` (tested in `backend/.venv`) |
| **Node.js** | Node.js `20+ LTS` | Node.js `v22.19.0` + `npm 10.9.3` (tested) |
| **Ollama** | Local Ollama (`http://localhost:11434`) | Ollama `0.40.24+` with `qwen2.5:1.5b` |
| **Audio** | Optional for text-only mode | Working Windows microphone for voice input |

---

## L. Installation Guide

1. **Install Git:** Download and install Git for Windows from [https://git-scm.com/download/win](https://git-scm.com/download/win).
2. **Clone the repository:**
   ```powershell
   git clone https://github.com/AvadhKalathiya/Skydive-ContentPilot-AI.git
   cd Skydive-ContentPilot-AI
   ```
3. **Install Python (`3.11+`):** Ensure `python` is available on `PATH`.
4. **Install Node.js (`20+ LTS`):** Ensure `node` and `npm` are available on `PATH`.
5. **Install Ollama:** Download from [https://ollama.com](https://ollama.com) and verify it is running (`ollama serve` if not running as a Windows service).
6. **Pull the configured local model:**
   ```powershell
   ollama pull qwen2.5:1.5b
   ```
7. **Run the automated Windows setup script** ([scripts/install.ps1](scripts/install.ps1)):
   This creates `.env` from `.env.example`, initializes `data/` folders, creates `backend\.venv`, installs `backend\requirements.txt` (including FastAPI, `faster-whisper`, `av<19`, `uiautomation`, LangGraph, Playwright), runs `alembic upgrade head`, installs `frontend` npm dependencies, builds Next.js, and runs `scripts\doctor.py`:
   ```powershell
   .\scripts\install.ps1
   ```
8. **Install Playwright Chromium (if not already cached):**
   ```powershell
   .\backend\.venv\Scripts\python.exe -m playwright install chromium
   ```
9. **Run health checks & diagnostics:**
   ```powershell
   .\backend\.venv\Scripts\python.exe scripts\doctor.py
   ```
10. **Start the backend and frontend** ([scripts/start.ps1](scripts/start.ps1)):
    ```powershell
    .\scripts\start.ps1
    ```
    Backend runs at `http://127.0.0.1:8000` and Frontend at `http://127.0.0.1:3000/dashboard`.
11. **Start the floating desktop assistant** ([scripts/start_assistant.ps1](scripts/start_assistant.ps1)) in a separate terminal:
    ```powershell
    .\scripts\start_assistant.ps1
    ```

---

## M. Configuration

`scripts/install.ps1` copies [.env.example](.env.example) to `.env`. Never commit `.env` or personal credentials.

| Variable | Default | Description |
|---|---|---|
| `APP_HOST` | `127.0.0.1` | FastAPI bind host |
| `APP_PORT` | `8000` | FastAPI bind port |
| `DATABASE_URL` | `sqlite:///./data/database/contentpilot.db` | SQLite database path |
| `WORKSPACE_ROOT` | `./data/workspaces` | Sandboxed root for project and task folders |
| `TEMP_ROOT` | `./data/temp` | Temporary uploads and audio staging directory |
| `BACKUP_ROOT` | `./data/backups` | Output directory for `scripts/backup.py` |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama API endpoint |
| `OLLAMA_MODEL` | `qwen2.5:1.5b` | Local Ollama model tag |
| `STT_MODEL_SIZE` | `small` | `faster-whisper` model size |
| `STT_DEVICE` | `cpu` | Whisper execution device |
| `STT_COMPUTE_TYPE` | `int8` | Whisper quantization compute type |
| `ENABLE_CLOUD_LLM` | `false` | Disables cloud LLM APIs |
| `ENABLE_PAID_SEARCH_API` | `false` | Disables paid search APIs |
| `ENABLE_PAID_IMAGE_API` | `false` | Disables paid image APIs |
| `ENABLE_CLOUD_STORAGE` | `false` | Disables cloud storage |

---

## N. Usage Guide

1. **Launch Skydive:** Run `.\scripts\start.ps1`, then `.\scripts\start_assistant.ps1`.
2. **Voice or Text Command:** Click the floating orb / **Mic** button to record speech, or type a command into the text box (`Enter` to submit, `Shift+Enter` for newline). You can also use **Overview** (`dashboard.png`) or **Create with Voice** (`voice-interface.png`) in the web UI.
3. **Confirm Intent:** Review the extracted `ContentTaskSpec` (niche, region, audience, and selected design deliverables) and confirm it.
4. **Run Research & Generate Content:** Trigger research (`A03`) and content drafting (`A04` + `A05`), then inspect sources in **Research** (`research-workspace.png`).
5. **Approve Content:** Open **Content Studio** (`content-studio.png`)—or click **Review & Approve in Dashboard** from the floating assistant—edit if needed, and explicitly click **Approve Content**.
6. **Select & Complete Designs:** In **Design Studio** (`design-studio.png`), generate the automated HTML/CSS render (`A07`) and/or open the user-assisted Canva/ChatGPT browser tabs to create and import images into **Asset Manager** (`asset-manager.png`).
7. **Export Final Package:** Run **Export** (`A08` + `OutputManager`) to validate all selected assets and generate `04_Final_Report/quality_report.json` and `export_manifest.json`.
8. **Desktop Agent V2 Controls:** Toggle **Screen: ON** explicitly when you want the agent to inspect the active window, review `HIGH`-risk permission prompts (**Approve Once**, **Reject**, **Cancel Task**), and use **Pause**, **Resume**, or **Stop** at any time.

---

## O. API Documentation

All routes are defined in [backend/app/api/routes/v1.py](backend/app/api/routes/v1.py) under `/api/v1` (Swagger UI: `http://127.0.0.1:8000/docs`).

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/system/preflight` | Workspace, SQLite, Whisper, Playwright, and Ollama preflight checks |
| `GET` | `/api/v1/health` | Backend, Ollama, and STT readiness & zero-paid-API status |
| `POST` | `/api/v1/voice/transcribe` | Local speech-to-text via `faster-whisper` |
| `GET` / `POST` | `/api/v1/projects`, `/api/v1/projects/{project_id}` | List, create, and fetch projects |
| `GET` / `POST` | `/api/v1/tasks`, `/api/v1/projects/{project_id}/tasks` | List or create tasks and extract intent (`A02`) |
| `GET` | `/api/v1/tasks/{task_id}` | Retrieve task status, specification, and metadata |
| `POST` | `/api/v1/tasks/{task_id}/confirm-intent` | Confirm `ContentTaskSpec` and selected design deliverables |
| `GET` | `/api/v1/tasks/{task_id}/events/list`, `/api/v1/tasks/{task_id}/events` | Poll workflow events or stream via SSE |
| `GET` / `PUT` | `/api/v1/settings` | Read or update `BrandSettingsSchema` |
| `POST` | `/api/v1/tasks/{task_id}/run-research` | Execute `A03` research, `A04` content, and `A05` design prompts |
| `POST` | `/api/v1/tasks/{task_id}/approve-content` | Human approval gate for `MasterContentBrief` |
| `GET` / `PUT` | `/api/v1/tasks/{task_id}/research`, `/content`, `/design-prompts` | Fetch research, fetch/edit content versions, fetch design prompts |
| `GET` | `/api/v1/creative/status` | Check HTML/CSS renderer and optional ComfyUI status |
| `POST` | `/api/v1/tasks/{task_id}/html-design/render` | Render local HTML/CSS design (`A07`) via Playwright |
| `POST` | `/api/v1/tasks/{task_id}/comfyui/generate` | Optional ComfyUI generation (disabled by default) |
| `POST` / `GET` | `/api/v1/tasks/{task_id}/assets/import`, `/assets`, `/assets/{asset_id}/preview`, `/files` | Import, validate, list, and preview assets and task files |
| `GET` / `POST` | `/api/v1/tasks/{task_id}/design-workflows`, `/design-workflows/{workflow_type}/skip` | Inspect or skip `canva`, `chatgpt`, or `html_css` workflows |
| `POST` / `GET` | `/api/v1/tasks/{task_id}/browser/start`, `/tabs`, `/tabs/open`, `/stop` | Manage controlled Playwright browser tabs |
| `POST` / `GET` | `/api/v1/tasks/{task_id}/export`, `/quality-report` | Export validated package (`A08`) and retrieve `quality_report.json` |

**Inspected Request/Response Example (`POST /api/v1/tasks`):**
```json
// Request
{
  "input_mode": "text",
  "raw_command_text": "Research trending AI agent topics in India and prepare a LinkedIn post"
}
```
Returns `201 Created` with `TaskOut` containing `id`, `project_id`, `title`, `status`, `current_stage`, and extracted `specification` (`ContentTaskSpec`).

---

## P. Security and Privacy

- **Local-First & Zero Silent Cloud Fallback:** All AI inference and transcription run locally via Ollama and `faster-whisper`; paid cloud APIs are disabled by default.
- **Permission-Gated Desktop Actions:** Every `DesktopActionService` call is evaluated by `ActionPermissionService`. `HIGH`-risk actions require explicit user confirmation bound to a single-use, expiring SHA-256 fingerprint; `BLOCKED` actions are always rejected.
- **Screen Observation Authorization:** Disabled (`OFF`) by default; requires explicit user toggle (`Screen: ON`) and does not persist screenshots to disk by default.
- **Sensitive Field & Log Redaction:** Passwords, OTPs, PINs, CVVs, and token-like patterns are redacted in screen observations and rotating logs (`data/logs/desktop_assistant.log`, `1 MB × 3` backups).
- **Never-Bypass Policy:** Skydive does not bypass authentication, MFA, CAPTCHAs, or OS security controls, and never auto-approves or auto-publishes content.
- **Workspace Sandboxing:** `WorkspaceManager` enforces `WORKSPACE_ROOT` / `TEMP_ROOT` containment against path traversal.
- **Vulnerability Reporting:** See [SECURITY.md](SECURITY.md).

---

## Q. Testing and Quality

Verified automated suites and live host checks:

| Suite / Check | Command (from repo root) | Verified Result |
|---|---|---|
| **Backend Tests** | `Push-Location backend; .\.venv\Scripts\python.exe -m pytest tests -v; Pop-Location` | `49 passed` |
| **Desktop Tests** | `.\backend\.venv\Scripts\python.exe -m pytest desktop/tests -v` | `62 passed` |
| **Frontend Tests** | `Push-Location frontend; npm test; Pop-Location` | `8 passed` (2 files, Vitest) |
| **ESLint** | `Push-Location frontend; npm run lint; Pop-Location` | `0` warnings, `0` errors |
| **TypeScript** | `Push-Location frontend; npx tsc --noEmit; Pop-Location` | `0` errors |
| **Production Build** | `Push-Location frontend; npm run build; Pop-Location` | `12/12` routes built |
| **System Diagnostics** | `.\backend\.venv\Scripts\python.exe scripts\doctor.py` | Preflight checks |
| **Live Windows QA** | `.\backend\.venv\Scripts\python.exe scripts\live_qa_desktop.py` | Live host verification |

*(See [docs/phase-12/live_host_acceptance_report.md](docs/phase-12/live_host_acceptance_report.md) for the live Windows 11 host acceptance report distinguishing mocked CI tests from live-service runs.)*

---

## R. Limitations

- **CPU-Only Execution Latency:** Without CUDA, `qwen2.5:1.5b` and `faster-whisper` (`small`, `int8`) run on CPU and can take noticeable time on long prompts or audio clips.
- **RAM Headroom:** Running Next.js, FastAPI, Ollama, `faster-whisper`, and Chromium concurrently on a `16 GB` host requires keeping background memory usage low.
- **Text-Only Local LLM:** `qwen2.5:1.5b` has no native vision capability; V2 relies on Windows UI Automation rather than auto-loading a vision-language model.
- **Manual External Design Logins:** Canva and ChatGPT workflows require the user to sign in and complete generation/downloads manually; CAPTCHAs and MFA are never bypassed.
- **Optional Creative Subsystem:** ComfyUI integration is disabled by default (`ENABLE_COMFYUI=false`) and requires separate external setup.
- **Internet Access:** Needed for initial dependency/model downloads and live RSS research (`A03`).

---

## S. Roadmap

- **Completed:** FastAPI + LangGraph `A01`–`A08` backend, Next.js 15 8-page dashboard, Playwright HTML/CSS renderer & user-assisted Canva/ChatGPT workspaces, SQLite + Alembic persistence, Tkinter floating assistant, Desktop Agent V2 (`ScreenObservationService`, `DesktopActionService`, `ActionPermissionService`, `OllamaModelProvider`, `DesktopAgentController`).
- **In Progress:** Expanded live Windows 11 host QA across real microphone and interactive desktop workflows.
- **Planned:** Signed native Windows installer (`.exe`/`.msi`) and optional GPU-gated local vision/ComfyUI profiles.

---

## T. Documentation and Contribution

### Core Specifications (`docs/specifications/`)
- [Product Definition](docs/specifications/Skydive_ContentPilot_AI_Product.md)
- [Final User Workflow](docs/specifications/Skydive_ContentPilot_AI_Final_User_Workflow.md)
- [UI/UX Reference](docs/specifications/Skydive_ContentPilot_AI_UI_UX_Reference.md)
- [Technical Architecture](docs/specifications/Skydive_ContentPilot_AI_Technical_Architecture.md)
- [AI Agent Specifications (`A01`–`A08`)](docs/specifications/Skydive_ContentPilot_AI_Agent_Specifications.md)
- [Automation Requirements](docs/specifications/Skydive_ContentPilot_AI_Automation_Requirements.md)
- [Database & File Structure](docs/specifications/Skydive_ContentPilot_AI_Database_and_File_Structure.md)
- [Zero-Cost Requirements](docs/specifications/Skydive_ContentPilot_AI_Zero_Cost_Requirements.md)
- [Testing Requirements](docs/specifications/Skydive_ContentPilot_AI_Testing_Requirements.md)
- [Definition of Done](docs/specifications/Skydive_ContentPilot_AI_Definition_of_Done.md)
- [Architect Agent Specification (`ARCH-01`)](docs/specifications/Skydive_ContentPilot_AI_Architect_Agent_Specification.md)
- [Developer Agent Specification (`DEV-01`)](docs/specifications/Skydive_ContentPilot_AI_Developer_Agent_Specification.md)
- [QA Agent Specification (`QA-01`)](docs/specifications/Skydive_ContentPilot_AI_QA_Agent_Specification.md)

### Operational & Release Guides (`docs/release/`)
- [Installation & Setup Guide](docs/release/INSTALLATION_AND_SETUP.md)
- [Configuration Guide](docs/release/CONFIGURATION_GUIDE.md)
- [User Guide](docs/release/USER_GUIDE.md)
- [Floating Assistant Guide](docs/release/FLOATING_ASSISTANT_GUIDE.md)
- [Troubleshooting Guide](docs/release/TROUBLESHOOTING.md)
- [Backup & Restore Guide](docs/release/BACKUP_AND_RESTORE.md)

### Repository Governance
- [Contributing Guide](CONTRIBUTING.md)
- [Security Policy](SECURITY.md)

---

## U. License and Disclaimer

No `LICENSE` file currently exists in this repository. Licensing terms have not yet been added; do not assume open-source redistribution rights until the repository owner adds an explicit `LICENSE` file.

**Disclaimer:** Skydive ContentPilot AI is a local-first automation and content-creation platform (`V2 / v0.1.0-rc1`). Users remain responsible for reviewing all AI-generated content, verifying external sources, and explicitly approving high-risk desktop actions before execution.
