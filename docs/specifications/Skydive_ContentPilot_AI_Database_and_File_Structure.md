# Skydive ContentPilot AI --- Database & File Structure

## Project Storage, Database Schema, Generated Assets, and Data Lifecycle

**Product:** Skydive ContentPilot AI\
**Version:** V1 Storage Specification\
**Database:** SQLite\
**Backend:** Python + FastAPI + SQLAlchemy\
**Validation:** Pydantic\
**File storage:** Local filesystem\
**Workflow orchestration:** LangGraph

------------------------------------------------------------------------

## 1. Purpose

This document defines how Skydive ContentPilot AI stores:

-   Projects and user content-production tasks.
-   Voice transcripts and confirmed task specifications.
-   Research reports and source references.
-   Generated content and design prompts.
-   Canva and ChatGPT images imported by the user.
-   Locally generated HTML, CSS, and PNG assets.
-   Validation results, workflow states, and export reports.

The design is local-first and suitable for a single-user V1. Keep the
database and files separate: SQLite stores structured metadata and
relationships; the filesystem stores the actual files.

## 2. Storage Architecture

``` mermaid
flowchart TD
    UI["Next.js Frontend"] --> API["FastAPI Backend"]
    API --> DB["SQLite Database"]
    API --> FS["Local Workspace"]
    API --> WF["LangGraph Workflow"]
    WF --> DB
    WF --> FS
    FS --> VAL["File and Image Validation"]
    VAL --> DB
```

### Storage responsibilities

  -----------------------------------------------------------------------
  Storage                 Stores                  Does not store
  ----------------------- ----------------------- -----------------------
  SQLite                  Project metadata, task  Large image binaries
                          state, agent runs,      
                          source metadata, asset  
                          records, validation     
                          results                 

  Local filesystem        Audio, reports, content Relational state as the
                          files, prompts, HTML,   only source of truth
                          CSS, PNG/JPEG/WebP      
                          assets                  

  Temporary workspace     In-progress uploads and Long-term project
                          intermediate render     deliverables
                          files                   

  Environment             Local paths,            User-generated project
  configuration           application settings,   content
                          secrets if required     
  -----------------------------------------------------------------------

### Recommended V1 location

Use a configurable application data directory, not a hard-coded path.

Example:

``` text
ContentPilotAI/
├── app/
├── data/
│   ├── database/
│   │   └── contentpilot.db
│   ├── workspaces/
│   ├── temp/
│   ├── logs/
│   └── backups/
└── .env
```

The actual data directory may be outside the source repository,
depending on the operating system and deployment mode.

------------------------------------------------------------------------

## 3. Core Data Model

A project is the user's content-production workspace. A task is one
execution of the seven-step content workflow. A project may contain
multiple tasks or revisions over time.

### Main entities

  -----------------------------------------------------------------------
  Entity                              Purpose
  ----------------------------------- -----------------------------------
  `projects`                          Persistent project/workspace
                                      identity

  `tasks`                             Individual content-production runs

  `task_inputs`                       Confirmed command, transcript, and
                                      task specification

  `agent_runs`                        Execution history for each logical
                                      agent

  `research_sources`                  Source URLs and metadata

  `research_findings`                 Extracted findings linked to
                                      sources

  `content_outputs`                   Master content and
                                      platform-specific content

  `design_workflows`                  Canva, ChatGPT, and HTML/CSS
                                      workflow states

  `assets`                            Metadata for imported and generated
                                      files

  `asset_validations`                 File and image validation results

  `approvals`                         User approval checkpoints

  `exports`                           Final project package and export
                                      state

  `workflow_events`                   Auditable operational events
  -----------------------------------------------------------------------

### Relationship overview

