# Skydive ContentPilot AI

## Voice-Controlled Autonomous Content Creation & Multi-Agent Automation Platform

**Product type:** Local-first, voice-controlled AI content production
platform\
**Version:** V1 Product Definition\
**Primary goal:** Turn one natural-language voice command into a
researched, written, designed, quality-checked content package using
three coordinated design workflows: Canva, ChatGPT image generation, and
a local HTML/CSS renderer.

------------------------------------------------------------------------

## 1. Product Overview

Skydive ContentPilot AI is a voice-controlled, semi-autonomous content
production platform. A user speaks a niche, topic, or content request.
The system transcribes the command, understands the intent, researches
relevant information, analyzes the findings, generates platform-ready
content and design instructions, then coordinates three design
workflows.

The three design workflows are:

1.  **Canva workflow:** Open Canva in a browser tab and prepare the user
    to manually search, select, edit, and download a design.
2.  **ChatGPT image workflow:** Open ChatGPT in a second browser tab
    with a prepared image-generation prompt. The user submits the
    prompt, reviews the generated image, and downloads it.
3.  **HTML/CSS workflow:** Generate HTML and CSS locally, render the
    design in a browser, and export a PNG automatically.

The Output Manager then collects the downloaded Canva and ChatGPT images
together with the locally generated HTML/CSS image, arranges all assets
in a structured project folder, and produces a completion report.

**Product principle:** Automate research, analysis, content preparation,
workflow coordination, local design generation, validation, and file
organization. Keep external website actions that are unreliable or
require user judgment under human control.

This is not a Canva clone, ChatGPT clone, generic chatbot, or automatic
social-media publishing platform.

## 2. Core User Experience

The user should be able to start a complete content task from one voice
command.

### Example voice command

> "Research trending AI agent topics in India. Select a strong topic and
> prepare a LinkedIn post, Instagram caption, and three different social
> media designs."

### Expected experience

1.  The user presses the microphone button and speaks.
2.  The application transcribes the voice command.
3.  The Intent Agent extracts the niche, topic, region, time range,
    platforms, and requested deliverables.
4.  The Research Agent gathers relevant information and source links.
5.  The Analysis and Content Agent selects or refines the topic and
    creates the master content brief.
6.  The application opens three coordinated working tabs: Canva,
    ChatGPT, and the local HTML/CSS design workspace.
7.  The user completes the manual Canva and ChatGPT actions.
8.  The HTML/CSS design is generated and exported automatically.
9.  The user imports or confirms the Canva and ChatGPT downloads.
10. The Output Manager validates and organizes all files.
11. The dashboard displays the completed project and its outputs.

The user must be able to review and edit the transcript and content
brief before the external design workflows begin.

## 3. Product Goals

-   Voice-first task creation.
-   User-provided niche or topic support.
-   Source-backed trend and topic research.
-   Structured analysis and content generation.
-   Three coordinated design workflows.
-   Local HTML/CSS graphic generation.
-   Reliable collection of manually downloaded assets.
-   Organized project folders and task history.
-   Local-first operation with no required paid API.
-   Clear progress, errors, approval points, and completion status.

## 4. Explicit V1 Scope

### Included

-   Browser microphone input.
-   Local speech-to-text using faster-whisper.
-   Intent extraction and structured task validation.
-   User-provided niche/topic and optional trend discovery.
-   Public-source research using browser automation and RSS feeds.
-   Research analysis and topic selection.
-   LinkedIn and Instagram content generation.
-   Master design brief and image prompt generation.
-   Three-tab workflow launcher.
-   Canva manual design workflow.
-   ChatGPT manual image-generation workflow.
-   Local HTML/CSS design generation.
-   PNG rendering and export.
-   Manual download import and file matching.
-   Output validation and project-folder organization.
-   SQLite task history and workflow status.
-   Retry and recoverable task execution.

### Excluded from V1

-   Automatic publishing to LinkedIn or Instagram.
-   Automatic Canva editing or guaranteed Canva downloads.
-   Unattended ChatGPT prompt submission or image downloads.
-   Bypassing login, CAPTCHA, access restrictions, or website controls.
-   Paid search APIs or paid LLM APIs.
-   Multi-user SaaS, billing, team permissions, and cloud deployment.
-   Guaranteed real-time trend metrics where the source does not provide
    them.

