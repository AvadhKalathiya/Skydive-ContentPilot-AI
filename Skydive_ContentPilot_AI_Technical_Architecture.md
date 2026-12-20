# Skydive ContentPilot AI --- Technical Architecture

## Frontend, Backend, Database, AI Engines, Browser Automation, and Local Storage

**Product:** Skydive ContentPilot AI\
**Version:** V1 Technical Architecture\
**Deployment model:** Local-first desktop development / local web
application\
**Theme reference:** Light UI theme (`#F7F9FC` background, `#FFFFFF`
surfaces, `#2563EB` primary blue)

------------------------------------------------------------------------

## 1. Architecture Overview

Skydive ContentPilot AI is a local-first, voice-controlled content
production application. It accepts a user's voice command, converts it
into a structured task, researches a niche or topic, generates content
and design prompts, coordinates three design workflows, imports external
downloads, validates outputs, and saves a final project folder.

The system is divided into these layers:

1.  **Frontend:** Next.js and TypeScript user interface.
2.  **Backend API:** FastAPI application and task services.
3.  **Workflow orchestration:** LangGraph stateful workflow.
4.  **AI engines:** faster-whisper for speech recognition and Ollama for
    local LLM inference.
5.  **Research and browser automation:** Playwright, public websites,
    and RSS feeds.
6.  **Design engine:** HTML/CSS templates, Playwright rendering, and
    Pillow validation.
7.  **Database:** SQLite for task metadata and workflow state.
8.  **File storage:** Local workspace for research, content, design
    assets, and final projects.

### High-level architecture

``` mermaid
flowchart TB
    U["User"] --> FE["Next.js Frontend"]
    FE --> API["FastAPI Backend"]
    API --> WF["LangGraph Workflow Orchestrator"]

    WF --> VOICE["Voice Service"]
    VOICE --> STT["faster-whisper"]
    WF --> LLM["Ollama Local LLM"]
    WF --> RES["Research Service"]
    RES --> PW["Playwright Browser"]
    RES --> RSS["RSS / Public Sources"]

    WF --> BROWSER["Three-Tab Workflow Controller"]
    BROWSER --> CANVA["Canva Website"]
    BROWSER --> GPT["ChatGPT Website"]

    WF --> DESIGN["HTML/CSS Design Engine"]
    DESIGN --> RENDER["Playwright Renderer"]
    RENDER --> PNG["Local PNG Output"]

    FE --> IMPORT["Asset Import API"]
    CANVA --> IMPORT
    GPT --> IMPORT
    PNG --> STORE["Local Project Storage"]

    API --> DB["SQLite Database"]
    WF --> DB
    IMPORT --> DB
    IMPORT --> STORE

    classDef user fill:#EFF6FF,stroke:#93C5FD,color:#172033,stroke-width:1px;
    classDef app fill:#FFFFFF,stroke:#CBD5E1,color:#172033,stroke-width:1px;
    classDef ai fill:#EEF2FF,stroke:#A5B4FC,color:#172033,stroke-width:1px;
    classDef external fill:#F0FDF4,stroke:#86EFAC,color:#172033,stroke-width:1px;
    classDef storage fill:#FFF7ED,stroke:#FDBA74,color:#172033,stroke-width:1px;
    class U user;
    class FE,API,WF,BROWSER,DESIGN,RENDER,IMPORT app;
    class VOICE,STT,LLM,RES ai;
    class PW,RSS,CANVA,GPT external;
    class PNG,STORE,DB storage;
```

------------------------------------------------------------------------

