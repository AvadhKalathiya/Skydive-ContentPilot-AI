# Phase 9 — Final Engineering Audit Report

**Project:** Skydive ContentPilot AI (V1 Local-First MVP)  
**Audit Date:** 2026-12-19  
**Audit Scope:** Full read-only inspection of `backend/app/`, `frontend/src/`, `scripts/`, `docs/`, and execution of automated test & lint suites. No application code was modified during this audit.

---

## 1. Automated Verification Summary

| Suite / Check | Command | Observed Result | Scope & Conditions |
|---|---|---|---|
| **Backend Pytest** | `backend\.venv\Scripts\python.exe -m pytest tests -v` | **30 passed** (43.36s) | Unit, API, Agents `A01`–`A08`, LangGraph interrupts/resume, Playwright rendering, Pillow validation, Output Manager, restart recovery, concurrency. Uses `LLM_PROVIDER=mock` and `STT_PROVIDER=mock`. |
| **Frontend Vitest** | `npm test` (in `frontend/`) | **4 passed** (10.97s) | `VoiceWorkspacePanel` and `IntentConfirmationCard` component tests with mocked `apiClient`. |
| **Frontend Lint** | `npm run lint` (in `frontend/`) | **Failed (exit 1)** | `next lint` prompted interactively for ESLint configuration because `.eslintrc.json` / `eslint.config.mjs` is missing. |
| **Next.js Build** | `npm run build` (in `frontend/`) | **Passed** (verified prior run) | All 12 App Router routes compiled and type-checked. |
| **Playwright E2E** | `npx playwright test --reporter=list` | **4 passed** (12.1s, prior run) | Live FastAPI + Next.js servers (`STT_PROVIDER=mock`, `LLM_PROVIDER=mock`) with Chromium fake media stream. |

---

## 2. Twelve-Area Architecture & Implementation Review

1. **Frontend Architecture & UI Functionality:** Clean Next.js 15 App Router structure under `frontend/src/app/` with light-theme tokens (`#F7F9FC`, `#FFFFFF`, `#2563EB`), 8 navigation views, responsive sidebar, `useRecorder` MediaRecorder hook, and typed `apiClient`. Gap: Content Studio is read-only (no inline editing/PUT endpoint), Design Studio lacks inline thumbnail `<img>` previews and copyable brief/prompt panels, and live SSE streaming is not wired to UI hooks.
2. **Backend APIs & Database Consistency:** FastAPI `/api/v1/*` routes, Pydantic v2 validation, SQLAlchemy 2.x 14-table schema (`13` core + `app_settings`), `PRAGMA foreign_keys=ON`, `WAL` mode, `busy_timeout=5000`, Alembic initial migration `8c5571ee2ae0`. High-priority relative-path mismatch found between `scripts/start.ps1` (`backend/` CWD) and `scripts/doctor.py` (repo root CWD).
3. **All 8 AI Agents & LangGraph Orchestration:** `A01`–`A08` are cleanly modularized with shared Pydantic schemas (`agents.py`) and tested independently. However, `WorkflowRunnerService` (used by HTTP APIs) executes `A03`–`A08` imperatively rather than invoking `build_content_workflow()` with a SQLite-backed LangGraph checkpointer.
4. **Ollama & `faster-whisper` Integrations:** Both implement strict local-first execution with zero paid API fallback, bounded retries (`max_retries=2`), and `OllamaUnavailableError` / `TranscriptionError`. Live model execution remains unverified in CI because `ollama serve` was stopped and sandbox blocks outbound downloads.
5. **ComfyUI Compatibility & Image Generation:** Accurately evaluated as impractical on CPU-only `15.69 GB` RAM (`Intel Iris Xe`, `0 GB` VRAM); integrated strictly as an optional disabled-by-default adapter (`ENABLE_COMFYUI=false`, `503 COMFYUI_UNAVAILABLE`).
6. **Playwright Browser Automation:** `BrowserManager` isolates sessions via `BROWSER_PROFILE_DIR`, enforces an approved host allowlist, prevents duplicate tabs, tracks closed tabs, and recovers after `stop_session()`.
7. **Canva & ChatGPT User-Assisted Workflows:** Truthfully transition only to `waiting_for_user` when tabs open; never mark `completed` until a downloaded image is uploaded and Pillow-validated.
8. **HTML/CSS Design Generation:** `A07` renders 3 XSS-escaped templates (`editorial_card`, `stat_highlight`, `minimal_quote`) via Playwright Chromium, checks DOM overflow, exports `PNG`/`JPEG`/`WEBP`, and generates `360×360` preview thumbnails.
9. **Asset Collection, Validation & Export:** `AssetService` & `OutputManager` enforce `TEMP_ROOT` staging, Pillow verification, non-blank pixel variance checks, SHA-256 duplicate detection, `409` overwrite protection with `archive/` preservation, and atomic `04_Final_Report/` JSON manifests.
10. **Security, Privacy & Filesystem Permissions:** Localhost binding, restricted CORS, `WorkspaceManager.resolve_safe_path` traversal prevention, prompt-injection sanitization in `A03`, and `.gitignore` + `package_release.py` exclusion of `.env`, `*.db`, and `browser_profiles/`.
11. **Error Handling, Retries & Workflow Recovery:** Bounded retries, backend restart recovery verified in `test_e2e_and_recovery.py`, and idempotent exports.
12. **Performance & Resource Consumption:** Sequential execution design fits `15.69 GB` RAM CPU-only hardware; Windows `MAX_PATH` (260-char) risk mitigated for temp uploads by staging in `TEMP_ROOT`, though long `WORKSPACE_ROOT` base paths should still be avoided.

