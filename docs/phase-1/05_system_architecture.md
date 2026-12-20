# Phase 1 — System Architecture

**Product:** Skydive ContentPilot AI (V1 Local-First MVP)  
**Architecture Style:** Modular Monolith with Stateful LangGraph Orchestration  
**Target Host:** Windows 11, CPU-only (`i5-12500H`), 15.69 GB RAM

---

## 1. High-Level System Architecture

Skydive ContentPilot AI runs as a local-first web application on `127.0.0.1` comprising a Next.js frontend, a FastAPI backend, a single LangGraph workflow engine, local AI runtimes (`Ollama` and `faster-whisper`), Playwright browser automation, SQLite metadata storage, and a sandboxed local filesystem workspace.

```mermaid
flowchart TB
    U["User (Desktop Browser)"] --> FE["Next.js + TypeScript + Tailwind UI (:3000)"]
    FE -->|"REST /api/v1 + Multipart Upload"| API["FastAPI Backend (:8000)"]
    API -->|"SSE /api/v1/tasks/{id}/events"| FE

    API --> SVC["Application Services Layer"]
    SVC --> LG["LangGraph Orchestrator (Single Graph)"]

    LG --> STT["faster-whisper (CPU int8)"]
    LG --> OL["Ollama Local LLM (:11434)"]
    LG --> RES["Research Service (RSS + Playwright)"]
    LG --> CTRL["Design Workflow Controller (Playwright)"]
    LG --> RENDER["HTML/CSS Renderer (Playwright + Pillow)"]

    CTRL --> CANVA["Canva Tab (User-Assisted)"]
    CTRL --> GPT["ChatGPT Tab (User-Assisted)"]

    SVC --> DB[("SQLite + WAL (contentpilot.db)")]
    LG --> CKPT[("LangGraph SQLite Checkpointer")]
    SVC --> FS[("Local Workspace Filesystem")]
```

---

## 2. Component Architecture

```mermaid
flowchart LR
    subgraph Frontend["frontend/src/"]
        Pages["App Router Pages (8 Views)"]
        Hooks["useRecorder, useTask, useTaskEvents (SSE)"]
        Client["Typed API Client (lib/api.ts)"]
        Pages --> Hooks --> Client
    end

    subgraph Backend["backend/app/"]
        Routes["API Routes (/api/v1/*)"]
        Services["Task, Voice, Research, Content, Design, Asset, Export"]
        Graph["LangGraph Workflow + A01-A08 Nodes"]
        Repos["SQLAlchemy Repositories"]
        Storage["WorkspaceManager + FileValidator (Pillow)"]
        Browser["Playwright BrowserManager + TabRegistry"]

        Routes --> Services
        Services --> Graph
        Services --> Repos
        Services --> Storage
        Graph --> Services
        Graph --> Browser
    end

    Client --> Routes
```

---

## 3. Frontend Architecture
- **Stack:** Next.js (App Router under `frontend/src/app/`), TypeScript, Tailwind CSS.
- **Light Theme Tokens:** `#F7F9FC` background, `#FFFFFF` cards, `#2563EB` primary accent, `#172033` main text, `#64748B` secondary text, `#E2E8F0` border.
- **Routes:** `/dashboard`, `/voice`, `/research`, `/content-studio`, `/design-studio`, `/assets`, `/history`, `/settings` (plus task-scoped state via query/route params).
- **State & Real-Time Updates:** Server-backed SQLite state is the single source of truth. Long-running stages stream progress via **Server-Sent Events (SSE)** (`GET /api/v1/tasks/{id}/events`) with automatic polling fallback.

---

## 4. Backend & AI Orchestration Architecture
- **Stack:** Python + FastAPI + Pydantic v2. Thin routes delegate to Application Services (`backend/app/services/`).
- **Sequential AI Execution (Hardware-Aware):** Because the host has 15.69 GB RAM and no CUDA GPU, `faster-whisper` (`small`, `int8`, CPU) and `Ollama` (`qwen2.5:3b`, `Q4_K_M`) are invoked **sequentially** inside background task execution (`asyncio` / worker thread) so they do not exhaust RAM concurrently.
- **LangGraph Orchestration:** One `StateGraph` (`ContentWorkflowState`) coordinates logical agents `A01`–`A08` with explicit `interrupt` / approval checkpoints before Research (intent confirmation) and before Design Workflows (content approval).

### Agent Workflow Diagram

