# Phase 1 — Existing Documentation Audit

**Project:** Skydive ContentPilot AI  
**Documents Audited:** All 13 Markdown specifications in `docs/specifications/` (`docs/specifications/Skydive_ContentPilot_AI_*.md`).  
**Principle:** Existing approved decisions are preserved; conflicts and gaps are explicitly documented with recommended resolutions for developer approval.

---

## 1. Inventory of Audited Documents

1. [`Skydive_ContentPilot_AI_Product.md`](../specifications/Skydive_ContentPilot_AI_Product.md) — Product Definition (V1)
2. [`Skydive_ContentPilot_AI_Final_User_Workflow.md`](../specifications/Skydive_ContentPilot_AI_Final_User_Workflow.md) — Seven-Step Voice-to-Output Workflow
3. [`Skydive_ContentPilot_AI_UI_UX_Reference.md`](../specifications/Skydive_ContentPilot_AI_UI_UX_Reference.md) — Light Theme Dashboard & Screen Specifications
4. [`Skydive_ContentPilot_AI_Technical_Architecture.md`](../specifications/Skydive_ContentPilot_AI_Technical_Architecture.md) — System & Stack Architecture
5. [`Skydive_ContentPilot_AI_Agent_Specifications.md`](../specifications/Skydive_ContentPilot_AI_Agent_Specifications.md) — Runtime Agents (`A01`–`A08`) & Contracts
6. [`Skydive_ContentPilot_AI_Automation_Requirements.md`](../specifications/Skydive_ContentPilot_AI_Automation_Requirements.md) — Playwright, Three-Tab Workflow & File Collection
7. [`Skydive_ContentPilot_AI_Database_and_File_Structure.md`](../specifications/Skydive_ContentPilot_AI_Database_and_File_Structure.md) — 13-Table SQLite Schema & Workspace Layout
8. [`Skydive_ContentPilot_AI_Zero_Cost_Requirements.md`](../specifications/Skydive_ContentPilot_AI_Zero_Cost_Requirements.md) — ₹0 Mandatory API Policy & Hardware Guidance
9. [`Skydive_ContentPilot_AI_Testing_Requirements.md`](../specifications/Skydive_ContentPilot_AI_Testing_Requirements.md) — Test Pyramid, E2E Scenarios & Security Tests
10. [`Skydive_ContentPilot_AI_Definition_of_Done.md`](../specifications/Skydive_ContentPilot_AI_Definition_of_Done.md) — P0/P1/P2 Release Gates & Sign-off
11. [`Skydive_ContentPilot_AI_Architect_Agent_Specification.md`](../specifications/Skydive_ContentPilot_AI_Architect_Agent_Specification.md) — `ARCH-01` Governance & ADRs
12. [`Skydive_ContentPilot_AI_Developer_Agent_Specification.md`](../specifications/Skydive_ContentPilot_AI_Developer_Agent_Specification.md) — `DEV-01` Implementation Rules
13. [`Skydive_ContentPilot_AI_QA_Agent_Specification.md`](../specifications/Skydive_ContentPilot_AI_QA_Agent_Specification.md) — `QA-01` Verification & Defect Rules

---

## 2. Consolidated Baseline (Approved Decisions)

1. **Product Identity:** Local-first, voice-controlled, semi-autonomous content production platform (not a generic chatbot, Canva clone, or auto-publisher).
2. **Core Stack:** Next.js + TypeScript + Tailwind CSS (Frontend); Python + FastAPI + Pydantic (Backend); LangGraph (Orchestration); Ollama (Local LLM); `faster-whisper` (Local STT); SQLite + SQLAlchemy + Alembic (Database); Playwright (Browser automation & local rendering); Pillow (Image validation); Local filesystem (Asset storage).
3. **Three Coordinated Design Workflows:**
   - **Canva** (User-assisted: open tab, copy brief, user edits/downloads/imports).
   - **ChatGPT** (User-assisted: open tab, copy image prompt, user generates/downloads/imports).
   - **HTML/CSS** (Automated local generation + Playwright screenshot + Pillow validation).
