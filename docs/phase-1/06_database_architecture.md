# Phase 1 — Database Architecture

**Database Engine:** SQLite (`3.50.4` detected via Python) with `WAL` mode and `PRAGMA foreign_keys=ON`  
**ORM & Migrations:** SQLAlchemy 2.x + Alembic  
**Design Principle:** SQLite stores structured metadata, relationships, and workflow state; large binary files (audio, images, HTML/CSS, JSON reports) live on the local filesystem with workspace-relative paths stored in SQLite.

---

## 1. Entity-Relationship Diagram

```mermaid
erDiagram
    PROJECTS ||--o{ TASKS : contains
    TASKS ||--o| TASK_INPUTS : has
    TASKS ||--o{ AGENT_RUNS : executes
    TASKS ||--o{ RESEARCH_SOURCES : collects
    TASKS ||--o{ RESEARCH_FINDINGS : contains
    RESEARCH_SOURCES ||--o{ RESEARCH_FINDINGS : supports
    TASKS ||--o{ CONTENT_OUTPUTS : produces
    TASKS ||--o{ DESIGN_WORKFLOWS : coordinates
    TASKS ||--o{ ASSETS : owns
    DESIGN_WORKFLOWS ||--o{ ASSETS : produces
    ASSETS ||--o{ ASSET_VALIDATIONS : validates
    TASKS ||--o{ APPROVALS : requires
    TASKS ||--o{ EXPORTS : exports
    TASKS ||--o{ WORKFLOW_EVENTS : records
```

---

## 2. Entity Specifications (13 Core Entities)

All primary keys are UUID strings (`TEXT`, 36 chars). All timestamps are UTC ISO-8601 (`TEXT` / `DateTime(timezone=True)`).

### 2.1 `projects`
- **Purpose:** Persistent project/workspace identity.
- **Columns:** `id` (PK), `name` (NOT NULL), `slug` (UNIQUE, NOT NULL), `description` (NULL), `default_niche` (NULL), `default_language` (NOT NULL), `brand_settings_json` (NULL), `workspace_path` (NOT NULL), `status` (`active`|`archived`), `created_at`, `updated_at`.
- **Indexes:** `UNIQUE(slug)`.

### 2.2 `tasks`
- **Purpose:** Individual 7-step content-production run.
- **Columns:** `id` (PK), `project_id` (FK → `projects.id` ON DELETE CASCADE, NOT NULL), `title` (NOT NULL), `niche` (NOT NULL), `selected_topic` (NULL), `region` (NULL), `research_period` (NULL), `platforms_json` (NOT NULL), `language` (NOT NULL), `tone` (NULL), `status` (`draft`|`queued`|`running`|`waiting_for_user`|`partially_completed`|`completed`|`failed`|`cancelled`), `current_stage` (NULL), `error_summary` (NULL), `started_at`, `completed_at`, `created_at`, `updated_at`.
- **Indexes:** `idx_tasks_project_id`, `idx_tasks_status`, `idx_tasks_created_at`.

### 2.3 `task_inputs`
- **Purpose:** Original voice/text command, transcript, and confirmed task specification.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, UNIQUE, NOT NULL), `input_mode` (`voice`|`text`), `transcript` (NULL), `confirmed_command` (NOT NULL), `specification_json` (NOT NULL), `audio_asset_id` (NULL), `confirmed_at` (NULL), `created_at`.

### 2.4 `agent_runs`
- **Purpose:** Execution history and retry tracking for agents `A01`–`A08`.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `agent_id` (`A01`–`A08`), `attempt_number` (INTEGER), `status` (NOT NULL), `input_json` (NULL), `output_json` (NULL), `error_code` (NULL), `error_message` (NULL), `started_at`, `completed_at`, `created_at`.
- **Indexes:** `idx_agent_runs_task_id`, `idx_agent_runs_status`.

### 2.5 `research_sources`
- **Purpose:** Canonical public URLs and metadata retrieved by `A03`.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `url` (NOT NULL), `title` (NOT NULL), `domain` (NOT NULL), `published_at` (NULL), `retrieved_at` (NOT NULL), `source_type` (NULL), `summary` (NULL), `content_hash` (NULL), `created_at`.
- **Constraints & Indexes:** `UNIQUE(task_id, url)`, `idx_research_sources_task_id`.

### 2.6 `research_findings`
- **Purpose:** Individual factual findings or candidate topics linked to a supporting source.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `source_id` (FK → `research_sources.id` ON DELETE CASCADE, NOT NULL), `finding_text` (NOT NULL), `relevance` (`low`|`medium`|`high`), `confidence_note` (NULL), `created_at`.