``` mermaid
erDiagram
    PROJECTS ||--o{ TASKS : contains
    TASKS ||--o| TASK_INPUTS : has
    TASKS ||--o{ AGENT_RUNS : executes
    TASKS ||--o{ RESEARCH_SOURCES : collects
    TASKS ||--o{ RESEARCH_FINDINGS : contains
    TASKS ||--o{ CONTENT_OUTPUTS : produces
    TASKS ||--o{ DESIGN_WORKFLOWS : coordinates
    TASKS ||--o{ ASSETS : owns
    ASSETS ||--o{ ASSET_VALIDATIONS : validates
    TASKS ||--o{ APPROVALS : requires
    TASKS ||--o{ EXPORTS : exports
    TASKS ||--o{ WORKFLOW_EVENTS : records
```

------------------------------------------------------------------------

## 4. Database Schema

Use UUID strings for primary keys, UTC ISO-8601 timestamps, foreign
keys, and explicit status values. Enable SQLite foreign-key enforcement.

The SQL below is a logical V1 schema. Implement it through SQLAlchemy
models and Alembic migrations rather than manually changing production
tables.

### 4.1 `projects`

Stores persistent project workspaces.

  -----------------------------------------------------------------------------
  Column                  Type              Rules             Description
  ----------------------- ----------------- ----------------- -----------------
  `id`                    TEXT              PK                Project UUID

  `name`                  TEXT              NOT NULL          Display name

  `slug`                  TEXT              UNIQUE, NOT NULL  Safe project
                                                              identifier

  `description`           TEXT              NULL              Optional
                                                              description

  `default_niche`         TEXT              NULL              Default content
                                                              niche

  `default_language`      TEXT              NOT NULL          Default language

  `brand_settings_json`   TEXT              NULL              Brand colors,
                                                              typography, and
                                                              logo reference

  `workspace_path`        TEXT              NOT NULL          Relative or
                                                              configured
                                                              workspace
                                                              location

  `status`                TEXT              NOT NULL          active, archived

  `created_at`            TEXT              NOT NULL          Creation
                                                              timestamp

  `updated_at`            TEXT              NOT NULL          Last update
                                                              timestamp
  -----------------------------------------------------------------------------

### 4.2 `tasks`

One row per content-production run.

  Column              Type   Rules          Description
  ------------------- ------ -------------- ---------------------------
  `id`                TEXT   PK             Task UUID
  `project_id`        TEXT   FK, NOT NULL   Parent project
  `title`             TEXT   NOT NULL       Task title
  `niche`             TEXT   NOT NULL       Topic niche
  `selected_topic`    TEXT   NULL           Confirmed topic
  `region`            TEXT   NULL           Research region
  `research_period`   TEXT   NULL           Requested research window
  `platforms_json`    TEXT   NOT NULL       Requested platforms
  `language`          TEXT   NOT NULL       Content language
  `tone`              TEXT   NULL           Content tone
  `status`            TEXT   NOT NULL       Overall task status
  `current_stage`     TEXT   NULL           Current workflow stage
  `error_summary`     TEXT   NULL           Safe error summary
  `started_at`        TEXT   NULL           Execution start
  `completed_at`      TEXT   NULL           Completion time
  `created_at`        TEXT   NOT NULL       Creation time
  `updated_at`        TEXT   NOT NULL       Last update time

Suggested overall statuses:

-   `draft`
-   `queued`
-   `running`
-   `waiting_for_user`
-   `partially_completed`
-   `completed`
-   `failed`
-   `cancelled`

### 4.3 `task_inputs`

Stores the user's original and confirmed instructions.

  ----------------------------------------------------------------------------
  Column                 Type              Rules             Description
  ---------------------- ----------------- ----------------- -----------------
  `id`                   TEXT              PK                Input UUID

  `task_id`              TEXT              FK, UNIQUE, NOT   Related task
                                           NULL              

  `input_mode`           TEXT              NOT NULL          voice or text

  `transcript`           TEXT              NULL              Transcribed voice
                                                             input

  `confirmed_command`    TEXT              NOT NULL          User-confirmed
                                                             instruction

  `specification_json`   TEXT              NOT NULL          Validated task
                                                             specification

  `audio_asset_id`       TEXT              NULL              Optional audio
                                                             asset reference

  `confirmed_at`         TEXT              NULL              Confirmation time

  `created_at`           TEXT              NOT NULL          Creation time
  ----------------------------------------------------------------------------