4. **Zero-Cost Policy:** ₹0 mandatory software/API expenditure for V1. No silent fallback to paid cloud APIs if Ollama or `faster-whisper` fails.
5. **Truthful Status & Human Approval:** Opening a browser tab never marks a design complete; missing external assets result in `waiting_for_user` or `partially_completed`, never fake placeholder images.
6. **Modular Monolith:** Single FastAPI backend with one LangGraph workflow graph (no microservices for individual agents in V1).

---

## 3. Summary of Extracted Specifications

- **Agents:** 8 runtime logical agents (`A01` Voice, `A02` Intent, `A03` Research, `A04` Analysis & Content, `A05` Design Prompt, `A06` Design Workflow Controller, `A07` HTML/CSS Design, `A08` Quality & Export) + 3 development-support agents (`ARCH-01`, `DEV-01`, `QA-01`).
- **Database Entities (Authoritative 13-table set):** `projects`, `tasks`, `task_inputs`, `agent_runs`, `research_sources`, `research_findings`, `content_outputs`, `design_workflows`, `assets`, `asset_validations`, `approvals`, `exports`, `workflow_events`.
- **UI/UX:** Light theme (`#F7F9FC` background, `#FFFFFF` cards, `#2563EB` primary blue, `#172033` text, `#E2E8F0` borders), fixed 248px left sidebar, 64px top header, 8 primary navigation views.
- **Security:** Localhost binding, workspace-scoped relative paths, path-traversal prevention, content-based image validation (MIME/Pillow + SHA-256), untrusted LLM/web output isolation, no cookies/secrets in Git or logs.
- **Testing:** Pytest (unit, API, integration, recovery, security), Vitest + RTL (frontend), Playwright (browser/E2E), 12 mandatory E2E scenarios (`E2E-01` through `E2E-12`), mocked CI suite with separate `local_model` marker.

---

## 4. Contradictions, Conflicts & Recommended Resolutions

| # | Conflict Area | Conflicting Documents | Description of Conflict | Recommended Resolution (For Approval) |
|---|---|---|---|---|
| **C-01** | **API Versioning & Route Paths** | `Product.md` & `Technical_Architecture.md` vs. `Automation_Requirements.md`, `Testing_Requirements.md`, `Developer_Agent_Spec.md` | Older docs use unversioned `/api/tasks`, `/api/history`, `/api/settings`; newer docs use `/api/v1/projects`, `/api/v1/projects/{id}/tasks`, `/api/v1/tasks/{id}/confirm-intent`, `/api/v1/tasks/{id}/assets/import` vs `/api/v1/tasks/{id}/assets`. | **Standardize on `/api/v1/...`** with `projects` as parent resource, `confirm-intent` / `approve-content` (or parameterized `/approve`), and `/api/v1/tasks/{id}/assets/import`. |
| **C-02** | **Database Schema (10 vs. 13 Tables)** | `Product.md` & `Technical_Architecture.md` vs. `Database_and_File_Structure.md` | `Technical_Architecture.md` lists 9–10 tables (`task_steps`, `research_topics`, `generated_content`, `generated_assets`, `brand_settings`, `task_events`); `Database_and_File_Structure.md` defines 13 tables (`task_inputs`, `agent_runs`, `research_findings`, `content_outputs`, `assets`, `asset_validations`, `approvals`, `exports`, `workflow_events`) and embeds brand settings in `projects.brand_settings_json`. | **Adopt the 13-table schema** in `Database_and_File_Structure.md` as authoritative. Add a lightweight `brand_settings` table (or `app_settings` row) for global defaults so Brand Settings UI works before creating a project. |
| **C-03** | **Task Status Enumerations** | `Final_User_Workflow.md` (16 statuses) vs. `Database_and_File_Structure.md` & `DoD.md` (8 statuses) vs. `QA_Agent_Spec.md` (12 statuses) | Mixing coarse lifecycle statuses (`running`, `waiting_for_user`) with granular pipeline stage names (`researching`, `transcribing`) in `tasks.status`. | **Separate into two fields:** `tasks.status` uses the 8 coarse states (`draft`, `queued`, `running`, `waiting_for_user`, `partially_completed`, `completed`, `failed`, `cancelled`); `tasks.current_stage` tracks the granular stage (`voice_input`, `intent_extraction`, `research`, etc.). |
| **C-04** | **Workspace & Export Folder Layout** | `Product.md` / `Final_User_Workflow.md` (`ContentPilotAI/Final_Projects/AI_Agents_India_001/...`) vs. `Database_and_File_Structure.md` (`data/workspaces/projects/project_<id>/tasks/task_<id>/...`) | One uses human-readable titles in `Final_Projects/`; the other mandates UUID/ID-based paths with `00_Input/` and `99_Temp/`. | **Use ID-based paths internally** (`data/workspaces/projects/project_<id>/tasks/task_<id>/`) for path safety, and write the final deliverable package into `04_Final_Report/` + optional user-triggered export to `data/exports/<safe_slug>_<short_id>/`. |
| **C-05** | **Frontend Directory Structure** | `UI_UX_Reference.md` (`frontend/src/app/...`) vs. `Developer_Agent_Spec.md` (`frontend/app/...`) | Minor mismatch on `src/` directory usage in Next.js App Router. | **Use `frontend/src/app/`** per `UI_UX_Reference.md` and `Technical_Architecture.md`. |
| **C-06** | **Agent Count in Docs (6 vs. 8)** | `Technical_Architecture.md` (§5 lists 6 subsections) vs. `Agent_Specifications.md` (`A01`–`A08`) | `Technical_Architecture.md` merges A05 into Content and A07 into Controller in its section headings. | **Use the canonical 8 runtime agents (`A01`–`A08`)** from `Agent_Specifications.md` as distinct LangGraph nodes/services. |
| **C-07** | **Browser Tab Persistence** | `Automation_Requirements.md` (`BrowserTabRecord`) vs. `Database_and_File_Structure.md` (no `browser_tabs` table) | `Automation_Requirements.md` specifies persisting tab records (`tab_type`, `page_url`, `status`), which is absent from the 13-table schema. | **Store tab state in `design_workflows.browser_tab_id` + `instructions_json`** for V1, or add a `browser_tabs` table if multi-tab tracking requires independent history. |