## 5. End-to-End Workflow

``` mermaid
flowchart TD
    A["User speaks a command"] --> B["Voice capture"]
    B --> C["faster-whisper transcription"]
    C --> D["Intent extraction and validation"]
    D --> E{"Task complete and clear?"}
    E -->|No| F["Ask user to clarify"]
    F --> D
    E -->|Yes| G["Research Agent"]
    G --> H["Analysis and Content Agent"]
    H --> I["Master Content Brief"]
    I --> J["Three-tab Workflow Controller"]
    J --> K["Tab 1: Canva - manual design"]
    J --> L["Tab 2: ChatGPT - manual image generation"]
    I --> M["Tab 3: Local HTML/CSS generator"]
    M --> N["Render and export PNG"]
    K --> O["Download/import manager"]
    L --> O
    N --> O
    O --> P["Validate assets and organize files"]
    P --> Q["Final project folder and report"]
```

### Stage 1 --- Voice Input and Intent Agent

**Purpose:** Convert the user's spoken request into a validated content
task.

Responsibilities:

-   Start and stop microphone recording.
-   Capture audio in the browser.
-   Send audio to the local transcription service.
-   Transcribe using faster-whisper.
-   Display the transcript for correction.
-   Extract task parameters.
-   Ask a clarification question if essential information is missing.
-   Create a validated task object.

Example task object:

``` json
{
  "niche": "AI Engineering",
  "topic": "AI Agents",
  "region": "India",
  "research_period": "Last 7 days",
  "platforms": ["LinkedIn", "Instagram"],
  "deliverables": [
    "research_report",
    "linkedin_post",
    "instagram_caption",
    "canva_design",
    "chatgpt_image",
    "html_css_design"
  ],
  "approval_required": true
}
```

Suggested fields:

-   `niche`
-   `topic`
-   `region`
-   `research_period`
-   `platforms`
-   `tone`
-   `brand_settings`
-   `deliverables`
-   `approval_required`

The user may supply a specific topic or ask the system to discover a
topic within a niche. Do not silently replace a user-specified topic.

### Stage 2 --- Trend Research Agent

**Purpose:** Gather useful, relevant, source-backed information for the
requested niche or topic.

Research sources:

-   Public Google Trends website.
-   Public Google Search results.
-   Relevant RSS feeds.
-   Official company blogs and announcements.
-   Public research and technology publications.

Responsibilities:

1.  Interpret the requested niche, topic, region, and period.
2.  Search relevant public sources.
3.  Collect titles, URLs, publication dates, and useful excerpts.
4.  Identify candidate topics or supporting angles.
5.  Rank candidates using transparent relevance criteria.
6.  Save research findings and source references.
7.  Report when evidence or trend data is unavailable.

Research rules:

-   Prefer primary and official sources.
-   Use at least three independent relevant sources when available.
-   Do not invent search volume, growth rates, rankings, or trend
    scores.
-   Distinguish verified facts from analysis and recommendations.
-   Record the actual region and period searched.
-   Respect robots.txt, website terms, rate limits, and access controls.
-   Do not bypass CAPTCHA or login restrictions.
-   If the user provides a specific topic, research that topic rather
    than forcing an unrelated trending topic.

Expected outputs:

-   `research_report.md`
-   `research.json`
-   `sources.json`
-   `topic_analysis.json`

### Stage 3 --- Analysis and Content Generation Agent

**Purpose:** Turn research into one consistent master content brief and
platform-ready copy.

Use a local Ollama model for inference.

Responsibilities:

-   Summarize research.
-   Identify the strongest angle for the target audience.
-   Separate facts from interpretation.
-   Generate a headline and opening hook.
-   Generate a LinkedIn post.
-   Generate an Instagram caption.
-   Generate relevant hashtags and a call to action.
-   Create a design brief for each design workflow.
-   Create a detailed ChatGPT image-generation prompt.
-   Create structured content for the HTML/CSS renderer.
-   Preserve source references for factual claims.