Avoid storing raw audio permanently unless the user has a clear reason
to retain it. Allow temporary audio cleanup after successful
transcription.

### 4.4 `agent_runs`

Stores each agent execution attempt.

  Column             Type      Rules          Description
  ------------------ --------- -------------- ---------------------
  `id`               TEXT      PK             Agent run UUID
  `task_id`          TEXT      FK, NOT NULL   Related task
  `agent_id`         TEXT      NOT NULL       A01--A08
  `attempt_number`   INTEGER   NOT NULL       Retry count
  `status`           TEXT      NOT NULL       Execution status
  `input_json`       TEXT      NULL           Safe input snapshot
  `output_json`      TEXT      NULL           Structured result
  `error_code`       TEXT      NULL           Error identifier
  `error_message`    TEXT      NULL           Safe error message
  `started_at`       TEXT      NULL           Start time
  `completed_at`     TEXT      NULL           End time
  `created_at`       TEXT      NOT NULL       Record creation

Do not store secrets, browser cookies, passwords, or unnecessary private
content in agent logs.

### 4.5 `research_sources`

Stores references to public sources.

  Column           Type   Rules          Description
  ---------------- ------ -------------- --------------------------------
  `id`             TEXT   PK             Source UUID
  `task_id`        TEXT   FK, NOT NULL   Related task
  `url`            TEXT   NOT NULL       Canonical source URL
  `title`          TEXT   NOT NULL       Page or feed title
  `domain`         TEXT   NOT NULL       Source domain
  `published_at`   TEXT   NULL           Publication date if known
  `retrieved_at`   TEXT   NOT NULL       Retrieval timestamp
  `source_type`    TEXT   NULL           Official blog, news, RSS, etc.
  `summary`        TEXT   NULL           Short source summary
  `content_hash`   TEXT   NULL           Optional deduplication hash
  `created_at`     TEXT   NOT NULL       Record creation

Add a unique constraint on `(task_id, url)` where appropriate.

### 4.6 `research_findings`

Stores individual findings and links them to their evidence.

  Column              Type   Rules          Description
  ------------------- ------ -------------- ----------------------
  `id`                TEXT   PK             Finding UUID
  `task_id`           TEXT   FK, NOT NULL   Related task
  `source_id`         TEXT   FK, NOT NULL   Supporting source
  `finding_text`      TEXT   NOT NULL       Extracted finding
  `relevance`         TEXT   NULL           low, medium, high
  `confidence_note`   TEXT   NULL           Evidence limitations
  `created_at`        TEXT   NOT NULL       Record creation

A finding must reference a source. Interpretations should be labelled as
analysis rather than direct source facts.

### 4.7 `content_outputs`

Stores versions of generated content.

  ----------------------------------------------------------------------------
  Column              Type              Rules             Description
  ------------------- ----------------- ----------------- --------------------
  `id`                TEXT              PK                Content output UUID

  `task_id`           TEXT              FK, NOT NULL      Related task

  `content_type`      TEXT              NOT NULL          master, LinkedIn,
                                                          Instagram, hashtags,
                                                          prompts

  `version`           INTEGER           NOT NULL          Version number

  `content_text`      TEXT              NULL              Content text

  `content_json`      TEXT              NULL              Structured content

  `source_ids_json`   TEXT              NULL              Supporting source
                                                          IDs

  `status`            TEXT              NOT NULL          draft,
                                                          awaiting_approval,
                                                          approved, superseded

  `created_at`        TEXT              NOT NULL          Creation time
  ----------------------------------------------------------------------------

Use a new version for regeneration. Do not overwrite approved content
silently.