## 2. Recommended Technology Stack

  -----------------------------------------------------------------------
  Layer                   Technology              Responsibility
  ----------------------- ----------------------- -----------------------
  Frontend                Next.js + TypeScript    Dashboard and user
                                                  interactions

  Styling                 Tailwind CSS            Light theme and
                                                  responsive layout

  UI components           Reusable React          Consistent interface
                          components              

  Backend                 Python + FastAPI        APIs and application
                                                  services

  Validation              Pydantic                Request and structured
                                                  output validation

  Workflow                LangGraph               Stateful multi-stage
                                                  orchestration

  Speech-to-text          faster-whisper          Local voice
                                                  transcription

  Local LLM               Ollama                  Intent extraction,
                                                  research analysis,
                                                  content and code
                                                  generation

  Browser automation      Playwright              Research navigation,
                                                  tab launch, and local
                                                  rendering

  Research inputs         RSS and permitted       Source-backed research
                          public web pages        

  Design                  HTML + CSS              Reusable local graphic
                                                  templates

  Image inspection        Pillow                  Image metadata and
                                                  validation

  Database                SQLite                  Tasks, workflow state,
                                                  metadata, and history

  File storage            Local filesystem        Research, content,
                                                  source code, and images

  Testing                 Pytest + frontend tests Unit, integration, and
                                                  workflow tests
  -----------------------------------------------------------------------

### Local-first principle

The V1 application should not require a paid API, cloud database, or
paid hosting service. Local AI models perform speech recognition and LLM
inference. Public online sources and external websites still require an
internet connection.

------------------------------------------------------------------------

## 3. Frontend Architecture

### Responsibilities

The frontend is responsible for:

-   Recording voice through the browser.
-   Sending audio to the backend.
-   Displaying and editing the transcript.
-   Confirming extracted task details.
-   Showing research findings and source links.
-   Editing and approving the master content brief.
-   Launching or switching to the three design workflows.
-   Importing downloaded assets.
-   Previewing images and validation results.
-   Displaying task progress and project history.

### Frontend structure

``` text
frontend/
├── src/
│   ├── app/
│   │   ├── dashboard/
│   │   ├── voice/
│   │   ├── research/
│   │   ├── content-studio/
│   │   ├── design-studio/
│   │   ├── assets/
│   │   ├── history/
│   │   └── settings/
│   │
│   ├── components/
│   │   ├── layout/
│   │   ├── voice/
│   │   ├── workflow/
│   │   ├── research/
│   │   ├── content/
│   │   ├── design/
│   │   ├── assets/
│   │   └── ui/
│   │
│   ├── hooks/
│   │   ├── useRecorder.ts
│   │   ├── useTask.ts
│   │   └── useTaskEvents.ts
│   │
│   ├── lib/
│   │   ├── api.ts
│   │   ├── types.ts
│   │   └── utils.ts
│   │
│   └── styles/
│       └── globals.css
│
├── public/
└── package.json
```

### Frontend state

Use server-backed task state as the source of truth. The frontend may
maintain temporary UI state for:

-   Recording state.
-   Transcript edits before submission.
-   Open panels and selected tabs.
-   Unsaved content edits.
-   Image preview selection.
-   File upload progress.

Do not treat local UI state as proof that a backend task or external
browser action completed.

### Task progress updates

Use Server-Sent Events (SSE) for task progress and activity updates in
V1.

Example event types:

-   `task.created`
-   `voice.transcription.started`
-   `voice.transcription.completed`
-   `intent.validation.completed`
-   `research.started`
-   `research.source.collected`
-   `research.completed`
-   `content.generated`
-   `approval.required`
-   `design.workflow.opened`
-   `design.asset.imported`
-   `design.render.completed`
-   `quality.validation.completed`
-   `task.completed`
-   `task.failed`

Use polling as a fallback if an event stream disconnects.

------------------------------------------------------------------------

## 4. Backend Architecture

### Responsibilities

FastAPI is the main application backend. It should expose APIs, validate
input, coordinate services, persist task state, and return structured
results.

The backend should not place all business logic inside route handlers.
Keep API routes thin and put application logic in services and workflow
nodes.

### Backend structure