Expected master content brief:

``` json
{
  "selected_topic": "AI Agents",
  "audience": "AI and technology professionals",
  "headline": "How AI Agents Are Changing Software Workflows",
  "key_points": [
    "Research-backed point one",
    "Research-backed point two",
    "Research-backed point three"
  ],
  "linkedin_post": "...",
  "instagram_caption": "...",
  "hashtags": ["#AIAgents", "#AIEngineering"],
  "call_to_action": "...",
  "canva_design_brief": "...",
  "chatgpt_image_prompt": "...",
  "html_css_design_content": {
    "title": "...",
    "subtitle": "...",
    "supporting_text": "..."
  },
  "source_ids": ["source_001", "source_002"]
}
```

Content rules:

-   Use clear, professional English by default.
-   Adapt writing to each platform.
-   Avoid fabricated statistics and unsupported claims.
-   Do not copy other creators' posts.
-   Keep the content and design messages consistent across all three
    outputs.
-   Allow the user to edit and approve the master brief before opening
    the design workflows.

### Stage 4 --- Three-Tab Design Workflow

**Purpose:** Coordinate three different design methods using the same
approved content brief.

#### Tab 1 --- Canva Manual Design

Website: https://www.canva.com/

Automation:

1.  Open Canva in a browser tab.
2.  Navigate to the relevant design area where possible.
3.  Display the design brief and copy-ready text in the ContentPilot
    dashboard.
4.  Let the user search templates, choose a design, edit, and download.
5.  Let the user import or select the downloaded file in ContentPilot.

Human actions:

-   Select the template.
-   Review and edit the design.
-   Download the final image.

Do not claim that Canva has been edited or a file downloaded unless the
application verifies the action or the user imports the file.

#### Tab 2 --- ChatGPT Image Generation

Website: https://chatgpt.com/

Automation:

1.  Open ChatGPT in a second browser tab.
2.  Prepare the image-generation prompt from the approved master brief.
3.  Show a copy-ready prompt in the ContentPilot dashboard.
4.  Provide a clear action for the user to copy the prompt or paste it
    manually.
5.  Let the user submit the prompt, review the image, and download it.
6.  Let the user import or select the downloaded image in ContentPilot.

Human actions:

-   Submit the prompt.
-   Review the generated image.
-   Download the selected image.

Do not assume that a logged-in ChatGPT session, image generation, or
download is available. Respect product usage limits and account access.

#### Tab 3 --- Local HTML/CSS Design Generator

Purpose: Create a third design independently without relying on an
external design platform.

Automation:

1.  Read the approved master brief.
2.  Select a local HTML/CSS template.
3.  Insert title, subtitle, supporting text, brand colors, and logo if
    configured.
4.  Generate or populate HTML and CSS.
5.  Render the design in a local browser using Playwright.
6.  Validate layout and text overflow.
7.  Export a PNG.
8.  Preserve the HTML and CSS source files.

Default output sizes:

-   Square social post: 1080 × 1080.
-   Optional LinkedIn square export: 1200 × 1200.

The renderer must support configurable brand colors, font choices, logo,
spacing, and typography. Use local fonts where possible.

### Three-tab coordination rules

-   Open all three workflows only after the master content brief is
    approved.
-   Use one task ID to correlate the three design workflows.
-   Do not create three unrelated or inconsistent content briefs.
-   Keep the Canva and ChatGPT actions visibly marked as user-assisted.
-   Track each workflow independently: `not_started`,
    `waiting_for_user`, `in_progress`, `completed`, or `failed`.
-   The HTML/CSS workflow can run automatically after approval.
-   Allow the user to continue with the local design if Canva or ChatGPT
    is unavailable.

### Stage 5 --- Download Import, Quality Check, and Export

**Purpose:** Collect all final outputs and produce one organized project
folder.

The application must support:

-   Selecting downloaded files through a file picker.
-   Drag-and-drop import.
-   Matching an imported file to Canva or ChatGPT workflow.
-   Previewing imported images.
-   Checking file type, file size, dimensions, and readability.
-   Replacing an asset.
-   Detecting missing deliverables.
-   Preventing accidental overwrite of existing project files.