### 4.8 `design_workflows`

Tracks the three design methods independently.

  Column                Type   Rules          Description
  --------------------- ------ -------------- ---------------------------
  `id`                  TEXT   PK             Workflow UUID
  `task_id`             TEXT   FK, NOT NULL   Related task
  `workflow_type`       TEXT   NOT NULL       canva, chatgpt, html_css
  `status`              TEXT   NOT NULL       Workflow status
  `instructions_json`   TEXT   NULL           Design brief or prompt
  `browser_tab_id`      TEXT   NULL           Associated tab identifier
  `asset_id`            TEXT   NULL           Selected output asset
  `error_message`       TEXT   NULL           Safe error description
  `started_at`          TEXT   NULL           Start time
  `completed_at`        TEXT   NULL           Completion time
  `updated_at`          TEXT   NOT NULL       Last update

Add a unique constraint on `(task_id, workflow_type)` for one current
workflow per type. If multiple design attempts are needed, store
attempts in a separate table or add a workflow version.

### 4.9 `assets`

Stores metadata for every file.

  ----------------------------------------------------------------------------
  Column                 Type              Rules             Description
  ---------------------- ----------------- ----------------- -----------------
  `id`                   TEXT              PK                Asset UUID

  `project_id`           TEXT              FK, NOT NULL      Parent project

  `task_id`              TEXT              FK, NOT NULL      Related task

  `design_workflow_id`   TEXT              FK, NULL          Related design
                                                             workflow

  `asset_type`           TEXT              NOT NULL          canva_image,
                                                             chatgpt_image,
                                                             html_css_image,
                                                             html_source,
                                                             css_source,
                                                             report, audio,
                                                             etc.

  `original_filename`    TEXT              NOT NULL          User or generated
                                                             filename

  `stored_filename`      TEXT              NOT NULL          Safe unique
                                                             filename

  `relative_path`        TEXT              NOT NULL          Path relative to
                                                             workspace root

  `mime_type`            TEXT              NOT NULL          Verified MIME
                                                             type

  `extension`            TEXT              NOT NULL          File extension

  `file_size_bytes`      INTEGER           NOT NULL          File size

  `sha256`               TEXT              NOT NULL          Content hash

  `width`                INTEGER           NULL              Image width

  `height`               INTEGER           NULL              Image height

  `origin`               TEXT              NOT NULL          user_upload or
                                                             generated

  `validation_status`    TEXT              NOT NULL          pending, valid,
                                                             invalid

  `created_at`           TEXT              NOT NULL          Creation time
  ----------------------------------------------------------------------------

Use a unique constraint on `(task_id, relative_path)` and index `sha256`
for duplicate detection.

### 4.10 `asset_validations`

Stores validation history.

  Column            Type   Rules          Description
  ----------------- ------ -------------- --------------------------
  `id`              TEXT   PK             Validation UUID
  `asset_id`        TEXT   FK, NOT NULL   Related asset
  `status`          TEXT   NOT NULL       passed, warning, failed
  `checks_json`     TEXT   NOT NULL       Individual check results
  `warnings_json`   TEXT   NULL           Warnings
  `errors_json`     TEXT   NULL           Validation errors
  `validated_at`    TEXT   NOT NULL       Validation time

### 4.11 `approvals`

Stores human approval checkpoints.

  Column         Type   Rules          Description
  -------------- ------ -------------- ---------------------------------------
  `id`           TEXT   PK             Approval UUID
  `task_id`      TEXT   FK, NOT NULL   Related task
  `stage`        TEXT   NOT NULL       intent, content, design, final_export
  `target_id`    TEXT   NULL           Approved object or version
  `status`       TEXT   NOT NULL       pending, approved, rejected
  `comment`      TEXT   NULL           User feedback
  `decided_at`   TEXT   NULL           Decision time
  `created_at`   TEXT   NOT NULL       Creation time