---

## 5. Missing Specifications & Unresolved Decisions

1. **LangGraph Checkpointer Mechanism:** Docs mandate LangGraph checkpoints in SQLite, but do not specify whether to use `langgraph-checkpoint-sqlite` (`SqliteSaver`) on a dedicated checkpoint DB/table or custom `agent_runs` state snapshots.
2. **Research Source Allowlist & `robots.txt` Policy:** No concrete list of default RSS feeds or `robots.txt` parser library (`urllib.robotparser`) is specified.
3. **HTML/CSS Template Catalog & Overflow Check:** No concrete list of V1 HTML/CSS templates (e.g., editorial card, stat highlight, quote card) or Playwright DOM overflow check (`scrollHeight > clientHeight`) is specified.
4. **Audio Format & FFmpeg Handling:** Browser `MediaRecorder` outputs `audio/webm` or `audio/ogg`; the docs do not specify whether the backend converts audio via `ffmpeg` or relies on `PyAV` inside `faster-whisper`.
5. **Authentication Scope:** `UI_UX_Reference.md` and `Testing_Requirements.md` mention "if authentication is enabled", while `Product.md` excludes multi-user SaaS. Confirm V1 is strictly single-user localhost with no login gate.

---

## 6. Technical Risks Identified

1. **Hardware RAM Constraint (15.69 GB total, ~3.19 GB free during audit, CPU-only):** Running Ollama + `faster-whisper` + Playwright + Next.js concurrently can exhaust RAM unless models are small (`qwen2.5:3b`, `whisper small`) and executed sequentially.
2. **Python 3.14.2 Wheel Compatibility:** `faster-whisper` / `ctranslate2` may not have prebuilt Windows wheels for Python 3.14 yet.
3. **External Website Fragility:** Google Trends, Google Search, Canva, and ChatGPT frequently change DOM/anti-bot protections; automated scraping of Google Search/Trends may hit rate limits or CAPTCHAs.
4. **SSE vs. Polling Reliability:** Long-running LLM/research tasks need clean SSE reconnection and fallback polling so the Next.js UI never stalls.