---

## 3. Identified Issues & Recommended Fixes

### Critical Bugs
*None identified.* (No data-loss, arbitrary code execution, secret-leakage, or paid-API bypass defects were found.)

### High-Priority Issues

1. **H-01 — Working-Directory Mismatch for Relative `DATABASE_URL` & `WORKSPACE_ROOT`**
   - **Affected Files:** [`.env.example`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/.env.example), [`scripts/start.ps1`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/scripts/start.ps1), [`scripts/doctor.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/scripts/doctor.py), [`scripts/backup.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/scripts/backup.py)
   - **Reproduction:** Run `scripts/doctor.py` from repo root (creates/checks `./data/database/contentpilot.db`), then run `scripts/start.ps1` which launches Uvicorn with `-WorkingDirectory "$root\backend"` (reads `./backend/data/database/contentpilot.db`).
   - **Evidence:** `scripts/start.ps1` line 8 sets `-WorkingDirectory "$root\backend"`, whereas `.env.example` sets `DATABASE_URL=sqlite:///./data/database/contentpilot.db`.
   - **Recommended Fix:** Anchor `DATABASE_URL`, `WORKSPACE_ROOT`, `TEMP_ROOT`, and `BACKUP_ROOT` in `config.py` relative to the repository root (or launch `uvicorn` from `$Root` with `--app-dir backend`).

2. **H-02 — `npm run lint` Fails Non-Interactively Due to Missing ESLint Config**
   - **Affected Files:** [`frontend/package.json`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/frontend/package.json) (missing `frontend/.eslintrc.json` or `eslint.config.mjs`)
   - **Reproduction:** Run `npm run lint` in `frontend/`.
   - **Evidence:** Observed exit code `1` with interactive prompt `? How would you like to configure ESLint?`.
   - **Recommended Fix:** Add `frontend/.eslintrc.json` (`{"extends": ["next/core-web-vitals", "next/typescript"]}`) so `npm run lint` runs deterministically in CI.

### Medium-Priority Issues & Incomplete Integrations

3. **M-01 — HTTP API Uses Imperative `WorkflowRunnerService` Instead of `build_content_workflow()`**
   - **Affected Files:** [`backend/app/services/workflow_runner.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/services/workflow_runner.py), [`backend/app/workflows/content_workflow.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/workflows/content_workflow.py)
   - **Evidence:** `content_workflow.py` defaults to in-memory `MemorySaver()`, while `v1.py` routes call `WorkflowRunnerService` directly.
   - **Recommended Fix:** Add a `SqliteSaver` checkpointer in `content_workflow.py` and route `/run-research` and `/approve-content` through the compiled LangGraph graph.

4. **M-02 — Content Studio Read-Only (Missing `PUT /api/v1/tasks/{id}/content` & Editor)**
   - **Affected Files:** [`frontend/src/app/content-studio/page.tsx`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/frontend/src/app/content-studio/page.tsx), [`backend/app/api/routes/v1.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/api/routes/v1.py)
   - **Recommended Fix:** Add `PUT /api/v1/tasks/{task_id}/content` (creating a new `ContentOutput` version) and editable textareas in `content-studio/page.tsx`.

5. **M-03 — Design Studio Missing Copyable Prompts & Inline Thumbnail Previews**
   - **Affected Files:** [`frontend/src/app/design-studio/page.tsx`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/frontend/src/app/design-studio/page.tsx), [`backend/app/api/routes/v1.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/api/routes/v1.py)
   - **Recommended Fix:** Add `GET /api/v1/tasks/{task_id}/assets/{asset_id}/preview` (serving `preview_thumb.png` safely) and display copy-to-clipboard buttons for the Canva brief and ChatGPT prompt on the Design Studio cards.