``` text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   ├── security.py
│   │   └── paths.py
│   │
│   ├── api/
│   │   ├── routes/
│   │   │   ├── voice.py
│   │   │   ├── tasks.py
│   │   │   ├── research.py
│   │   │   ├── content.py
│   │   │   ├── designs.py
│   │   │   ├── assets.py
│   │   │   ├── history.py
│   │   │   └── settings.py
│   │   └── dependencies.py
│   │
│   ├── schemas/
│   │   ├── voice.py
│   │   ├── task.py
│   │   ├── intent.py
│   │   ├── research.py
│   │   ├── content.py
│   │   ├── design.py
│   │   └── asset.py
│   │
│   ├── services/
│   │   ├── transcription_service.py
│   │   ├── llm_service.py
│   │   ├── research_service.py
│   │   ├── browser_service.py
│   │   ├── content_service.py
│   │   ├── design_service.py
│   │   ├── asset_service.py
│   │   └── export_service.py
│   │
│   ├── agents/
│   │   ├── intent_agent.py
│   │   ├── research_agent.py
│   │   ├── analysis_content_agent.py
│   │   ├── design_prompt_agent.py
│   │   └── quality_agent.py
│   │
│   ├── workflows/
│   │   ├── content_workflow.py
│   │   ├── workflow_state.py
│   │   └── nodes/
│   │
│   ├── browser/
│   │   ├── browser_manager.py
│   │   ├── research_browser.py
│   │   └── design_tabs.py
│   │
│   ├── rendering/
│   │   ├── template_engine.py
│   │   ├── html_renderer.py
│   │   └── image_validator.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   ├── models.py
│   │   └── repositories/
│   │
│   └── storage/
│       ├── workspace_manager.py
│       └── file_validation.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── workflow/
│
├── requirements.txt
└── pyproject.toml
```

### Backend design rules

-   Use Pydantic schemas at API boundaries.
-   Keep routes thin.
-   Keep workflow logic in LangGraph nodes.
-   Keep browser operations in dedicated browser services.
-   Keep file operations in a workspace manager.
-   Keep database access behind repositories or focused data-access
    functions.
-   Use structured logging with task IDs.
-   Return meaningful errors and HTTP status codes.
-   Never allow an LLM to construct unrestricted filesystem paths or
    execute arbitrary shell commands.

------------------------------------------------------------------------

## 5. AI Engines and Agent Responsibilities

The application uses a small number of specialized workflow agents
coordinated by LangGraph. They are logical agents or nodes in one
application, not necessarily separate deployed services.

### 5.1 Voice Recognition Engine --- faster-whisper

**Purpose:** Convert the user's spoken command into text locally.

Responsibilities:

-   Accept supported audio formats.
-   Validate audio size and duration.
-   Transcribe speech.
-   Return recognized text and useful metadata.
-   Report transcription errors.

The user must be able to correct the transcript before task execution.

### 5.2 Intent Agent --- Ollama

**Purpose:** Understand what the user wants to create.

Responsibilities:

-   Extract niche and topic.
-   Extract region and research period.
-   Identify platforms and deliverables.
-   Identify tone, audience, and language.
-   Detect missing or ambiguous details.
-   Return structured JSON validated by Pydantic.

Do not let the LLM directly start arbitrary tools. The backend validates
the intent and decides which workflow actions are permitted.

### 5.3 Trend Research Agent

**Purpose:** Gather information from permitted public sources.

Responsibilities:

-   Search public research sources.
-   Read RSS feeds.
-   Use browser automation where permitted.
-   Collect source titles, URLs, dates, and evidence.
-   Identify candidate topics or supporting angles.
-   Rank candidates transparently.
-   Save research results.

Research limitations:

-   Do not fabricate search metrics or trend values.
-   Do not assume public Google Trends pages provide a guaranteed API.
-   Respect website terms, robots.txt, rate limits, and access
    restrictions.
-   Do not bypass login or CAPTCHA.

### 5.4 Analysis and Content Generation Agent --- Ollama

**Purpose:** Convert research into a master content brief.

Outputs:

-   Selected topic and content angle.
-   Headline and hook.
-   LinkedIn post.
-   Instagram caption.
-   Hashtags.
-   Call to action.
-   Canva design brief.
-   ChatGPT image-generation prompt.
-   Structured HTML/CSS design content.
-   Supporting source IDs.

Use structured output schemas and validate required fields.

### 5.5 Design Workflow Controller --- Playwright

**Purpose:** Coordinate the three design workflows.

**Canva workflow:**

-   Open Canva in a browser tab.
-   Present the design brief and content in ContentPilot.
-   Let the user select, edit, and download a design.
-   Wait for the user to import the downloaded image.