### 4.12 `exports`

Stores final export attempts.

  ---------------------------------------------------------------------------------
  Column                      Type              Rules             Description
  --------------------------- ----------------- ----------------- -----------------
  `id`                        TEXT              PK                Export UUID

  `task_id`                   TEXT              FK, NOT NULL      Related task

  `status`                    TEXT              NOT NULL          pending, running,
                                                                  completed,
                                                                  failed, partial

  `export_path`               TEXT              NULL              Relative export
                                                                  directory or
                                                                  archive

  `summary_json`              TEXT              NULL              Output summary

  `quality_report_asset_id`   TEXT              NULL              Quality report
                                                                  asset

  `started_at`                TEXT              NULL              Start time

  `completed_at`              TEXT              NULL              End time
  ---------------------------------------------------------------------------------

### 4.13 `workflow_events`

Stores an operational event history.

  Column           Type   Rules          Description
  ---------------- ------ -------------- -------------------------
  `id`             TEXT   PK             Event UUID
  `task_id`        TEXT   FK, NOT NULL   Related task
  `agent_run_id`   TEXT   FK, NULL       Related agent run
  `event_type`     TEXT   NOT NULL       Event name
  `status`         TEXT   NULL           Event status
  `details_json`   TEXT   NULL           Safe structured details
  `created_at`     TEXT   NOT NULL       Event timestamp

Keep event records useful and concise. Do not log credentials, cookies,
or full private browser storage.

------------------------------------------------------------------------

## 5. Project and Task Folder Structure

Use a project folder containing individual task folders. This supports
repeatable content production without mixing unrelated runs.

``` text
ContentPilotAI/
├── app/
│   ├── frontend/
│   └── backend/
├── data/
│   ├── database/
│   │   └── contentpilot.db
│   ├── workspaces/
│   │   └── projects/
│   │       └── project_<project-id>/
│   │           ├── project.json
│   │           └── tasks/
│   │               └── task_<task-id>/
│   │                   ├── 00_Input/
│   │                   │   ├── confirmed_command.txt
│   │                   │   └── transcript.txt
│   │                   ├── 01_Research/
│   │                   │   ├── research_report.md
│   │                   │   ├── research.json
│   │                   │   ├── sources.json
│   │                   │   └── topic_analysis.json
│   │                   ├── 02_Content/
│   │                   │   ├── master_content.md
│   │                   │   ├── linkedin_post.md
│   │                   │   ├── instagram_caption.md
│   │                   │   ├── hashtags.txt
│   │                   │   └── design_prompts.md
│   │                   ├── 03_Designs/
│   │                   │   ├── 01_Canva/
│   │                   │   │   └── canva_design.png
│   │                   │   ├── 02_ChatGPT/
│   │                   │   │   └── chatgpt_generated_image.png
│   │                   │   └── 03_HTML_CSS/
│   │                   │       ├── design.html
│   │                   │       ├── style.css
│   │                   │       └── html_css_design.png
│   │                   ├── 04_Final_Report/
│   │                   │   ├── output_summary.json
│   │                   │   └── quality_report.json
│   │                   └── 99_Temp/
│   ├── temp/
│   ├── logs/
│   └── backups/
├── migrations/
├── tests/
├── .env.example
└── .gitignore
```

### Folder rules

-   `project_<project-id>` is the stable workspace for one project.
-   `task_<task-id>` contains one production run.
-   Use generated IDs, not user-entered titles, as the actual directory
    names.
-   Keep human-readable titles in database metadata and `project.json`.
-   Store paths relative to the configured workspace root in SQLite.
-   Do not allow user input to determine arbitrary filesystem paths.
-   Keep temporary files out of final deliverables.
-   Remove temporary files only after successful processing or an
    explicit cleanup decision.
-   Do not create fake image placeholders for missing Canva or ChatGPT
    downloads.

------------------------------------------------------------------------

## 6. File Naming Convention

