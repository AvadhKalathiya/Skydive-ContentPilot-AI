# Phase 1 — Dependency-Based Implementation Roadmap

**Approach:** Incremental, end-to-end-first modular monolith. Each phase has explicit acceptance criteria and tests before advancing.

---

## Phase 1: Environment & Architecture (Current Phase — Complete Upon Approval)
- **Objectives:** Audit hardware/software, evaluate local AI compatibility, audit all 13 docs, finalize PRD, system/DB/agent/integration/security blueprints.
- **Deliverables:** `docs/phase-1/01_*.md` through `11_*.md`.
- **Completion Condition:** Developer approves Phase 1 deliverables and unresolved decisions.

## Phase 2: Project Setup & Foundation
- **Objectives:** Initialize Git, `.gitignore`, `.env.example`, backend Python `.venv`, frontend Next.js app, and workspace directories.
- **Tasks:** Create `backend/` (`pyproject.toml`, FastAPI skeleton, `/api/v1/health`) and `frontend/` (Next.js App Router, Tailwind CSS, light theme tokens). Verify `faster-whisper` / `playwright` / `feedparser` installation (use Python 3.12 `.venv` if Python 3.14 lacks `ctranslate2` wheels).
- **Dependencies:** Phase 1 approval.
- **Acceptance & Tests:** Frontend builds (`npm run build`), backend `/api/v1/health` returns `200`, zero paid keys required.
- **Risks:** Python 3.14 wheel compatibility for `ctranslate2`.

## Phase 3: Database & Backend APIs
- **Objectives:** Implement SQLite persistence, Alembic migrations, `WorkspaceManager`, and core `/api/v1/` CRUD + SSE endpoints.
- **Tasks:** Implement all 13 SQLAlchemy models (+ `app_settings` if approved), `PRAGMA foreign_keys=ON`, `WAL` mode, initial Alembic migration, repositories, and REST routes for projects, tasks, events (SSE), and settings.
- **Dependencies:** Phase 2.
- **Acceptance & Tests:** Pytest API + DB integration tests pass on isolated temp SQLite; migration up/down verified.

## Phase 4: Frontend Implementation (UI Shell & Core Screens)
- **Objectives:** Build the 8-view light-theme dashboard (`#F7F9FC`, `#FFFFFF`, `#2563EB`) wired to backend APIs.
- **Tasks:** Implement `AppSidebar`, `TopHeader`, Dashboard Overview, Voice Workspace (MediaRecorder + text fallback), Intent Confirmation, Research Workspace, Content Studio, Design Studio (3 cards), Asset Manager, Project History, and Brand Settings.
- **Dependencies:** Phase 3.
- **Acceptance & Tests:** Vitest + React Testing Library component/form/status tests pass; SSE + polling fallback verified.

## Phase 5: AI Agents & LangGraph Orchestration
- **Objectives:** Implement `ContentWorkflowState`, LangGraph `StateGraph` with `SqliteSaver` checkpoints, and agents `A01`, `A02`, `A04`, `A05`.
- **Tasks:** Wire `faster-whisper` (`small`, `cpu`, `int8`), Ollama client (`qwen2.5:3b`) with bounded JSON retries, interrupt/approval gates, and mock providers (`LLM_PROVIDER=mock`, `STT_PROVIDER=mock`).
- **Dependencies:** Phase 3 & 4.
- **Acceptance & Tests:** Contract tests + LangGraph pause/resume/restart tests pass with mocks; optional `local_model` smoke test passes with Ollama.

## Phase 6: External & Local Integrations
- **Objectives:** Implement `A03` Trend Research (RSS + Playwright public sources) and `A06` Three-Tab Browser Controller.
- **Tasks:** Build `feedparser` + `httpx` + `robots.txt` adapter, Playwright `BrowserManager` + `TabRegistry` with isolated profile, Canva/ChatGPT tab launch, and prompt-injection sanitization.
- **Dependencies:** Phase 5.
- **Acceptance & Tests:** Source parsing tests, Playwright tab-registry tests (against local test pages), external failure isolation verified.

## Phase 7: Design Generation & Asset Management
- **Objectives:** Implement `A07` HTML/CSS local renderer and `A08` Asset Import, Pillow Validation & Final Export.
- **Tasks:** Create curated HTML/CSS templates (`1080×1080`, `1200×1200`), Playwright screenshot + DOM overflow check, atomic upload/drag-drop import, SHA-256 duplicate detection, `output_summary.json`, and `quality_report.json`.
- **Dependencies:** Phase 6.
- **Acceptance & Tests:** Rendering tests, upload security/path-traversal tests, partial-export tests (`partially_completed` when Canva/ChatGPT missing).

## Phase 8: Quality Assurance & Testing
- **Objectives:** Execute full test pyramid (`QA-01`), security audit, and fault-injection recovery tests.
- **Tasks:** Run Pytest (unit, API, integration, recovery, security), Vitest, Playwright browser E2E (`E2E-01`–`E2E-12`), and zero-cost verification (no paid network calls).
- **Dependencies:** Phase 7.
- **Acceptance & Tests:** All P0 and P1 Definition of Done gates pass; 0 critical/high defects.

## Phase 9: End-to-End Integration & Polish
- **Objectives:** Run real local-model (`qwen2.5:3b` + `faster-whisper small`) end-to-end verification on target Windows 11 hardware.
- **Tasks:** Measure RAM/CPU latency, tune `num_ctx` and sequential execution, verify manual Canva/ChatGPT smoke test, polish UX edge cases.
- **Dependencies:** Phase 8.
- **Acceptance & Tests:** Complete 7-step voice-to-output run succeeds without OOM or manual DB edits.

## Phase 10: Final Release & Documentation
- **Objectives:** Finalize user/developer docs and release sign-off.
- **Tasks:** Write `README.md`, installation/env guide, troubleshooting guide, backup/restore guide, and complete Definition of Done sign-off table.
- **Dependencies:** Phase 9.
- **Acceptance & Tests:** Clean-environment setup check passes; all DoD §10 docs present.