Validation rules:

-   Expected image file is present.
-   File is a supported image format such as PNG or JPEG.
-   Image dimensions meet the configured output requirement.
-   Image can be opened and previewed.
-   Required content and research files exist.
-   Source references are retained.
-   HTML/CSS output can be reproduced from its source files.
-   All three design workflows have an explicit completion state.

Example final folder:

``` text
ContentPilotAI/
└── Final_Projects/
    └── AI_Agents_India_001/
        ├── 01_Research/
        │   ├── research_report.md
        │   ├── research.json
        │   ├── sources.json
        │   └── topic_analysis.json
        │
        ├── 02_Content/
        │   ├── master_content.md
        │   ├── linkedin_post.md
        │   ├── instagram_caption.md
        │   ├── hashtags.txt
        │   └── design_prompts.md
        │
        ├── 03_Designs/
        │   ├── 01_Canva/
        │   │   └── canva_design.png
        │   ├── 02_ChatGPT/
        │   │   └── chatgpt_generated_image.png
        │   └── 03_HTML_CSS/
        │       ├── design.html
        │       ├── style.css
        │       └── html_css_design.png
        │
        └── 04_Final_Report/
            ├── output_summary.json
            └── quality_report.json
```

Only mark the complete project as finished when all required outputs are
present or explicitly marked as skipped by the user. Never create fake
placeholder images to represent completed work.

## 6. Application Architecture

### Frontend

-   Next.js
-   TypeScript
-   Tailwind CSS
-   Browser microphone interface
-   Task dashboard
-   Research and source viewer
-   Content editor
-   Three-tab workflow panel
-   Download/import manager
-   Image preview gallery
-   Task history and settings

### Backend

-   Python
-   FastAPI
-   Pydantic
-   SQLite
-   Local filesystem storage

### AI and workflow

-   faster-whisper for local speech recognition.
-   Ollama for local LLM inference.
-   LangGraph for stateful workflow orchestration.
-   Playwright for browser automation and local rendering.
-   Pillow for image inspection and optional image processing.

### System architecture

``` mermaid
flowchart TD
    A["Next.js Frontend"] --> B["FastAPI Backend"]
    B --> C["Voice Service"]
    C --> D["faster-whisper"]
    B --> E["LangGraph Orchestrator"]
    E --> F["Intent Agent"]
    F --> G["Research Agent"]
    G --> H["Analysis and Content Agent"]
    H --> I["Approved Master Brief"]
    I --> J["Browser Workflow Controller"]
    J --> K["Canva Tab"]
    J --> L["ChatGPT Tab"]
    I --> M["HTML/CSS Generator"]
    M --> N["Playwright Renderer"]
    K --> O["Download Import Manager"]
    L --> O
    N --> O
    O --> P["Quality Validation"]
    P --> Q["Local Project Storage"]
    Q --> R["SQLite Task History"]
```

## 7. LangGraph Workflow Design

Use one orchestrated graph with specialized nodes rather than building
unnecessary independent agent services.

Suggested nodes:

1.  `transcribe_voice`
2.  `extract_intent`
3.  `validate_task`
4.  `research_topic`
5.  `analyze_research`
6.  `generate_content`
7.  `generate_design_prompts`
8.  `await_user_approval`
9.  `launch_design_tabs`
10. `generate_html_css_design`
11. `import_external_designs`
12. `validate_outputs`
13. `organize_project`
14. `complete_task`

Shared workflow state should include:

-   `task_id`
-   `user_command`
-   `transcript`
-   `intent`
-   `research_results`
-   `sources`
-   `selected_topic`
-   `master_content`
-   `design_prompts`
-   `tab_status`
-   `generated_assets`
-   `imported_assets`
-   `validation_results`
-   `errors`
-   `current_stage`

Use checkpoints and limited retries. Resume from the last safe
checkpoint after recoverable failures. Never repeat a completed external
action without user confirmation.

## 8. Suggested API Endpoints

### Voice and tasks