Use predictable names for standard outputs.

  Asset               Filename
  ------------------- -------------------------------
  Confirmed command   `confirmed_command.txt`
  Voice transcript    `transcript.txt`
  Research report     `research_report.md`
  Research data       `research.json`
  Source metadata     `sources.json`
  Master content      `master_content.md`
  LinkedIn post       `linkedin_post.md`
  Instagram caption   `instagram_caption.md`
  Hashtags            `hashtags.txt`
  Design prompts      `design_prompts.md`
  Canva image         `canva_design.png`
  ChatGPT image       `chatgpt_generated_image.png`
  HTML source         `design.html`
  CSS source          `style.css`
  HTML/CSS render     `html_css_design.png`
  Output summary      `output_summary.json`
  Quality report      `quality_report.json`

For user uploads, preserve `original_filename` in the database while
storing the file with a safe generated name. If an asset is replaced,
retain the previous version or require explicit replacement
confirmation.

------------------------------------------------------------------------

## 7. Asset Storage Lifecycle

### Lifecycle

1.  **Created:** The workflow creates a file or the user selects an
    upload.
2.  **Temporary:** The file is received in a temporary task-specific
    location.
3.  **Validated:** Format, size, content, and image dimensions are
    checked.
4.  **Stored:** The file is moved to its final task-relative path.
5.  **Registered:** An `assets` row is created with metadata and hash.
6.  **Used:** Other workflow stages reference the asset by ID.
7.  **Exported:** The final report references the asset.
8.  **Archived or deleted:** User-controlled retention policy applies.

### Atomic file handling

For uploads and generated files:

-   Write to a temporary file first.
-   Validate the temporary file.
-   Move it to the final location using an atomic rename where
    supported.
-   Commit the asset database record only after the file is safely
    stored.
-   If database persistence fails, clean up or reconcile the orphaned
    file.
-   If file movement fails, do not create a valid asset record.

This avoids records pointing to files that were never saved
successfully.

------------------------------------------------------------------------

## 8. Example SQLAlchemy Model Pattern

Use SQLAlchemy 2.x declarative models. This example shows the
project/task relationship pattern; implement the remaining tables using
the schema above.

``` python
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def new_id() -> str:
    return str(uuid4())


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Project(Base):
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    slug: Mapped[str] = mapped_column(String(220), unique=True, nullable=False)
    workspace_path: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="active")
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    tasks: Mapped[list["Task"]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan"
    )


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_id)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    niche: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="draft")
    current_stage: Mapped[str | None] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=utc_now)

    project: Mapped["Project"] = relationship(back_populates="tasks")
```

Important implementation details:

-   Enable `PRAGMA foreign_keys=ON` for every SQLite connection.
-   Use Alembic for schema migrations.
-   Add indexes to foreign keys and frequently filtered status/date
    columns.
-   Use SQLAlchemy transactions for related database updates.
-   Store UTC timestamps consistently.
-   Use JSON columns only if the chosen SQLite and SQLAlchemy versions
    support the required behavior; otherwise use validated JSON text.
-   Never rely on JSON blobs for relationships that need querying or
    referential integrity.

------------------------------------------------------------------------

## 9. Pydantic File and Asset Validation

Use Pydantic to validate metadata received by API routes. Validate file
bytes separately using Pillow and trusted MIME detection.

``` python
from pydantic import BaseModel, Field
from typing import Literal


class AssetImportRequest(BaseModel):
    task_id: str
    asset_type: Literal[
        "canva_image",
        "chatgpt_image"
    ]
    original_filename: str = Field(min_length=1, max_length=255)


class AssetMetadata(BaseModel):
    asset_id: str
    task_id: str
    original_filename: str
    relative_path: str
    mime_type: str
    file_size_bytes: int = Field(ge=1)
    sha256: str
    width: int | None = None
    height: int | None = None
    validation_status: Literal["pending", "valid", "invalid"]
```