```mermaid
flowchart TD
    S["Start: Voice or Text Input"] --> A01["A01: Voice Transcription (faster-whisper)"]
    A01 --> A02["A02: Intent Extraction (Ollama + Pydantic)"]
    A02 --> C1{"Intent Confirmed?"}
    C1 -->|"Clarify / Edit"| A02
    C1 -->|"Confirmed"| A03["A03: Trend Research (RSS + Playwright)"]
    A03 --> A04["A04: Analysis & Master Brief (Ollama)"]
    A04 --> A05["A05: Design Prompts (Ollama)"]
    A05 --> C2{"Master Brief Approved?"}
    C2 -->|"Edit / Regenerate"| A04
    C2 -->|"Approved"| A06["A06: Launch Three Design Workflows"]
    A06 --> T1["Tab 1: Canva (Waiting for User)"]
    A06 --> T2["Tab 2: ChatGPT (Waiting for User)"]
    A06 --> A07["A07: Local HTML/CSS + Playwright PNG"]
    T1 --> IMP["Asset Import & Pillow Validation"]
    T2 --> IMP
    A07 --> IMP
    IMP --> A08["A08: Quality Report & Project Export"]
```

---

## 5. Data Flow & Communication
1. **Frontend ↔ Backend:** JSON over HTTP (`/api/v1/*`), `multipart/form-data` for audio/image uploads, SSE (`text/event-stream`) for `workflow_events`.
2. **Agent ↔ State:** Agents communicate strictly via typed Pydantic models serialized into `ContentWorkflowState`. Agents never write raw SQL or construct arbitrary filesystem paths.
3. **Database Communication:** Short-lived SQLAlchemy sessions (`SQLite` with `PRAGMA foreign_keys=ON` and `WAL` mode). Transactions never remain open during Ollama inference, Playwright navigation, or file uploads.
4. **Integration Architecture:** External/local tools (`OllamaClient`, `WhisperService`, `PlaywrightManager`, `RSSFetcher`) sit behind service interfaces so mocked providers can be swapped in via `LLM_PROVIDER=mock` / `STT_PROVIDER=mock` for zero-cost CI testing.

### Data Flow Diagram

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Next.js UI
    participant API as FastAPI
    participant LG as LangGraph
    participant DB as SQLite
    participant FS as Workspace FS

    U->>FE: Speak or type command
    FE->>API: POST /api/v1/voice/transcribe
    API->>FS: Save temp audio
    API-->>FE: Transcript text
    U->>FE: Confirm Intent
    FE->>API: POST /api/v1/tasks/{id}/confirm-intent
    API->>DB: Save task_inputs & approval
    API->>LG: Resume graph (Research -> Content -> Prompts)
    LG->>DB: Persist sources, findings, content_outputs
    LG-->>FE: SSE event (content.generated)
    U->>FE: Approve Master Brief
    FE->>API: POST /api/v1/tasks/{id}/approve-content
    API->>LG: Resume graph (A06 + A07)
    LG->>FS: Render design.html, style.css, html_css_design.png
    U->>FE: Upload Canva & ChatGPT PNGs
    FE->>API: POST /api/v1/tasks/{id}/assets/import
    API->>FS: Atomic temp write -> Pillow verify -> move
    API->>DB: Insert assets & asset_validations
    API->>FS: Write 04_Final_Report/*.json
```

---

## 6. File Storage, Error Handling & Security Boundaries
- **File Storage:** Configurable `WORKSPACE_ROOT` (`./data/workspaces`). Task files live under `projects/project_<id>/tasks/task_<id>/` (`00_Input/`, `01_Research/`, `02_Content/`, `03_Designs/`, `04_Final_Report/`, `99_Temp/`).
- **Error Handling & Recovery:** Bounded retries (max 2–3) for malformed LLM JSON or transient network timeouts; zero automatic retries for external user-assisted tabs; resumable from last LangGraph checkpoint on backend restart.
- **Security Boundaries:**
  - Services bind to `127.0.0.1` only.
  - LLM output is treated as untrusted data (no `eval`, no shell commands, no path construction).
  - Retrieved web pages are sanitized/delimited against prompt injection.
  - Playwright uses an isolated local profile (`./data/browser_profiles/private_local_profile`) excluded from `.gitignore`.

---

## 7. Deployment Architecture (V1 Local-First)

```mermaid
flowchart TB
    subgraph Host["Local Windows 11 Machine (127.0.0.1)"]
        NJS["Next.js Server (:3000)"]
        FA["FastAPI + Uvicorn (:8000)"]
        OL["Ollama Service (:11434)"]
        PW["Playwright Chromium Process"]
        SQL["SQLite DB File (./data/database/contentpilot.db)"]
        WS["Local Workspace (./data/workspaces/)"]
    end

    NJS --> FA
    FA --> OL
    FA --> PW
    FA --> SQL
    FA --> WS
```

No Docker, cloud database, or reverse proxy is required for V1 local execution.