### 2.7 `content_outputs`
- **Purpose:** Versioned generated content (`master`, `linkedin`, `instagram`, `hashtags`, `prompts`). Preserves prior versions on regeneration.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `content_type` (NOT NULL), `version` (INTEGER, NOT NULL), `content_text` (NULL), `content_json` (NULL), `source_ids_json` (NULL), `status` (`draft`|`awaiting_approval`|`approved`|`superseded`), `created_at`.
- **Indexes:** `idx_content_outputs_task_id`.

### 2.8 `design_workflows`
- **Purpose:** Independent state tracking for `canva`, `chatgpt`, and `html_css`.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `workflow_type` (`canva`|`chatgpt`|`html_css`), `status` (`not_started`|`opened`|`in_progress`|`waiting_for_user`|`asset_imported`|`validating`|`completed`|`failed`|`skipped`), `instructions_json` (NULL), `browser_tab_id` (NULL), `asset_id` (NULL), `error_message` (NULL), `started_at`, `completed_at`, `updated_at`.
- **Constraints & Indexes:** `UNIQUE(task_id, workflow_type)`, `idx_design_workflows_task_id`.

### 2.9 `assets`
- **Purpose:** Metadata for all imported and locally generated files.
- **Columns:** `id` (PK), `project_id` (FK → `projects.id` ON DELETE CASCADE, NOT NULL), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `design_workflow_id` (FK → `design_workflows.id` ON DELETE SET NULL, NULL), `asset_type` (NOT NULL), `original_filename` (NOT NULL), `stored_filename` (NOT NULL), `relative_path` (NOT NULL), `mime_type` (NOT NULL), `extension` (NOT NULL), `file_size_bytes` (INTEGER, NOT NULL), `sha256` (NOT NULL), `width` (INTEGER, NULL), `height` (INTEGER, NULL), `origin` (`user_upload`|`generated`), `validation_status` (`pending`|`valid`|`invalid`), `created_at`.
- **Constraints & Indexes:** `UNIQUE(task_id, relative_path)`, `idx_assets_task_id`, `idx_assets_sha256`.

### 2.10 `asset_validations`
- **Purpose:** Audit history of Pillow and file-integrity checks per asset.
- **Columns:** `id` (PK), `asset_id` (FK → `assets.id` ON DELETE CASCADE, NOT NULL), `status` (`passed`|`warning`|`failed`), `checks_json` (NOT NULL), `warnings_json` (NULL), `errors_json` (NULL), `validated_at` (NOT NULL).
- **Indexes:** `idx_asset_validations_asset_id`.

### 2.11 `approvals`
- **Purpose:** Explicit human approval checkpoints (`intent`, `content`, `design`, `final_export`).
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `stage` (NOT NULL), `target_id` (NULL), `status` (`pending`|`approved`|`rejected`), `comment` (NULL), `decided_at` (NULL), `created_at`.

### 2.12 `exports`
- **Purpose:** Final project export attempts and quality report references.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `status` (`pending`|`running`|`completed`|`failed`|`partial`), `export_path` (NULL), `summary_json` (NULL), `quality_report_asset_id` (NULL), `started_at`, `completed_at`.

### 2.13 `workflow_events`
- **Purpose:** Append-only operational event log for SSE streaming and activity timelines.
- **Columns:** `id` (PK), `task_id` (FK → `tasks.id` ON DELETE CASCADE, NOT NULL), `agent_run_id` (FK → `agent_runs.id` ON DELETE SET NULL, NULL), `event_type` (NOT NULL), `status` (NULL), `details_json` (NULL), `created_at` (NOT NULL).
- **Indexes:** `idx_workflow_events_task_id`.

*(Recommended V1 addition for developer approval: `app_settings` table for global Brand Settings defaults before a project is created.)*

---

## 3. Lifecycle, Transactions & Operations

- **File Metadata vs. Binaries:** All images, audio, HTML/CSS, and reports are written to `data/workspaces/...` using atomic temp-write → validate → move, then committed to `assets`. If DB commit fails, the orphaned file is cleaned up.
- **Transaction Management:** Keep SQLite transactions short. Never hold a write lock across Ollama inference, `faster-whisper` transcription, or Playwright browser operations. Use `busy_timeout=5000` and `WAL` mode.
- **Workflow Checkpoints:** LangGraph `SqliteSaver` persists graph state in a dedicated checkpoint file (`./data/database/checkpoints.db`) or isolated checkpoint tables so `contentpilot.db` remains cleanly modeled via Alembic.
- **Backup & Restore:** Back up `contentpilot.db` using SQLite's online `.backup()` API alongside `data/workspaces/` as a single timestamped snapshot. Never raw-copy a live WAL database.
- **Data Deletion:** Project/task deletion requires user confirmation, cascades in SQLite, and deletes only verified workspace-relative paths.
- **Future PostgreSQL Migration:** Repository pattern + SQLAlchemy 2.x + Alembic allows migrating to PostgreSQL in P2 if multi-user concurrency is ever required; not justified for V1 single-user desktop.