**ChatGPT workflow:**

-   Open ChatGPT in a second tab.
-   Prepare a copy-ready image-generation prompt.
-   Let the user submit the prompt, review, and download.
-   Wait for the user to import the image.

**HTML/CSS workflow:**

-   Populate local templates from structured content.
-   Render using Playwright.
-   Export a PNG.
-   Preserve HTML and CSS source files.

The browser controller must track actual workflow states. Opening a tab
does not mean that a design was generated or downloaded.

### 5.6 Quality and Export Agent

**Purpose:** Validate outputs and prepare the final project folder.

Use deterministic Python checks wherever possible.

Responsibilities:

-   Check required files.
-   Validate supported image formats.
-   Read image dimensions.
-   Verify that HTML/CSS source files exist.
-   Confirm research and content files exist.
-   Detect missing assets.
-   Produce a quality report.
-   Organize files safely.

Do not rely on an LLM alone for file, image, or completion validation.

------------------------------------------------------------------------

## 6. LangGraph Workflow Orchestration

LangGraph coordinates the application stages using shared state,
conditional transitions, checkpoints, and recoverable execution.

### Workflow graph

``` mermaid
flowchart TD
    A["Voice Input"] --> B["Transcribe Audio"]
    B --> C["Extract Intent"]
    C --> D{"Valid Task?"}
    D -->|No| E["Ask User to Clarify"]
    E --> C
    D -->|Yes| F["Research Topic"]
    F --> G["Analyze Research"]
    G --> H["Generate Master Content"]
    H --> I{"User Approved?"}
    I -->|No| J["Edit Content"]
    J --> I
    I -->|Yes| K["Launch Design Workflows"]
    K --> L["Open Canva and ChatGPT"]
    K --> M["Generate HTML/CSS Design"]
    L --> N["Wait for External Downloads"]
    M --> O["Validate Local Design"]
    N --> P["Import Assets"]
    O --> P
    P --> Q["Quality Check"]
    Q --> R{"All Required Outputs Valid?"}
    R -->|No| S["Request Missing Asset or Retry"]
    S --> P
    R -->|Yes| T["Organize Final Project"]
    T --> U["Complete Task"]
```

### Suggested graph nodes

1.  `transcribe_voice`
2.  `extract_intent`
3.  `validate_task`
4.  `research_topic`
5.  `analyze_research`
6.  `generate_master_content`
7.  `await_content_approval`
8.  `launch_design_workflows`
9.  `generate_html_css_design`
10. `await_external_assets`
11. `import_assets`
12. `validate_outputs`
13. `organize_project`
14. `complete_task`

### Shared workflow state

``` python
class ContentWorkflowState(TypedDict, total=False):
    task_id: str
    user_command: str
    transcript: str
    intent: dict
    research_results: dict
    sources: list
    selected_topic: str
    master_content: dict
    design_prompts: dict
    content_approved: bool
    design_workflow_status: dict
    generated_assets: list
    imported_assets: list
    validation_results: dict
    errors: list
    current_stage: str
    overall_status: str
```

Use checkpoint persistence so interrupted tasks can resume from a safe
point. Do not repeat completed external actions automatically.

------------------------------------------------------------------------

## 7. Three-Tab Browser Architecture

The three design workflows share the same approved master content brief.

### Browser workflow

``` mermaid
flowchart LR
    A["Approved Master Brief"] --> B["Browser Controller"]
    B --> C["Tab 1: Canva"]
    B --> D["Tab 2: ChatGPT"]
    A --> E["Local HTML/CSS Renderer"]
    C --> F["User Downloads Canva Image"]
    D --> G["User Downloads ChatGPT Image"]
    E --> H["Generated Local PNG"]
    F --> I["Asset Import Manager"]
    G --> I
    H --> I
    I --> J["Validated Design Package"]
```

### Browser implementation considerations

-   Use Playwright with an explicitly managed browser context.
-   Keep browser profiles and authentication data in a private local
    directory.
-   Never commit browser session files or cookies to Git.
-   Prefer stable, user-visible navigation rather than fragile
    selectors.