-   `POST /api/voice/transcribe`
-   `POST /api/tasks`
-   `GET /api/tasks/{task_id}`
-   `GET /api/tasks/{task_id}/events`
-   `POST /api/tasks/{task_id}/approve`
-   `POST /api/tasks/{task_id}/retry`

### Research and content

-   `GET /api/tasks/{task_id}/research`
-   `GET /api/tasks/{task_id}/sources`
-   `GET /api/tasks/{task_id}/content`
-   `PUT /api/tasks/{task_id}/content`

### Design workflows

-   `POST /api/tasks/{task_id}/design-tabs/launch`
-   `GET /api/tasks/{task_id}/design-tabs/status`
-   `POST /api/tasks/{task_id}/assets/import`
-   `GET /api/tasks/{task_id}/assets`
-   `POST /api/tasks/{task_id}/assets/{asset_id}/replace`

### Local design and export

-   `POST /api/tasks/{task_id}/html-design/render`
-   `GET /api/tasks/{task_id}/files`
-   `GET /api/history`
-   `GET /api/settings`
-   `PUT /api/settings`

Use file upload validation, safe filenames, task ownership checks where
applicable, and strict workspace path restrictions.

## 9. Suggested Database Tables

-   `tasks`
-   `task_steps`
-   `research_sources`
-   `research_topics`
-   `generated_content`
-   `design_workflows`
-   `generated_assets`
-   `imported_assets`
-   `brand_settings`
-   `task_events`

Store task status, user command, transcript, stage progress, asset
metadata, file references, timestamps, and errors. Keep image files in
the local workspace rather than storing large binary files directly in
SQLite.

## 10. User Interface Pages

1.  **Dashboard:** Recent tasks, task status, and start-new-task action.
2.  **Voice Workspace:** Microphone, transcript, edit, and task
    confirmation.
3.  **Research Workspace:** Candidate topics, evidence, source links,
    and selected topic.
4.  **Content Studio:** Master brief, LinkedIn post, Instagram caption,
    hashtags, and editing.
5.  **Three-Tab Studio:** Canva, ChatGPT, and HTML/CSS workflow status
    and instructions.
6.  **Design Preview:** Preview and compare all three final graphics.
7.  **Asset Import:** Import, match, replace, and validate downloads.
8.  **Project History:** Past tasks and their output folders.
9.  **Brand Settings:** Brand name, logo, colors, font preferences, and
    default dimensions.

## 11. Free and Local-First Cost Strategy

  ------------------------------------------------------------------------
  Component             Suggested option                 Software/API cost
  --------------------- --------------------- ----------------------------
  Frontend              Next.js                                         ₹0

  Backend               FastAPI                                         ₹0

  Database              SQLite                                          ₹0

  Speech recognition    faster-whisper                                  ₹0

  Local LLM             Ollama                                          ₹0

  Workflow              LangGraph                                       ₹0
  orchestration                               

  Browser automation    Playwright                                      ₹0

  Research              Public websites and                             ₹0
                        RSS                   

  Canva workflow        Canva Free account         ₹0 within free features

  ChatGPT image         ChatGPT Free account        ₹0 within usage limits
  workflow                                    

  HTML/CSS renderer     Local browser and                               ₹0
                        Playwright            

  Image checks          Pillow                                          ₹0
  ------------------------------------------------------------------------

**Cost qualification:** ₹0 refers to software and API expenditure for
the local MVP. It does not mean zero hardware, electricity, or internet
cost. Canva and ChatGPT free access has feature and usage limits. Their
websites may change, and manual user interaction is intentionally part
of this product.

Do not silently fall back to a paid API. If a local model cannot run,
explain the limitation and provide a documented manual fallback.

## 12. Security and Reliability

-   Keep all API keys and local configuration outside source code.
-   Do not commit browser profiles, authentication cookies, or session
    data.
-   Restrict file operations to the configured application workspace.
-   Validate all imported files and filenames.
-   Do not accept arbitrary filesystem paths from the LLM.
-   Restrict browser navigation to approved destinations and
    user-authorized research sources.
-   Respect website terms, robots.txt, rate limits, and access controls.
-   Never bypass CAPTCHA or authentication.
-   Do not claim a browser action succeeded without verification.
-   Require user approval for external actions.
-   Keep local task logs and recoverable checkpoints.
-   Handle unavailable websites and model failures gracefully.