6. **M-04 — SSE Endpoint Returns Static Snapshot Instead of Live Event Stream**
   - **Affected Files:** [`backend/app/api/routes/v1.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/api/routes/v1.py) (`stream_task_events`)
   - **Recommended Fix:** Tail new `workflow_events` rows in `stream_task_events` and wire a `useTaskEvents` hook in the frontend.

### Low-Priority / Duplicate Code / Documentation Gaps

7. **L-01 — Duplicate Quality-Report Logic Between `a08_quality_export.py` and `output_manager.py`**
   - **Affected Files:** [`backend/app/agents/a08_quality_export.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/agents/a08_quality_export.py), [`backend/app/services/output_manager.py`](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/app/services/output_manager.py)
   - **Recommended Fix:** Have `a08_quality_export.py` share the core validation/manifest helper from `output_manager.py`.

8. **L-02 — Linux/macOS Setup Scripts Not Included**
   - **Affected Files:** `scripts/` (only `.ps1` scripts exist for install/start).
   - **Recommended Fix:** Add `scripts/install.sh` and `scripts/start.sh` if cross-platform support is needed.

---

## 4. Unverified Functionality (Explicitly Not Marked Verified)
1. **Live Ollama Inference (`qwen2.5:3b` / `qwen2.5:1.5b`):** Not executed live in CI (`ollama serve` was stopped during testing).
2. **Live `faster-whisper` Audio Transcription:** Model download and live microphone audio decoding were not run in CI due to sandbox network isolation (tested with `STT_PROVIDER=mock` and mocked `WhisperModel` failure).
3. **Live `canva.com` and `chatgpt.com` Browser Sessions:** Not tested against live external sites; tested against local mock HTML pages in Playwright.
4. **Live ComfyUI Image Generation:** Not run against a live ComfyUI server (hardware lacks CUDA VRAM; tested via `503` guard and mocked HTTP workflow).

---

## 5. Phase 10 — Stabilization & Optimization Status

### Fixed Issues
- **H-01 (Fixed):** `scripts/start.ps1` now launches Uvicorn from repo root (`--app-dir backend -WorkingDirectory "$Root"`), and `scripts/backup.py` / `scripts/restore.py` default to `data/database/contentpilot.db` and `data/workspaces` so all scripts and `.env.example` share one consistent root-relative path.
- **H-02 (Fixed):** Added `frontend/.eslintrc.json` (`next/core-web-vitals`, `next/typescript`); `npm run lint` now passes non-interactively with `No ESLint warnings or errors`.
- **M-02 (Fixed):** Added `PUT /api/v1/tasks/{task_id}/content` (creating a new `ContentOutput` version without overwriting prior versions) and wired editable fields + **Save Changes** in `content-studio/page.tsx`.
- **M-03 (Fixed):** Added `GET /api/v1/tasks/{task_id}/design-prompts` and `GET /api/v1/tasks/{task_id}/assets/{asset_id}/preview` (workspace-sandboxed), plus copy-to-clipboard brief/prompt panels and inline `<img>` previews in `design-studio/page.tsx`.

### Pending / Accepted for V1
- **M-01 (Accepted for V1):** `WorkflowRunnerService` executes `A03`–`A08` imperatively for HTTP APIs while `content_workflow.py` maintains the `StateGraph` with `MemorySaver`; migrating HTTP routes to a `SqliteSaver`-backed `StateGraph` is deferred to P2.
- **M-04 (Accepted for V1):** `/events` SSE returns a snapshot; frontend uses `/events/list` polling fallback.
- **L-01 / L-02 (Accepted for V1):** `a08_quality_export.py` and `output_manager.py` share `validate_image_file`; `.sh` scripts deferred (Windows 11 target host).

### Phase 10 Verification & Local Hardware Benchmark
- **Playwright `1080×1080` Render Benchmark (i5-12500H, 15.69 GB RAM, CPU-only):** `3.30s` total render + Pillow check + thumbnail generation; Python process RSS `79.9 MB -> 91.7 MB`.
- **Backend Pytest (`pytest tests -v`):** **33 passed** in `43.54s` (including [test_stabilization.py](file:///d:/MY%20PROJECTS/Skydive%20ContentPilot%20AI/backend/tests/test_stabilization.py) and zero-paid-API preflight verification).
- **Frontend Lint & Vitest (`npm run lint; npm test`):** **0 ESLint warnings/errors**, **4 Vitest tests passed** in `9.93s`.