-   Do not bypass authentication, CAPTCHA, or access restrictions.
-   Avoid automating external actions that require user judgment.
-   Provide copy-ready prompts and manual import as reliable fallbacks.
-   If an external site changes or is unavailable, local HTML/CSS
    generation must remain usable.

### Browser ownership

Use a single browser manager for lifecycle and task association. Avoid
launching duplicate browser instances for each workflow stage unless
there is a clear isolation requirement.

------------------------------------------------------------------------

## 8. Database Architecture --- SQLite

SQLite stores structured metadata and workflow state. Large image and
audio files should normally be stored in the filesystem, with their
relative paths and metadata stored in SQLite.

### Suggested tables

  Table                 Purpose
  --------------------- ---------------------------------------
  `tasks`               Main task record and overall status
  `task_steps`          Workflow stages and execution state
  `task_events`         Progress and activity history
  `research_topics`     Candidate and selected topics
  `research_sources`    Source metadata and URLs
  `generated_content`   Master brief and platform copy
  `design_workflows`    Canva, ChatGPT, and HTML/CSS statuses
  `generated_assets`    Generated and imported asset metadata
  `brand_settings`      Brand name, logo, colors, and fonts

### Example relationships

``` mermaid
erDiagram
    TASKS ||--o{ TASK_STEPS : contains
    TASKS ||--o{ TASK_EVENTS : records
    TASKS ||--o{ RESEARCH_TOPICS : discovers
    TASKS ||--o{ RESEARCH_SOURCES : cites
    TASKS ||--o{ GENERATED_CONTENT : creates
    TASKS ||--o{ DESIGN_WORKFLOWS : coordinates
    TASKS ||--o{ GENERATED_ASSETS : stores
    BRAND_SETTINGS ||--o{ TASKS : configures
```

### Data model guidance

**tasks**

-   `id`
-   `user_command`
-   `transcript`
-   `status`
-   `current_stage`
-   `created_at`
-   `updated_at`
-   `completed_at`

**task_steps**

-   `id`
-   `task_id`
-   `stage_name`
-   `status`
-   `attempt_count`
-   `started_at`
-   `completed_at`
-   `error_message`

**research_sources**

-   `id`
-   `task_id`
-   `title`
-   `url`
-   `domain`
-   `published_at`
-   `retrieved_at`
-   `summary`

**generated_content**

-   `id`
-   `task_id`
-   `content_type`
-   `content_json`
-   `version`
-   `approved_at`

**design_workflows**

-   `id`
-   `task_id`
-   `workflow_type`
-   `status`
-   `external_url`
-   `updated_at`

**generated_assets**

-   `id`
-   `task_id`
-   `workflow_type`
-   `asset_type`
-   `relative_path`
-   `mime_type`
-   `width`
-   `height`
-   `file_size`
-   `validation_status`
-   `created_at`

Use foreign keys, indexes on task IDs and statuses, and database
transactions for related updates.

------------------------------------------------------------------------

## 9. Local File Storage Architecture

Keep generated files inside one configured application workspace.

### Recommended layout

``` text
workspace/
├── temp/
│   ├── audio/
│   └── uploads/
│
├── browser_profiles/
│   └── private_local_profile/
│
├── templates/
│   ├── square_post/
│   └── brand_templates/
│
├── output/
│   └── Final_Projects/
│       └── {project_id}/
│           ├── 01_Research/
│           ├── 02_Content/
│           ├── 03_Designs/
│           │   ├── 01_Canva/
│           │   ├── 02_ChatGPT/
│           │   └── 03_HTML_CSS/
│           └── 04_Final_Report/
│
└── logs/
```

### File storage rules

-   Store paths relative to the configured workspace.
-   Generate safe filenames from application-controlled IDs.
-   Validate file type and size on import.
-   Never trust a filename or path supplied by an LLM.
-   Prevent path traversal.
-   Avoid overwriting an existing project without confirmation.
-   Keep temporary audio and upload files separate from final
    deliverables.
-   Provide a cleanup policy for temporary files.
-   Keep private browser profiles outside the Git repository.

------------------------------------------------------------------------

## 10. HTML/CSS Design Engine

### Purpose