## 13. Testing and Acceptance Criteria

### Voice and intent

-   Clear voice command transcribes correctly.
-   User can edit the transcript.
-   Missing niche or topic triggers clarification when necessary.
-   Invalid task data is rejected safely.

### Research

-   Sources include valid titles and URLs.
-   Dates and region are recorded where available.
-   Unsupported trend metrics are not invented.
-   User-provided topics are researched as requested.
-   Research failure is visible and recoverable.

### Content

-   Master brief contains required fields.
-   LinkedIn and Instagram outputs are generated.
-   Factual claims can be traced to research sources.
-   User edits are retained.

### Three-tab workflow

-   Canva opens in the correct tab.
-   ChatGPT opens in the correct tab.
-   Local HTML/CSS workspace renders independently.
-   The dashboard shows which steps require user action.
-   Failure to open an external website does not block local design
    generation.

### Asset import and export

-   Canva image can be imported and identified.
-   ChatGPT image can be imported and identified.
-   HTML/CSS image is rendered and saved.
-   Unsupported files are rejected.
-   Missing assets are reported.
-   Project folder follows the defined naming and sequence.
-   Existing files are not silently overwritten.

### End-to-end acceptance test

Given a voice command with a niche, topic, region, and requested
deliverables, the system must:

1.  Transcribe and validate the request.
2.  Produce source-backed research.
3.  Generate an editable master content brief.
4.  Open the Canva and ChatGPT workflows.
5.  Generate and export the local HTML/CSS design.
6.  Import the two user-downloaded external images.
7.  Validate all three assets.
8.  Save the final project folder and report.

A task is only fully complete when all required user-assisted and
automated stages are accounted for.

## 14. Recommended Implementation Order

### Phase 1 --- Foundation

-   Create repository and project structure.
-   Set up Next.js, FastAPI, SQLite, and local workspace.
-   Implement task creation and status tracking.

### Phase 2 --- Voice and intent

-   Build microphone UI.
-   Integrate faster-whisper.
-   Add intent extraction and task validation.
-   Test voice-to-task flow.

### Phase 3 --- Research and content

-   Implement public-source research.
-   Store source metadata.
-   Add topic analysis.
-   Integrate Ollama content generation.
-   Add editable master content brief.

### Phase 4 --- Three-tab controller

-   Implement Playwright browser controller.
-   Open Canva and ChatGPT tabs.
-   Add copy-ready prompts and user instructions.
-   Track user-assisted workflow states.

### Phase 5 --- HTML/CSS generator

-   Build reusable social graphic templates.
-   Generate HTML/CSS from structured content.
-   Render PNGs with Playwright.
-   Add dimension and overflow checks.

### Phase 6 --- Asset manager

-   Add file picker and drag-and-drop import.
-   Match external files to their workflow.
-   Preview and validate assets.
-   Organize the final folder.

### Phase 7 --- Reliability and release

-   Add LangGraph checkpoints and retry behavior.
-   Run unit, integration, and end-to-end tests.
-   Write README and architecture documentation.
-   Record a demo showing one complete task.

Do not build every feature at once. Complete and test each phase before
moving to the next.

## 15. GitHub Deliverables

The repository should include:

-   Complete frontend and backend source.
-   Local model setup instructions.
-   `.env.example` without secrets.
-   `.gitignore` that excludes browser sessions and generated private
    data.
-   Database initialization and migration approach.
-   Sample brand configuration.
-   Sample task and research fixtures.
-   Unit and integration tests.
-   End-to-end test instructions.
-   README with installation and run commands.
-   Architecture diagram.
-   Screenshots and a demonstration video.
-   Example output folder with synthetic or properly attributed sample
    content.

## 16. Product Success Definition

Skydive ContentPilot AI is successful when a user can speak a content
request, receive source-backed research and editable content, open the
three coordinated design workflows, generate a local graphic, import the
two external downloads, and receive one validated, well-organized
project folder.

The defining product experience is:

**One voice command → Research → Analysis → Content → Three design
workflows → Asset collection → Final content package.**