Never trust the filename extension or browser-provided MIME type as
proof of file content.

------------------------------------------------------------------------

## 10. File Validation Requirements

### Image validation

Use Pillow to:

-   Open and verify the image.
-   Reopen it after verification if pixel access is needed.
-   Read actual format and dimensions.
-   Enforce configured width, height, pixel-count, and file-size limits.
-   Reject corrupted or unsupported images.
-   Record warnings for unusual dimensions or aspect ratios.

Suggested V1 accepted formats:

-   PNG
-   JPEG
-   WebP

### Text and source validation

-   Ensure UTF-8 text can be read.
-   Ensure JSON files parse successfully.
-   Ensure required report files are not empty.
-   Check that HTML and CSS files exist.
-   Do not execute arbitrary uploaded HTML, JavaScript, or other source
    files.
-   Render only application-generated or explicitly approved HTML in a
    controlled context.

### Duplicate detection

Calculate SHA-256 for each asset. If the same hash already exists in the
task:

-   Show the existing asset.
-   Ask whether to reuse it or keep another copy.
-   Do not silently overwrite the original.

------------------------------------------------------------------------

## 11. Export and Completion Rules

The export service creates `04_Final_Report/output_summary.json` and
`quality_report.json`.

Example summary:

``` json
{
  "task_id": "task-example",
  "project_id": "project-example",
  "status": "partially_completed",
  "outputs": {
    "research_report": "valid",
    "master_content": "valid",
    "canva_design": "missing",
    "chatgpt_image": "valid",
    "html_css_design": "valid"
  },
  "missing_assets": [
    "canva_design"
  ],
  "exported_at": "ISO-8601 timestamp"
}
```

### Completion policy

-   `completed`: all required files exist and pass validation.
-   `partially_completed`: some required user-assisted files are missing
    or invalid.
-   `waiting_for_user`: approval or a user download/import is required.
-   `failed`: a required system operation failed and cannot continue
    safely.

A final export can contain the available files and a report of missing
items, but it must not be labelled fully complete if required assets are
absent.

------------------------------------------------------------------------

## 12. Database Indexes and Performance

Add indexes for:

-   `tasks.project_id`
-   `tasks.status`
-   `tasks.created_at`
-   `agent_runs.task_id`
-   `agent_runs.status`
-   `research_sources.task_id`
-   `content_outputs.task_id`
-   `design_workflows.task_id`
-   `assets.task_id`
-   `assets.sha256`
-   `asset_validations.asset_id`
-   `workflow_events.task_id`

For V1, SQLite is sufficient for a local, single-user application with
modest concurrent activity. Use short transactions and avoid holding a
write transaction while an LLM or browser task runs.

Enable WAL mode where appropriate for the local workload. Configure a
reasonable busy timeout and handle `database is locked` errors with
bounded retries.

Consider PostgreSQL only when multi-user access, concurrent writes,
remote deployment, or operational requirements justify it.

------------------------------------------------------------------------

## 13. Backup, Restore, and Deletion

### Backup

A backup must include:

1.  SQLite database using SQLite's backup API or another consistent
    backup method.
2.  Project workspace files.
3.  Relevant application configuration, excluding secrets unless
    securely backed up separately.
4.  A backup manifest with timestamp and version.

Do not copy a live SQLite database file using an ordinary file copy
while writes are occurring unless using a safe backup mechanism.

### Restore

-   Restore the database and matching workspace snapshot together.
-   Verify database integrity.
-   Verify referenced asset paths.
-   Report missing or orphaned files.
-   Do not silently mark broken assets as valid.

### Deletion

When a project or task is deleted:

-   Require user confirmation.
-   Delete only paths resolved under the configured workspace root.
-   Prevent path traversal and symlink escape.
-   Apply database and filesystem deletion in a recoverable sequence.
-   Record the outcome.
-   Offer export/backup before destructive deletion where appropriate.

------------------------------------------------------------------------