Generate the third design output entirely locally.

### Pipeline

1.  Receive approved structured design content.
2.  Select a reusable HTML/CSS template.
3.  Populate text, colors, typography, and logo.
4.  Render in a local browser using Playwright.
5.  Capture PNG at the required dimensions.
6.  Validate the resulting image with Pillow.
7.  Save HTML, CSS, and PNG files.

### Default export sizes

  Platform/design              Dimensions
  ------------------------- -------------
  Square social graphic       1080 × 1080
  LinkedIn square variant     1200 × 1200

### Design engine components

-   Template registry.
-   Brand settings loader.
-   Content-to-template mapper.
-   HTML/CSS renderer.
-   Screenshot exporter.
-   Image dimension validator.
-   Text overflow checks.

Use deterministic templates for layout. Let the LLM provide structured
copy and design suggestions rather than unrestricted browser scripts.

------------------------------------------------------------------------

## 11. API Architecture

### Voice

  Method   Endpoint                  Purpose
  -------- ------------------------- ---------------------------
  POST     `/api/voice/transcribe`   Transcribe uploaded audio

### Tasks

  Method   Endpoint                         Purpose
  -------- -------------------------------- ---------------------------
  POST     `/api/tasks`                     Create a task
  GET      `/api/tasks/{task_id}`           Get task status
  GET      `/api/tasks/{task_id}/events`    Stream task events
  POST     `/api/tasks/{task_id}/approve`   Approve content or stage
  POST     `/api/tasks/{task_id}/retry`     Retry a recoverable stage

### Research and content

  Method   Endpoint                          Purpose
  -------- --------------------------------- -----------------------
  GET      `/api/tasks/{task_id}/research`   Get research findings
  GET      `/api/tasks/{task_id}/sources`    Get source list
  GET      `/api/tasks/{task_id}/content`    Get generated content
  PUT      `/api/tasks/{task_id}/content`    Save user edits

### Design and assets

  --------------------------------------------------------------------------------------------------
  Method                  Endpoint                                           Purpose
  ----------------------- -------------------------------------------------- -----------------------
  POST                    `/api/tasks/{task_id}/design-tabs/launch`          Launch external design
                                                                             tabs

  GET                     `/api/tasks/{task_id}/design-tabs/status`          Get design workflow
                                                                             states

  POST                    `/api/tasks/{task_id}/html-design/render`          Render local graphic

  POST                    `/api/tasks/{task_id}/assets/import`               Import downloaded asset

  GET                     `/api/tasks/{task_id}/assets`                      List task assets

  POST                    `/api/tasks/{task_id}/assets/{asset_id}/replace`   Replace an asset

  GET                     `/api/tasks/{task_id}/files`                       List final files
  --------------------------------------------------------------------------------------------------

### Settings and history

  Method   Endpoint          Purpose
  -------- ----------------- ------------------------
  GET      `/api/history`    List previous projects
  GET      `/api/settings`   Read settings
  PUT      `/api/settings`   Update settings

Use consistent response schemas, validation, and HTTP status codes. For
long-running work, create the task first and return its task ID; the
frontend then subscribes to task events.

------------------------------------------------------------------------

## 12. Local Runtime and Process Architecture

### Recommended local services

For the MVP, keep the deployment simple:

-   Next.js development server.
-   FastAPI application server.
-   Ollama local service.
-   SQLite database file.
-   Local filesystem workspace.
-   Playwright-managed browser process.

faster-whisper can run inside the backend process initially. If model
loading or inference blocks API responsiveness, move transcription into
a worker process.

### Runtime view

``` mermaid
flowchart TB
    subgraph LOCAL["User Computer"]
        FE["Next.js :3000"]
        API["FastAPI :8000"]
        OL["Ollama local service"]
        DB["SQLite file"]
        FS["Workspace folders"]
        PW["Playwright browser"]
        STT["faster-whisper runtime"]
    end

    USER["User Browser"] --> FE
    FE --> API
    API --> OL
    API --> STT
    API --> PW
    API --> DB
    API --> FS
    PW --> FS
```

Port numbers are suggested development defaults and can be changed in
configuration.

