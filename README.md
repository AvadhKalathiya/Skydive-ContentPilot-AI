# Skydive ContentPilot AI

**Voice-Controlled Autonomous AI Desktop Assistant & Multi-Agent Content Creation Platform (V2)**

Skydive ContentPilot AI is a **local-first** Windows 11 desktop assistant and multi-agent content studio. It combines a compact, always-on-top **Tkinter floating desktop assistant** (supporting voice, text, screen observation, and permission-gated UI automation) with a **FastAPI + LangGraph (`A01`–`A08`) backend**, **Next.js 15 web dashboard**, **Ollama (`qwen2.5:1.5b`)**, **faster-whisper**, **Playwright**, and **SQLite**—with **zero mandatory paid APIs**.

---

## Table of Contents

- [A. Project Introduction](#a-project-introduction)
- [B. Features](#b-features)
- [C. Screenshots and Demo](#c-screenshots-and-demo)
- [D. Architecture](#d-architecture)
- [E. Multi-Agent Architecture (A01–A08)](#e-multi-agent-architecture-a01a08)
- [F. Autonomous Desktop Agent V2](#f-autonomous-desktop-agent-v2)
- [G. Technology Stack](#g-technology-stack)
- [H. System Requirements](#h-system-requirements)
- [I. Installation Guide (Windows 11)](#i-installation-guide-windows-11)
- [J. Configuration](#j-configuration)
- [K. How to Use](#k-how-to-use)
- [L. API Documentation](#l-api-documentation)
- [M. Security & Privacy](#m-security--privacy)
- [N. Testing & QA](#n-testing--qa)
- [O. Troubleshooting](#o-troubleshooting)
- [P. Project Directory Structure](#p-project-directory-structure)
- [Q. Roadmap](#q-roadmap)
- [R. Contributing](#r-contributing)
- [S. License](#s-license)
- [T. Acknowledgements](#t-acknowledgements)
- [Documentation](#documentation)

---

## A. Project Introduction

### What Skydive Does
Skydive ContentPilot AI bridges two local-first workflows in one unified system:
1. **Multi-Agent Content Creation Pipeline (`A01`–`A08`):** Turns a voice or text command into a researched, human-approved content package complete with LinkedIn/Instagram copy, design briefs, rendered HTML/CSS graphics, user-assisted Canva/ChatGPT asset imports, quality validation reports, and an organized export folder.
2. **Autonomous Desktop Agent V2 (`desktop/`):** Provides an always-on-top floating Windows assistant that can accept quick voice/text commands, observe the active desktop screen (only when explicitly enabled by the user), plan bounded desktop actions via local Ollama, enforce risk-based user permissions, and coordinate ContentPilot tasks without requiring the browser dashboard to stay open.

### The Problem It Solves
Creators and developers often juggle fragmented cloud tools, recurring AI API subscriptions, and repetitive copy-paste workflows across research, writing, design, and desktop apps. Skydive keeps speech recognition, LLM reasoning, task state, and file exports on your own Windows machine under explicit human approval gates.

### Why Local-First AI Matters
- **Zero Mandatory API Costs:** Core LLM inference (`Ollama` + `qwen2.5:1.5b`) and speech-to-text (`faster-whisper`) run locally with `ENABLE_CLOUD_LLM=false`, `ENABLE_PAID_SEARCH_API=false`, `ENABLE_PAID_IMAGE_API=false`, and `ENABLE_CLOUD_STORAGE=false`.
- **Privacy by Default:** Screen observation is `OFF` by default, screenshots are not persisted by default, and sensitive fields/tokens are redacted from observations and logs.
- **Human-in-the-Loop Safety:** Intent confirmation, master content approval, and `HIGH`-risk desktop action approvals are enforced before downstream execution.

---

## B. Features

Status legend:
- **Implemented:** Built and integrated in the repository.
- **Partially Implemented:** Implemented with hardware/platform caveats or optional/user-assisted steps.
- **Planned:** Documented for future work; not yet shipped as a complete standalone feature.

| # | Capability | Status | Notes |
|---|---|---|---|
| 1 | Voice commands | **Partially Implemented** | Native Windows `winmm.dll` MCI recording (`16 kHz` mono PCM WAV) works on Windows 11; live microphone quality and CPU transcription latency depend on host hardware and audio device availability. |
| 2 | Text commands | **Implemented** | First-class multiline text input in both the floating assistant (`Enter` to send, `Shift+Enter` for newline) and the Next.js dashboard. |
| 3 | Local LLM integration (Ollama) | **Implemented** | `OllamaClient` (backend) and `OllamaModelProvider` (desktop) communicate with `http://localhost:11434` with strict JSON schema validation and error reporting. |
| 4 | Qwen 2.5 1.5B | **Implemented** | Configured as the default local model (`OLLAMA_MODEL=qwen2.5:1.5b`) in `.env.example` and `backend/app/core/config.py`. |
| 5 | Faster-Whisper speech recognition | **Implemented** | Local STT via `faster-whisper` (`small`, `cpu`, `int8`) in `TranscriptionService` with `av>=11,<19` (`18.1.1`) compatibility pin. |
| 6 | Floating desktop assistant | **Implemented** | Frameless `-topmost` Tkinter overlay (`desktop/floating_assistant.py`) with animated orb, compact/expanded modes, drag support, and thread-safe UI queue. |
| 7 | Autonomous desktop observation | **Implemented** | `ScreenObservationService` using Win32 window metadata, Windows UI Automation (`uiautomation`), and on-demand `PIL.ImageGrab`; `OFF` by default. |
| 8 | Desktop UI automation | **Implemented** | `DesktopActionService` supporting window focus, UIA element click/double-click, typing into non-sensitive fields, shortcuts, scroll, and Win32 `SendInput` fallback. |
| 9 | Action planning and execution | **Implemented** | `DesktopAgentController` runs a bounded `OBSERVE → PLAN → VALIDATE → PERMISSION → ACT → VERIFY` loop with retry limits. |
| 10 | Permission-based action approval | **Implemented** | `ActionPermissionService` classifies `LOW`, `MEDIUM`, `HIGH`, and `BLOCKED` actions with single-use, expiring, SHA-256-fingerprinted approval tokens. |
| 11 | Pause, Resume, Stop | **Implemented** | Thread-safe pause/resume/cancel controls in the floating assistant and `DesktopAgentController`. |
| 12 | Live execution timeline | **Implemented** | Expandable timeline in the floating assistant showing V2 agent states and backend `A01`–`A08` workflow events via `/api/v1/tasks/{task_id}/events/list`. |
| 13 | Browser automation (Playwright) | **Implemented** | Controlled Chromium session (`backend/app/browser/`) for local HTML/CSS rendering and user-assisted Canva/ChatGPT workspaces. |
| 14 | Content research | **Implemented** | `A03` fetches public RSS/Atom feeds with HTML sanitization, prompt-injection filtering, and source URL preservation. |
| 15 | AI content generation | **Implemented** | `A04` produces a structured `MasterContentBrief` separating `verified_facts` from `ai_interpretation`. |
| 16 | Design prompt generation | **Implemented** | `A05` generates aligned Canva briefs, ChatGPT image prompts, and HTML/CSS copy. |
| 17 | HTML/CSS design rendering | **Implemented** | `A07` builds XSS-safe HTML/CSS templates (`editorial_card`, `stat_highlight`, `minimal_quote`) and renders PNG/JPEG/WEBP screenshots via Playwright Chromium. |
| 18 | Content quality checks | **Implemented** | `A08` and `OutputManager` validate research files, content files, Pillow image integrity, dimensions, and SHA-256 hashes for selected deliverables. |
| 19 | Asset management & export | **Implemented** | Sandboxed workspace (`00_Input`–`04_Final_Report`), duplicate SHA-256 detection, overwrite protection, and `quality_report.json` / `export_manifest.json` generation. |
| 20 | Task history and recovery | **Implemented** | SQLite persistence (`WAL` mode), latest active/recoverable task restoration in the floating assistant, and idempotent failed-stage retries. |
| — | Optional ComfyUI local image generation | **Partially Implemented** | Modular `ComfyUIService` (`ENABLE_COMFYUI=false` by default) exposed via `/api/v1/tasks/{task_id}/comfyui/generate`; requires external ComfyUI setup and sufficient GPU/RAM. |
| — | Native Windows installer (`.exe`/`.msi`) | **Planned** | Release packaging currently uses `scripts/package_release.py` (archive-based) and PowerShell setup scripts rather than a signed native installer. |

### Known Limitations
- **CPU-Only Inference:** On systems without CUDA (e.g., Intel Iris Xe), Ollama (`qwen2.5:1.5b`) and `faster-whisper` (`small`, `int8`) run on CPU, so inference and transcription take noticeable wall-clock time.
- **Text-Only Local LLM:** `qwen2.5:1.5b` is text-only; `DesktopAgentController` relies on Windows UI Automation trees rather than loading a separate vision-language model automatically.
- **User-Assisted External Design Platforms:** Canva and ChatGPT workflows open in a controlled browser tab for the user to log in, generate, and download assets manually—Skydive never bypasses authentication, MFA, or CAPTCHAs.
- **Windows 11 Target:** The floating assistant (`winmm.dll`, `ctypes` Win32 APIs, `uiautomation`, `.ps1` scripts) is built specifically for Windows 11.

---

## C. Screenshots and Demo

> [!NOTE]
> No pre-recorded demo video or bundled README screenshots are included in the repository yet. To add real screenshots after running the app locally, save PNG captures under `docs/screenshots/` and link them below:

| View | Suggested Path | Description |
|---|---|---|
| Floating Assistant (Idle & Expanded) | `docs/screenshots/floating-assistant.png` | Always-on-top orb, status pill, live timeline, and permission prompt |
| Dashboard Overview | `docs/screenshots/dashboard-overview.png` | Next.js light-theme workspace with voice/text command input |
| Research & Content Studio | `docs/screenshots/content-studio.png` | Verified RSS sources, `MasterContentBrief`, and human approval gate |
| Design Studio & Export | `docs/screenshots/design-studio.png` | HTML/CSS render preview, Canva/ChatGPT import, and `04_Final_Report` |

---

## D. Architecture

Skydive ContentPilot AI separates the **desktop overlay**, **web dashboard**, **API/orchestration backend**, and **local AI/browser runtimes** into clear boundaries while sharing one SQLite database and sandboxed workspace.

### High-Level System Architecture

```mermaid
flowchart TB
    User["User (Voice / Text / Approvals)"]

    subgraph Desktop["Windows 11 Floating Assistant (desktop/)"]
        UI["Tkinter Overlay (floating_assistant.py)"]
        SM["AssistantStateMachine (state_machine.py)"]
        Mic["WinMM MCI AudioRecorder (audio_recorder.py)"]
        Client["AssistantBackendClient (assistant_client.py)"]
        Controller["DesktopAgentController (desktop/agent/)"]
    end

    subgraph Frontend["Web Dashboard (frontend/)"]
        Next["Next.js 15 + TypeScript + Tailwind CSS"]
    end

    subgraph Backend["FastAPI Backend (backend/)"]
        API["FastAPI Routes (/api/v1)"]
        Services["TaskService / WorkflowRunner / OutputManager / AssetService"]
        LangGraph["LangGraph Orchestration (A01–A08)"]
        DB["SQLite (WAL Mode + Alembic)"]
        WS["Sandboxed Workspace (data/workspaces/)"]
    end

    subgraph LocalRuntimes["Local Runtimes & OS"]
        Ollama["Ollama Server (localhost:11434, qwen2.5:1.5b)"]
        Whisper["faster-whisper (small, CPU, int8)"]
        PW["Playwright Chromium"]
        UIA["Windows UI Automation & Win32 APIs"]
    end

    User --> UI
    User --> Next
    UI <--> SM
    UI --> Mic
    UI --> Client
    UI --> Controller
    Client -->|HTTP / JSON| API
    Next -->|HTTP / SSE| API
    API --> Services
    Services --> LangGraph
    Services --> DB
    Services --> WS
    LangGraph --> Ollama
    LangGraph --> Whisper
    LangGraph --> PW
    Controller -->|Observed when authorized| UIA
    Controller --> Ollama
    Controller -->|Content tasks| Client
```

---

## E. Multi-Agent Architecture (`A01`–`A08`)

The content pipeline in `backend/app/agents/` executes eight specialized logical agents coordinated via `WorkflowRunnerService` and LangGraph checkpoints:

| Agent | File | Responsibility | Inputs | Outputs | Dependencies | Workflow Position |
|---|---|---|---|---|---|---|
| **A01 — Voice Input & Transcription** | [a01_voice.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a01_voice.py) | Validates voice audio or text input and transcribes audio locally. | `command_text` or `audio_bytes`, `filename`, `content_type`, `language_hint` | `AgentResult` with `transcript`, `language`, `requires_user_correction` | `TranscriptionService` (`faster-whisper`, `av`) | Step 1: Input capture |
| **A02 — Intent Understanding** | [a02_intent.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a02_intent.py) | Extracts structured `ContentTaskSpec` (niche, region, deliverables, etc.) and flags missing info. | `task_id`, `command_text`, `Settings` | `AgentResult` (`waiting_for_user`) with `specification`, `missing_fields`, `clarification_question` | `IntentService`, `OllamaClient` | Step 2: Intent extraction (human confirmation gate) |
| **A03 — Trend Research** | [a03_research.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a03_research.py) | Fetches public RSS/Atom feeds, strips HTML/injection patterns, and synthesizes candidate topics. | `task_id`, `ContentTaskSpec`, `task_dir`, optional `rss_fetcher` | `ResearchOutput` (`research.json`, `sources.json`, `topic_analysis.json`, `research_report.md`) | `httpx`, `xml.etree.ElementTree` | Step 3: Public-source research |
| **A04 — Analysis & Content Generation** | [a04_content.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a04_content.py) | Synthesizes research into a `MasterContentBrief` separating `verified_facts` from `ai_interpretation`. | `ContentTaskSpec`, `ResearchOutput`, `task_dir` | `MasterContentBrief` (`master_content.md`, `linkedin_post.md`, `instagram_caption.md`) | `OllamaClient` | Step 4: Content drafting (human approval gate) |
| **A05 — Design Prompt Agent** | [a05_design_prompts.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a05_design_prompts.py) | Generates aligned Canva briefs, ChatGPT image prompts, and HTML/CSS copy using brand settings. | `MasterContentBrief`, `BrandSettingsSchema`, `task_dir` | `DesignPromptsOutput` (`02_Content/design_prompts.md`) | `OllamaClient` | Step 5: Design prompt preparation |
| **A06 — Design Workflow Controller** | [a06_workflow_controller.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a06_workflow_controller.py) | Initializes and tracks truthful statuses for Canva, ChatGPT, and HTML/CSS design workflows. | `task_id`, `content_approved`, `existing_statuses` | `DesignWorkflowStateItem` map (`waiting_for_user`, `in_progress`, `completed`, `skipped`) | Requires `content_approved=True` | Step 6a: Design coordination |
| **A07 — HTML/CSS Design Agent** | [a07_html_css.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a07_html_css.py) | Generates XSS-safe HTML/CSS cards (`editorial_card`, `stat_highlight`, `minimal_quote`) and renders screenshots. | `HtmlCssContentSchema`, `BrandSettingsSchema`, dimensions, template ID | `design.html`, `style.css`, `html_css_design.{png,jpeg,webp}`, `HtmlCssRenderOutput` | Playwright Chromium, Pillow | Step 6b: Automated local rendering |
| **A08 — Quality & Export Agent** | [a08_quality_export.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a08_quality_export.py) | Validates research, content, and selected/required design assets via Pillow & SHA-256 and writes final reports. | `task_id`, `task_dir` (and selected deliverables via `OutputManager`) | `QualityReportOutput` (`04_Final_Report/quality_report.json`, `export_manifest.json`) | Pillow, `hashlib`, `OutputManager` | Step 7: Quality validation & export |

---

## F. Autonomous Desktop Agent V2

The `desktop/agent/` package powers desktop-level reasoning and UI automation while reusing the ContentPilot backend for content tasks.

### Execution Loop (`DesktopAgentController`)

```mermaid
flowchart LR
    O["1. OBSERVE<br/>(ScreenObservationService)"] --> P["2. PLAN<br/>(OllamaModelProvider)"]
    P --> V["3. VALIDATE<br/>(Pydantic ActionPlan)"]
    V --> Perm["4. PERMISSION<br/>(ActionPermissionService)"]
    Perm -->|Approved| A["5. ACT<br/>(DesktopActionService)"]
    Perm -->|Denied / Expired| Stop["Stop / Report"]
    A --> Ver["6. VERIFY<br/>(UIA / State Check)"]
    Ver -->|More steps &lt;= max| O
    Ver -->|Done| Done["Completed / Summary"]
```

### Core V2 Modules

| Module | Path | Responsibility |
|---|---|---|
| **Schemas & States** | [schemas.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/desktop/agent/schemas.py) | Defines `AgentStateV2` (`IDLE`, `LISTENING`, `UNDERSTANDING`, `OBSERVING_SCREEN`, `PLANNING`, `EXECUTING`, `AWAITING_PERMISSION`, `VERIFYING`, `COMPLETED`, `FAILED`, `CANCELLED`), `RiskLevel`, `ActionSpec`, `ActionResult`, `PermissionRequest`, and `ApprovalToken`. |
| **Screen Observation** | [screen_observation.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/desktop/agent/screen_observation.py) | Disabled by default (`OFF`). When authorized, inspects foreground Win32 windows, bounded UIA element trees, and optional on-demand screenshots (not saved to disk by default), redacting passwords/OTPs/PINs/CVVs. |
| **Desktop Action Engine** | [action_engine.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/desktop/agent/action_engine.py) | Executes `focus_window`, `click`, `double_click`, `type_text`, `shortcut`, `scroll`, and `wait` via UI Automation patterns (with Win32 `SendInput` fallback) and returns structured `ActionResult` records. |
| **Permission Service** | [permission_service.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/desktop/agent/permission_service.py) | Centralized gatekeeper for every desktop action. Defaults to deny if risk is missing or uncertain. |
| **Model Provider** | [model_provider.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/desktop/agent/model_provider.py) | Local-only `OllamaModelProvider` (`qwen2.5:1.5b`) with RAM preflight checks, Ollama health checks, structured JSON parsing, and detailed HTTP error reporting. |
| **Agent Controller** | [controller.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/desktop/agent/controller.py) | Runs the bounded `OBSERVE → PLAN → VALIDATE → PERMISSION → ACT → VERIFY` loop, enforces max actions/retries, handles pause/cancel, and delegates content requests to ContentPilot APIs. |

### Risk Classification & Approval Tokens
- **`LOW`:** Read-only observation, tab navigation, non-submitting input (auto-allowed within an authorized task).
- **`MEDIUM`:** Non-sensitive search submission, local draft edits, folder/file creation (logged; configurable confirmation policy).
- **`HIGH`:** Deleting files, sending emails/messages, publishing social content, external form submission, payments, security changes, software installs (always requires explicit user confirmation).
- **`BLOCKED`:** CAPTCHA/MFA/auth bypass, arbitrary shell/Python execution, hidden destructive actions (never permitted).
- **Approval Security:** `HIGH`-risk approvals issue a **single-use**, **expiring** `ApprovalToken` bound to a SHA-256 **action fingerprint** (action type + target + parameters). Any target or parameter change invalidates the token.

---

## G. Technology Stack

Verified from [backend/pyproject.toml](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/pyproject.toml), [backend/requirements.txt](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/requirements.txt), and [frontend/package.json](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/frontend/package.json):

| Category | Technologies & Verified Versions |
|---|---|
| **Frontend** | Next.js (`^15.1.0`), React (`^19.0.0`), TypeScript (`^5.7.2`), Tailwind CSS (`^3.4.16`), `lucide-react` (`^0.468.0`) |
| **Backend** | Python (`>=3.11`, host `3.14.2`), FastAPI (`>=0.109.0`), Uvicorn (`>=0.27.0`), Pydantic (`>=2.6.0`), `pydantic-settings` (`>=2.2.0`), `python-multipart` (`>=0.0.6`), `httpx` (`>=0.27.0`) |
| **Desktop & Windows Automation** | Tkinter (Python stdlib), `winmm.dll` MCI (`ctypes`), `uiautomation` (`>=2.0.18`), Pillow (`>=10.0.0`) |
| **AI / LLM** | Ollama (`http://localhost:11434`), `qwen2.5:1.5b` (default local model) |
| **Speech Processing** | `faster-whisper` (`>=1.0.3`), `av` (`>=11,<19`, pinned to `<19` for PyAV compatibility) |
| **Workflow Orchestration** | `langgraph` (`>=0.2.0`) |
| **Browser Automation** | Playwright (Python runtime + Chromium; `@playwright/test` `^1.50.0` in frontend) |
| **Database** | SQLite (`WAL` mode), SQLAlchemy (`>=2.0.25`), Alembic (`>=1.13.1`) |
| **Testing & Tooling** | `pytest` (`>=8.0.0`), `pytest-asyncio` (`>=0.23.0`), Vitest (`^2.1.8`), `@testing-library/react` (`^16.1.0`), ESLint (`^9.17.0`) |

---

## H. System Requirements

Verified against the tested Windows 11 development host ([docs/phase-12/live_host_acceptance_report.md](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/docs/phase-12/live_host_acceptance_report.md)):

| Requirement | Verified Host / Recommended Baseline |
|---|---|
| **Operating System** | **Windows 11** (desktop assistant, `winmm.dll`, `uiautomation`, and PowerShell scripts target Windows) |
| **Python** | Python `3.11+` (tested on `3.14.2`) |
| **Node.js & npm** | Node.js `20+` / `22+` (tested on `v22.19.0`, `npm 10.9.3`) |
| **RAM** | **16 GB RAM recommended** (host tested at `15.69 GB`; running FastAPI + Next.js + Ollama + Whisper + Chromium concurrently requires careful memory headroom) |
| **CPU & GPU** | Multi-core x64 CPU (tested on 12th Gen Intel Core i5-12500H + Intel Iris Xe, **no CUDA**; CPU-only mode works for `qwen2.5:1.5b` and `faster-whisper` `int8`) |
| **Ollama** | Local Ollama installed and running on `http://localhost:11434` with `qwen2.5:1.5b` pulled |
| **Internet Access** | Required for initial dependency/model downloads (`pip`, `npm`, `ollama pull`, Hugging Face Whisper weights), live RSS research (`A03`), and optional Canva/ChatGPT browser workflows; **not** required for offline local UI/LLM/HTML-CSS testing once cached |

---

## I. Installation Guide (Windows 11)

1. **Clone the repository:**
   ```powershell
   git clone <your-repository-url>
   cd "Skydive ContentPilot AI"
   ```

2. **Install Ollama and pull the default model:**
   Download Ollama for Windows from [https://ollama.com](https://ollama.com), then run:
   ```powershell
   ollama pull qwen2.5:1.5b
   ```
   *(If Ollama is not already running as a background service, start it with `ollama serve`.)*

3. **Run the automated Windows setup script** ([scripts/install.ps1](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/scripts/install.ps1)):
   This creates `.env` from `.env.example`, creates `data/` directories, sets up `backend\.venv`, installs `backend\requirements.txt`, runs `alembic upgrade head`, installs `frontend` npm packages, builds Next.js, and runs `scripts\doctor.py`:
   ```powershell
   .\scripts\install.ps1
   ```

4. **Install Playwright Chromium (if not already cached):**
   ```powershell
   .\backend\.venv\Scripts\python.exe -m playwright install chromium
   ```

5. **Run system diagnostics:**
   ```powershell
   .\backend\.venv\Scripts\python.exe scripts\doctor.py
   ```

6. **Start the backend and frontend:**
   ```powershell
   .\scripts\start.ps1
   ```
   This launches FastAPI (`http://127.0.0.1:8000`) and Next.js (`http://127.0.0.1:3000/dashboard`).

7. **Start the floating desktop assistant:**
   ```powershell
   .\scripts\start_assistant.ps1
   ```

---

## J. Configuration

Copy `.env.example` to `.env` (handled automatically by `scripts/install.ps1`). Never commit `.env` or personal credentials.

Verified variables from [.env.example](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/.env.example) and [backend/app/core/config.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/core/config.py):

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Application environment mode |
| `APP_HOST` | `127.0.0.1` | FastAPI bind host |
| `APP_PORT` | `8000` | FastAPI bind port |
| `FRONTEND_ORIGIN` | `http://127.0.0.1:3000` | Allowed CORS origin for the Next.js UI |
| `DATABASE_URL` | `sqlite:///./data/database/contentpilot.db` | SQLite database connection string |
| `WORKSPACE_ROOT` | `./data/workspaces` | Root directory for sandboxed task folders |
| `TEMP_ROOT` | `./data/temp` | Temporary uploads and audio staging directory |
| `BACKUP_ROOT` | `./data/backups` | Backup archive directory used by `scripts/backup.py` |
| `LLM_PROVIDER` | `ollama` | Local LLM provider (`ollama` or `mock` for tests) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama HTTP API base URL |
| `OLLAMA_MODEL` | `qwen2.5:1.5b` | Local Ollama model tag |
| `LLM_TEMPERATURE` | `0.3` | Sampling temperature for structured generation |
| `LLM_TIMEOUT_SECONDS` | `120` | Request timeout for Ollama generation |
| `STT_PROVIDER` | `faster_whisper` | Local speech-to-text provider |
| `STT_MODEL_SIZE` | `small` | Whisper model size (`small` by default) |
| `STT_DEVICE` | `cpu` | Execution device (`cpu`) |
| `STT_COMPUTE_TYPE` | `int8` | Quantization compute type (`int8`) |
| `AUDIO_TEMP_RETENTION_MINUTES` | `60` | Temporary audio cleanup retention |
| `PLAYWRIGHT_HEADLESS` | `false` | Run Playwright visible (`false`) for user-assisted Canva/ChatGPT |
| `BROWSER_PROFILE_DIR` | `./data/browser_profiles/private_local_profile` | Persistent local Chromium profile directory |
| `MAX_UPLOAD_MB` | `20` | Maximum upload size for audio/asset files |
| `ENABLE_CLOUD_LLM` | `false` | Keeps cloud LLM APIs disabled |
| `ENABLE_PAID_SEARCH_API` | `false` | Keeps paid search APIs disabled |
| `ENABLE_PAID_IMAGE_API` | `false` | Keeps paid image APIs disabled |
| `ENABLE_CLOUD_STORAGE` | `false` | Keeps cloud storage disabled |

---

## K. How to Use

1. **Launch Skydive:** Run `.\scripts\start.ps1` and `.\scripts\start_assistant.ps1`. The floating orb appears on your desktop with status `Ready`.
2. **Give a Voice Command:** Click the floating orb or **Mic** button, speak your command (e.g., *"Research trending AI agent topics in India and prepare a LinkedIn post"*), and click **Stop** to transcribe via `faster-whisper`.
3. **Give a Text Command:** Type into the assistant's text bar and press `Enter` (`Shift+Enter` for a newline) — works independently of the microphone.
4. **Confirm User Intent:** Review the extracted `ContentTaskSpec` (niche, region, audience, selected design deliverables) and confirm it before research starts.
5. **Observe the Desktop (Optional):** Toggle **Screen: ON** explicitly in the assistant UI when you want `DesktopAgentController` to inspect the active window via UI Automation. It stays **OFF** by default.
6. **Execute a Desktop Action:** Enter a desktop instruction (e.g., focusing or typing in a local app). The controller observes, plans with Ollama, validates, and executes verified steps.
7. **Approve or Reject Permissions:** For `HIGH`-risk actions, review the permission prompt (exact action, target, reason, risk level) and choose **Approve Once**, **Reject**, or **Cancel Task**.
8. **Pause, Resume, or Stop:** Use **Pause**, **Resume**, or **Stop** at any time to halt new actions safely without corrupting state.
9. **Run Research & Content Generation:** ContentPilot runs `A03` (public RSS/Atom research) and `A04` (`MasterContentBrief`) plus `A05` (design prompts), streaming live stage updates to the assistant.
10. **Review & Approve Content:** Click **Review & Approve in Dashboard** to open the exact task in `http://127.0.0.1:3000/content-studio?taskId=<id>`, inspect/edit the draft, and explicitly approve it.
11. **Select & Complete Design Deliverables:** Choose one or more of `canva_design`, `chatgpt_image`, and `html_css_design`. HTML/CSS renders automatically via `A07`; Canva and ChatGPT open user-assisted browser tabs so you can generate, download, and import the image.
12. **Export Final Output:** Trigger **Export** (`A08` + `OutputManager`) to validate all selected deliverables and write `04_Final_Report/quality_report.json` and `export_manifest.json`.
13. **Review Task History:** Browse past tasks, files, and quality reports in the dashboard's **Project History** view, or let the floating assistant restore the latest active/recoverable task on restart.

---

## L. API Documentation

All endpoints are served by FastAPI in [backend/app/api/routes/v1.py](file:///D:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/api/routes/v1.py) under the `/api/v1` prefix (interactive Swagger UI is available at `http://127.0.0.1:8000/docs` when running).

| Group | Method | Endpoint | Purpose |
|---|---|---|---|
| **System** | `GET` | `/api/v1/system/preflight` | Run startup preflight checks (DB, workspace, Ollama, etc.) |
| **System** | `GET` | `/api/v1/health` | Backend, Ollama, and STT health status |
| **Voice** | `POST` | `/api/v1/voice/transcribe` | Transcribe uploaded audio bytes locally with `faster-whisper` |
| **Projects** | `GET` | `/api/v1/projects` | List projects (auto-ensures default project) |
| **Projects** | `POST` | `/api/v1/projects` | Create a new project workspace |
| **Projects** | `GET` | `/api/v1/projects/{project_id}` | Get project details |
| **Tasks** | `GET` | `/api/v1/tasks` | List tasks (optional `project_id` filter) |
| **Tasks** | `POST` | `/api/v1/tasks` | Create a task and extract intent (`A02`) |
| **Tasks** | `POST` | `/api/v1/projects/{project_id}/tasks` | Create a task scoped to a specific project |
| **Tasks** | `GET` | `/api/v1/tasks/{task_id}` | Get task status, specification, and metadata |
| **Tasks** | `POST` | `/api/v1/tasks/{task_id}/confirm-intent` | Confirm/update `ContentTaskSpec` and deliverables |
| **Events** | `GET` | `/api/v1/tasks/{task_id}/events/list` | Poll structured workflow events for a task |
| **Events** | `GET` | `/api/v1/tasks/{task_id}/events` | Server-Sent Events (SSE) stream of task events |
| **Settings** | `GET` | `/api/v1/settings` | Get `BrandSettingsSchema` |
| **Settings** | `PUT` | `/api/v1/settings` | Update `BrandSettingsSchema` |
| **Workflow** | `POST` | `/api/v1/tasks/{task_id}/run-research` | Execute `A03` research, `A04` content, and `A05` design prompts |
| **Workflow** | `POST` | `/api/v1/tasks/{task_id}/approve-content` | Human approval gate for `MasterContentBrief`; initializes `A06` |
| **Workflow** | `GET` | `/api/v1/tasks/{task_id}/research` | Retrieve research report, sources, and findings |
| **Workflow** | `GET` | `/api/v1/tasks/{task_id}/content` | Retrieve latest `MasterContentBrief` version |
| **Workflow** | `PUT` | `/api/v1/tasks/{task_id}/content` | Save edited content as a new version (`awaiting_approval`) |
| **Workflow** | `GET` | `/api/v1/tasks/{task_id}/design-prompts` | Retrieve generated Canva, ChatGPT, and HTML/CSS prompts |
| **Creative** | `GET` | `/api/v1/creative/status` | Check HTML/CSS renderer and optional ComfyUI availability |
| **Creative** | `POST` | `/api/v1/tasks/{task_id}/html-design/render` | Render local HTML/CSS design (`A07`) via Playwright |
| **Creative** | `POST` | `/api/v1/tasks/{task_id}/comfyui/generate` | Generate optional local image via ComfyUI (if enabled) |
| **Assets** | `POST` | `/api/v1/tasks/{task_id}/assets/import` | Import and validate Canva/ChatGPT image assets |
| **Assets** | `GET` | `/api/v1/tasks/{task_id}/assets` | List imported/rendered task assets |
| **Assets** | `GET` | `/api/v1/tasks/{task_id}/assets/{asset_id}/preview` | Serve validated asset or preview thumbnail |
| **Assets** | `GET` | `/api/v1/tasks/{task_id}/files` | List files in the task's sandboxed directory |
| **Design Workflows** | `GET` | `/api/v1/tasks/{task_id}/design-workflows` | List statuses of `canva`, `chatgpt`, and `html_css` workflows |
| **Design Workflows** | `POST` | `/api/v1/tasks/{task_id}/design-workflows/{workflow_type}/skip` | Explicitly skip a design workflow (`canva`, `chatgpt`, `html_css`) |
| **Browser** | `POST` | `/api/v1/tasks/{task_id}/browser/start` | Start controlled Playwright browser session |
| **Browser** | `GET` | `/api/v1/tasks/{task_id}/browser/tabs` | List open browser tabs for the task |
| **Browser** | `POST` | `/api/v1/tasks/{task_id}/browser/tabs/open` | Open `canva`, `chatgpt`, or `local_preview` tab |
| **Browser** | `POST` | `/api/v1/tasks/{task_id}/browser/stop` | Stop controlled Playwright browser session |
| **Export** | `POST` | `/api/v1/tasks/{task_id}/export` | Run `A08` & `OutputManager` export for selected deliverables |
| **Export** | `GET` | `/api/v1/tasks/{task_id}/quality-report` | Retrieve `quality_report.json` |

---

## M. Security & Privacy

- **Screen Observation OFF by Default:** `ScreenObservationService` refuses to inspect windows or capture screenshots unless explicitly enabled by the user. Screenshots are kept in memory only and not persisted by default.
- **Sensitive Data & Log Redaction:** Password, OTP, PIN, CVV, and authentication fields are redacted in `ScreenObservationService`. `desktop/logging_config.py` applies `SensitiveDataFilter` and rotates logs at `1 MB` with `3` backups (`data/logs/desktop_assistant.log`), never logging audio bytes or raw screenshots.
- **Single-Use Fingerprinted Approvals:** `ActionPermissionService` binds every `HIGH`-risk approval to a SHA-256 fingerprint of the action, target, and parameters, with expiration and single-use consumption.
- **Never-Bypass Policy:** CAPTCHA, MFA, login walls, and OS access controls are never bypassed; `BLOCKED` actions are rejected unconditionally.
- **Filesystem Sandboxing:** `WorkspaceManager` validates that all reads, imports, and exports remain inside `WORKSPACE_ROOT` / `TEMP_ROOT`, protecting against path traversal (`CWE-22`).
- **Prompt Injection Defense:** `A03` (`sanitize_untrusted_text`) strips HTML tags and neutralizes common prompt-injection phrases from external RSS/Atom feeds.
- **Zero Paid APIs:** Cloud LLMs, paid search, paid image APIs, and cloud storage are disabled by default.

---

## N. Testing & QA

Run automated tests from the repository root (`D:\MY PROJECTS\Skydive ContentPilot AI`):

```powershell
# 1. Backend unit & integration tests
.\backend\.venv\Scripts\python.exe -m pytest backend/tests

# 2. Desktop assistant & Autonomous Agent V2 tests
.\backend\.venv\Scripts\python.exe -m pytest desktop/tests

# 3. Frontend unit tests, lint, TypeScript check, and production build
Push-Location frontend
npm test
npm run lint
npx tsc --noEmit
npm run build
Pop-Location

# 4. System diagnostics (Ollama, Whisper, Playwright, SQLite, Workspace)
.\backend\.venv\Scripts\python.exe scripts\doctor.py

# 5. Live Windows QA suite (requires live Windows 11 desktop + Ollama)
.\backend\.venv\Scripts\python.exe scripts\live_qa_desktop.py
```

*(Note: Mocked unit/integration suites in `backend/tests` and `desktop/tests` run deterministically without live audio hardware; `scripts/live_qa_desktop.py` validates live Windows host behavior separately.)*

---

## O. Troubleshooting

| Symptom | Likely Cause | Resolution |
|---|---|---|
| `Ollama service ... 404 Not Found` on `/api/generate` | `OLLAMA_MODEL` in `.env` does not match any locally pulled Ollama model (e.g. `qwen2.5:3b` vs `qwen2.5:1.5b`). | Run `ollama list` to check installed models, pull `ollama pull qwen2.5:1.5b`, and verify `OLLAMA_MODEL=qwen2.5:1.5b` in `.env`. |
| `ollama serve` fails with `bind: Only one usage of each socket address` | Ollama is already running in the background on port `11434`. | Do not start a second instance; verify with `Invoke-RestMethod http://localhost:11434/api/tags`. |
| `TypeError: open() got an unexpected keyword argument 'metadata_errors'` | `faster-whisper` `1.2.1` is incompatible with PyAV `19.x`. | Ensure `av>=11,<19` (e.g., `av==18.1.1`) is installed in `backend\.venv` via `pip install -r backend\requirements.txt`. |
| `Failed to save recorded audio: The specified device is not open or is not recognized by MCI` | No active Windows recording device or MCI session contention. | Check Windows microphone privacy/input settings, or use the floating assistant's **Text Command** input (`Enter` to submit). |
| Slow transcription or LLM inference on CPU | Running `faster-whisper` (`small`) and `qwen2.5:1.5b` on CPU without CUDA. | Close heavy background apps to free RAM, keep `STT_COMPUTE_TYPE=int8`, and allow up to `LLM_TIMEOUT_SECONDS=120`. |
| HTML/CSS render fails to find Chromium | Playwright Chromium binary is missing. | Run `.\backend\.venv\Scripts\python.exe -m playwright install chromium`. |

---

## P. Project Directory Structure

```text
Skydive ContentPilot AI/
├── backend/
│   ├── alembic/                    # SQLite database migrations
│   ├── app/
│   │   ├── agents/                 # A01–A08 logical agents
│   │   ├── api/routes/v1.py        # FastAPI /api/v1 endpoints
│   │   ├── browser/                # Playwright browser & workspace coordinator
│   │   ├── core/                   # Config, DB engine, startup preflight
│   │   ├── models/                 # SQLAlchemy ORM models
│   │   ├── schemas/                # Pydantic API & agent schemas
│   │   ├── services/               # Task, WorkflowRunner, OutputManager, Asset, LLM, STT
│   │   ├── workflows/              # LangGraph workflow definition
│   │   └── main.py                 # FastAPI app entrypoint
│   ├── tests/                      # Backend pytest suite
│   ├── pyproject.toml
│   └── requirements.txt
├── desktop/
│   ├── agent/                      # V2 Autonomous Agent (controller, UIA, permissions, Ollama)
│   ├── tests/                      # Desktop pytest suite
│   ├── assistant_client.py         # HTTPX client for FastAPI backend
│   ├── audio_recorder.py           # Windows winmm.dll MCI WAV recorder
│   ├── floating_assistant.py       # Tkinter always-on-top desktop overlay
│   ├── logging_config.py           # Rotating redacted logger (1 MB x 3)
│   ├── startup_manager.py          # Opt-in Windows Startup shortcut manager
│   └── state_machine.py            # Thread-safe V1/V2 assistant state machine
├── frontend/
│   ├── src/app/                    # Next.js App Router pages (dashboard, content-studio, etc.)
│   ├── src/components/             # UI components
│   ├── tests/                      # Vitest & Playwright E2E tests
│   └── package.json
├── scripts/
│   ├── install.ps1                 # Windows automated setup
│   ├── start.ps1                   # Launch FastAPI + Next.js
│   ├── start_assistant.ps1         # Launch floating desktop assistant
│   ├── doctor.py                   # System & runtime diagnostics
│   ├── live_qa_desktop.py          # Live Windows QA verification
│   ├── backup.py / restore.py      # SQLite & workspace backup/restore
│   └── package_release.py          # Release archive packager
├── docs/
│   ├── specifications/             # Core product, architecture, agent, DB & QA specs
│   ├── phase-1/                    # Phase 1 audits, PRD, and architecture plans
│   ├── phase-9/                    # Final engineering audit report
│   ├── phase-12/                   # Live host acceptance report
│   └── release/                    # Installation, user, backup, and release guides
├── data/                           # Local SQLite DB, workspaces, temp, logs, backups (gitignored)
├── .env.example                    # Environment configuration template
├── CONTRIBUTING.md                 # Contribution workflow and local-first rules
├── SECURITY.md                     # Built-in safety controls & vulnerability reporting
└── README.md
```

---

## Q. Roadmap

- **Stabilization & Packaging:** Add a signed Windows desktop installer/wrapper while keeping the local FastAPI + Next.js + Tkinter architecture intact.
- **Expanded Live QA:** Broaden automated hardware-level microphone and UIA smoke-test coverage across diverse Windows 11 audio/display setups.
- **Optional Local Vision / ComfyUI:** Support opt-in local image/vision models when sufficient GPU VRAM is detected, without auto-loading heavy models on CPU-only machines.

---

## R. Contributing

1. Fork the repository and create a feature branch (`git checkout -b feat/your-change`).
2. Keep changes local-first: do not introduce mandatory paid APIs, cloud fallbacks, or auth/CAPTCHA bypasses.
3. Add regression tests for any bug fixes or new capabilities.
4. Run the verification commands in [N. Testing & QA](#n-testing--qa) and confirm all checks pass before opening a pull request.

---

## S. License

> [!IMPORTANT]
> **No `LICENSE` file currently exists in this repository.** Before distributing or accepting external contributions as open-source software, add an explicit `LICENSE` file (such as MIT or Apache-2.0) to the project root and update this section accordingly.

---

## T. Acknowledgements

Built on open-source and local-first tooling:
- [FastAPI](https://fastapi.tiangolo.com/) & [Pydantic](https://docs.pydantic.dev/)
- [Next.js](https://nextjs.org/) & [Tailwind CSS](https://tailwindcss.com/)
- [LangGraph](https://www.langchain.com/langgraph)
- [Ollama](https://ollama.com/) & [Qwen 2.5](https://qwenlm.github.io/)
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- [Playwright](https://playwright.dev/)
- [SQLAlchemy](https://www.sqlalchemy.org/) & [Alembic](https://alembic.sqlalchemy.org/)
- [Python-UIAutomation-for-Windows](https://github.com/yinkaisheng/Python-UIAutomation-for-Windows)

---

## Documentation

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

### Repository Guides
- [Contributing Guide](CONTRIBUTING.md)
- [Security Policy](SECURITY.md)