## 14. Security Requirements

-   Keep the database and workspace outside public web roots.
-   Restrict API access to authorized tasks and projects.
-   Validate all IDs and paths.
-   Use generated filenames.
-   Prevent path traversal.
-   Validate uploads by actual content.
-   Enforce size and image-pixel limits.
-   Do not execute uploaded files.
-   Keep secrets in environment variables or a secure secret store.
-   Exclude `.env`, database files, user assets, browser profiles, and
    backups from Git.
-   Do not expose absolute server paths in public API responses.
-   Return safe relative paths or authorized download endpoints.

Example `.gitignore`:

``` gitignore
.env
.env.*
!.env.example

/data/
/*.db
*.sqlite
*.sqlite3

__pycache__/
.pytest_cache/
.venv/
node_modules/

browser-profile/
playwright/.auth/
storage-state.json

*.log
```

Adjust ignore patterns to match the actual repository layout.

------------------------------------------------------------------------

## 15. Recommended Backend Directory Structure

``` text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── database.py
│   │   └── logging.py
│   ├── models/
│   │   ├── project.py
│   │   ├── task.py
│   │   ├── agent_run.py
│   │   ├── research.py
│   │   ├── content.py
│   │   ├── design_workflow.py
│   │   ├── asset.py
│   │   ├── approval.py
│   │   └── export.py
│   ├── schemas/
│   │   ├── project.py
│   │   ├── task.py
│   │   ├── agent.py
│   │   ├── research.py
│   │   ├── content.py
│   │   ├── design.py
│   │   └── asset.py
│   ├── repositories/
│   ├── api/
│   │   └── v1/
│   ├── agents/
│   ├── workflows/
│   ├── services/
│   │   ├── workspace_service.py
│   │   ├── asset_service.py
│   │   ├── validation_service.py
│   │   ├── export_service.py
│   │   └── backup_service.py
│   └── utils/
├── migrations/
├── tests/
└── requirements.txt
```

Keep database access in repositories or a clearly defined persistence
layer. Keep filesystem operations in workspace and asset services.
Agents should call services rather than directly manipulating arbitrary
paths or database sessions.

------------------------------------------------------------------------

## 16. Implementation Order

1.  Create the configurable workspace root.
2.  Configure SQLite and foreign-key enforcement.
3.  Implement SQLAlchemy models and Alembic migrations.
4.  Implement projects and tasks.
5.  Implement task input and agent-run persistence.
6.  Implement research, content, and design workflow tables.
7.  Implement the asset registry and secure upload service.
8.  Implement image and file validation.
9.  Implement final export and quality reports.
10. Implement backup, restore, and deletion.
11. Add database, filesystem, and end-to-end tests.

### Minimum tests

-   Project creation creates the expected workspace.
-   Task creation links to the correct project.
-   Foreign-key constraints reject invalid references.
-   Asset import stores a file and matching database record.
-   Invalid or oversized uploads are rejected.
-   Failed database writes do not leave untracked final files.
-   Duplicate assets are detected by hash.
-   Export reports missing assets accurately.
-   Task deletion cannot escape the workspace root.
-   Backup and restore preserve database-to-file references.

------------------------------------------------------------------------

## 17. Final Storage Principles

1.  **SQLite stores metadata; the filesystem stores file contents.**
2.  Every asset belongs to a task and project.
3.  Every task belongs to a project.
4.  Every generated or imported file receives an asset record.
5.  Store relative paths, not arbitrary user-supplied paths.
6.  Preserve versions instead of silently overwriting approved content.
7.  Validate files before marking them usable.
8.  Keep temporary files separate from final deliverables.
9.  Export status must reflect actual file availability.
10. Back up the database and workspace as one consistent unit.

**Recommended V1:** SQLite + SQLAlchemy + Alembic + Pydantic + local
filesystem. This is simple, low-cost, and sufficient for the local-first
single-user version of Skydive ContentPilot AI.