------------------------------------------------------------------------

## 13. Configuration and Environment Variables

Use an `.env.example` file for local configuration.

``` env
APP_ENV=development
APP_HOST=127.0.0.1
APP_PORT=8000

FRONTEND_ORIGIN=http://localhost:3000

DATABASE_URL=sqlite:///./data/contentpilot.db
WORKSPACE_DIR=./workspace

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=your-installed-local-model

WHISPER_MODEL=small
WHISPER_DEVICE=auto
WHISPER_COMPUTE_TYPE=int8

PLAYWRIGHT_HEADLESS=false
BROWSER_PROFILE_DIR=./workspace/browser_profiles/private_local_profile

MAX_UPLOAD_MB=20
```

These are example configuration values, not guarantees that a particular
model or device will work. Document the model installation and hardware
requirements.

Never place passwords, private cookies, or API secrets in source
control.

------------------------------------------------------------------------

## 14. Security and Privacy Architecture

-   Bind local services to localhost by default.
-   Do not expose the local API publicly without an explicit security
    design.
-   Validate audio and image uploads.
-   Restrict all file access to the configured workspace.
-   Use safe generated filenames.
-   Prevent path traversal and arbitrary file reads.
-   Do not allow the LLM to execute arbitrary shell commands.
-   Do not expose browser cookies or authentication storage to the
    frontend.
-   Keep browser profiles private and out of Git.
-   Do not bypass website access controls, CAPTCHA, or authentication.
-   Respect public website terms and rate limits.
-   Require user approval for external actions.
-   Log task events without storing unnecessary sensitive content.
-   Provide a way to delete local task data and generated assets.

------------------------------------------------------------------------

## 15. Error Handling and Recovery

  -----------------------------------------------------------------------
  Failure                             Handling
  ----------------------------------- -----------------------------------
  Microphone unavailable              Offer manual text command

  Speech recognition fails            Allow retry or transcript
                                      correction

  Ollama unavailable                  Show setup instructions; do not
                                      silently use a paid API

  Research source unavailable         Try another permitted source and
                                      record the limitation

  Browser launch fails                Show an actionable error and
                                      preserve task state

  Canva or ChatGPT unavailable        Keep that workflow pending;
                                      continue local design

  HTML rendering fails                Save error details and allow local
                                      retry

  Invalid image upload                Reject file and explain the reason

  SQLite write failure                Stop unsafe continuation and report
                                      error

  Application interrupted             Resume from last safe checkpoint
  -----------------------------------------------------------------------

Use bounded retries and record attempt counts. Do not repeat external
user actions automatically.

------------------------------------------------------------------------

## 16. Testing Strategy

### Unit tests

-   Intent schema validation.
-   Research source parsing.
-   Topic ranking logic.
-   Content schema validation.
-   Filename sanitization.
-   Image dimension validation.
-   Workspace path restrictions.
-   Task status transitions.

### Integration tests

-   FastAPI task creation.
-   SQLite persistence.
-   Ollama service availability handling.
-   faster-whisper transcription service.
-   Playwright local HTML rendering.
-   Asset upload and import.
-   Project folder generation.

### Workflow tests

-   Voice command to validated task.
-   Research to master content brief.
-   Approval to three design workflow states.
-   Local HTML/CSS rendering.
-   External asset import.
-   Quality validation and final export.
-   Recovery after a recoverable failure.

### End-to-end acceptance scenario

Given a confirmed voice request:

1.  The system transcribes and validates the command.
2.  It researches the requested topic.
3.  It produces an editable master content brief.
4.  It opens the Canva and ChatGPT workflows.
5.  It generates a local HTML/CSS design.
6.  It imports the two user-downloaded images.
7.  It validates all three design assets.
8.  It saves the project folder and completion report.

Use mock fixtures for automated tests. Do not depend on live Canva or
ChatGPT websites for every CI test.

------------------------------------------------------------------------

## 17. Local Cost and Resource Considerations

The V1 can avoid paid software and API expenditure by using open-source
local components and free website tiers.

  -----------------------------------------------------------------------
  Component               Cost approach           Important limitation
  ----------------------- ----------------------- -----------------------
  Next.js / FastAPI       Open source             Local setup required

  SQLite                  Built in                Local database only

  faster-whisper          Open source             Uses local CPU/GPU
                                                  resources

  Ollama                  Open source             Model size depends on
                                                  available RAM/VRAM

  LangGraph               Open source framework   Application
                                                  implementation required

  Playwright              Open source             Browser maintenance
                                                  required

  Public research         Public websites / RSS   Availability and terms
                                                  vary

  Canva                   Free account workflow   Free feature limits

  ChatGPT                 Free account workflow   Usage limits and manual
                                                  interaction

  HTML/CSS rendering      Local browser           Uses local CPU and
                                                  memory
  -----------------------------------------------------------------------

**₹0 means no required paid API, database, or hosting for the local
MVP.** It does not mean zero hardware, electricity, or internet cost.
The user must have a computer capable of running the selected local
models.

Do not promise unlimited image generation or fully unattended
Canva/ChatGPT automation.

------------------------------------------------------------------------

## 18. Recommended Implementation Sequence

### Phase 1 --- Application foundation

-   Create frontend and backend projects.
-   Configure SQLite.
-   Create workspace manager.
-   Implement task creation and status APIs.
-   Build the light-theme dashboard shell.

### Phase 2 --- Voice and intent

-   Implement microphone recording.
-   Integrate faster-whisper.
-   Add transcript editing.
-   Add Ollama intent extraction.
-   Validate structured task objects.

### Phase 3 --- Research and content

-   Build research source adapters.
-   Collect source metadata.
-   Implement topic analysis.
-   Generate master content brief.
-   Add user editing and approval.

### Phase 4 --- Three design workflows

-   Implement browser manager.
-   Open Canva and ChatGPT tabs.
-   Prepare copy-ready briefs and prompts.
-   Track user-assisted workflow states.
-   Implement HTML/CSS rendering.

### Phase 5 --- Asset manager and export

-   Implement upload and drag-and-drop import.
-   Validate images.
-   Generate final project folders.
-   Store asset metadata.
-   Build the final project gallery.

### Phase 6 --- Reliability and release

-   Add LangGraph checkpoints.
-   Implement retries and recovery.
-   Add unit, integration, and workflow tests.
-   Document local installation.
-   Record a complete end-to-end demonstration.

------------------------------------------------------------------------

## 19. Architecture Acceptance Criteria

The architecture is accepted when:

1.  Frontend and backend run locally.
2.  The frontend communicates with FastAPI through documented APIs.
3.  Voice transcription runs locally.
4.  Intent extraction returns validated structured data.
5.  LangGraph coordinates task stages and checkpoints.
6.  Research sources are stored with metadata.
7.  Content generation produces a validated master brief.
8.  Canva and ChatGPT tabs can be opened as user-assisted workflows.
9.  HTML/CSS graphics render locally and reproducibly.
10. Imported assets are validated and linked to the correct task.
11. SQLite stores task and workflow metadata.
12. The final project folder is generated safely.
13. Failures are visible and recoverable.
14. Secrets and browser sessions are excluded from source control.
15. Automated tests cover the critical local workflows.

------------------------------------------------------------------------

## 20. Final Architecture Summary

**Frontend:** Next.js + TypeScript + Tailwind CSS\
**Backend:** Python + FastAPI + Pydantic\
**Orchestration:** LangGraph\
**Speech recognition:** faster-whisper\
**Local LLM:** Ollama\
**Research:** Playwright + RSS + permitted public sources\
**External design workflows:** Canva and ChatGPT browser tabs with user
approval\
**Local design engine:** HTML + CSS + Playwright + Pillow\
**Database:** SQLite\
**Storage:** Local filesystem\
**Testing:** Pytest and end-to-end workflow tests

### Final system flow

**Voice Input → Transcription → Intent Extraction → Research → Analysis
→ Content Generation → User Approval → Canva + ChatGPT + HTML/CSS →
Asset Import → Quality Validation → Final Project Folder.**

The architecture is intentionally local-first and medium-complexity.
Build it as one modular application with clear service boundaries before
considering separate microservices or cloud deployment.
