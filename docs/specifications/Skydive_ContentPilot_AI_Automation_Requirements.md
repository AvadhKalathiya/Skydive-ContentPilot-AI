# Skydive ContentPilot AI --- Automation Requirements

## Browser Tabs, Image Generation, Asset Collection, and Workflow Control

**Product:** Skydive ContentPilot AI\
**Version:** V1 Automation Requirements\
**Architecture:** Next.js + FastAPI + Playwright + LangGraph + local
filesystem\
**Execution model:** Local-first automation with explicit user approval
for external website actions

------------------------------------------------------------------------

## 1. Purpose

This document defines how Skydive ContentPilot AI automates the browser
and local content-production workflow.

The automation layer must:

1.  Open and manage the required browser tabs.
2.  Prepare Canva and ChatGPT workflows for user-assisted design
    creation.
3.  Automatically generate the HTML/CSS design locally.
4.  Collect user-downloaded design files.
5.  Validate all imported and generated assets.
6.  Organize the completed project into a predictable folder structure.
7.  Report accurate status for every automation step.

**Important:** Opening a website, preparing a prompt, or displaying
instructions does not mean a design has been generated or downloaded.
Canva and ChatGPT remain user-assisted workflows in V1.

## 2. Automation Scope

  -----------------------------------------------------------------------
  Area                    V1 automation           User involvement
  ----------------------- ----------------------- -----------------------
  Browser launch          Launch controlled       Initial permission /
                          browser session         login

  Tab management          Open and label required User may switch tabs
                          tabs                    

  Canva                   Open Canva and show     Select template, edit,
                          design brief            download

  ChatGPT image           Open ChatGPT and        Submit prompt, review,
                          prepare prompt          download

  HTML/CSS                Generate and render     Review output
                          local design            

  File collection         Import, rename safely,  Select downloaded files
                          organize                

  Asset validation        Check type, dimensions, Resolve invalid files
                          size, integrity         

  Final export            Build project folder    Approve final package
                          and report              
  -----------------------------------------------------------------------

### Out of scope for V1

-   Unattended Canva template selection and editing.
-   Unattended ChatGPT image generation.
-   Bypassing login, CAPTCHA, paywalls, or access restrictions.
-   Publishing content to social media.
-   Automatically sending messages or posting externally.
-   Guaranteeing that free external services are always available.
-   Silently purchasing credits, upgrading plans, or using paid APIs.

------------------------------------------------------------------------

## 3. Browser Automation Architecture

### Components

  -----------------------------------------------------------------------
  Component                           Responsibility
  ----------------------------------- -----------------------------------
  Browser Manager                     Launch, reuse, and close the
                                      controlled browser

  Playwright Service                  Open pages and perform permitted
                                      browser interactions

  Tab Registry                        Track each tab's purpose, URL, and
                                      status

  Workflow Controller                 Coordinate design stages

  Frontend Workspace                  Display instructions, status, and
                                      user actions

  Backend Task Store                  Persist task and workflow state
  -----------------------------------------------------------------------

Use Playwright for browser automation. Prefer a dedicated persistent
browser context for the application, with explicit user consent. Do not
read or copy the user's unrelated personal browser profile or cookies.

### Browser lifecycle

1.  User approves starting the design workflow.
2.  Backend creates a browser session.
3.  Browser Manager launches or reuses the application-controlled
    context.
4.  Tab Registry creates the required tab records.
5.  Playwright opens the approved destinations.
6.  Frontend displays the tabs and their workflow states.
7.  The user completes external design actions.
8.  The application imports and validates downloaded files.
9.  The browser session remains open until the user closes it or the
    task is completed.

### Browser requirements

-   Reuse a task's browser session when safe.
-   Avoid opening duplicate tabs on retries.
-   Keep each tab associated with a task and workflow ID.
-   Display a clear browser connection state.
-   Handle page-load timeout and navigation errors.
-   Do not store passwords or session cookies in application tables.
-   Do not automate around CAPTCHA or access controls.
-   Provide a visible stop/close browser action.
-   Do not close tabs that contain unsaved user work without
    confirmation.

------------------------------------------------------------------------

## 4. Three-Tab Design Workflow

After the master content and design prompts are approved, the controller
prepares three workflows.

### Tab 1 --- Canva

**Goal:** Let the user create the first design using Canva.

Automated actions:

1.  Open the Canva website.
2.  Display the approved design brief in the Skydive dashboard.
3.  Provide copy controls for headline, supporting text, colors,
    dimensions, and layout instructions.
4.  Mark the workflow as `opened` or `waiting_for_user`.

User actions:

1.  Select a suitable template.
2.  Edit the design using the supplied content and visual direction.
3.  Download the final image.
4.  Return to Skydive and import the image.

Expected asset:

`03_Designs/01_Canva/canva_design.png`

Status rules:

-   `not_started`: workflow has not begun.
-   `opened`: Canva page was opened successfully.
-   `waiting_for_user`: user needs to create or download the design.
-   `asset_imported`: a file was selected and uploaded.
-   `completed`: imported file passed validation.

Do not claim Canva design completion based only on opening the page.

### Tab 2 --- ChatGPT Image Generation

**Goal:** Let the user generate and download the second design using the
prepared image prompt.

Automated actions:

1.  Open ChatGPT in the controlled browser context.
2.  Display the prepared image prompt in the Skydive dashboard.
3.  Provide a copy button.
4.  Show the expected image dimensions and design constraints.
5.  Mark the workflow as `opened` or `waiting_for_user`.

User actions:

1.  Submit the prompt in ChatGPT.
2.  Review the generated image.
3.  Regenerate or refine if needed.
4.  Download the selected image.
5.  Import it into Skydive.

Expected asset:

`03_Designs/02_ChatGPT/chatgpt_generated_image.png`

Status rules:

-   `not_started`
-   `opened`
-   `waiting_for_user`
-   `asset_imported`
-   `completed`
-   `failed`

Do not assume that a prompt was submitted or an image generated because
ChatGPT opened. Do not promise unlimited image generation; availability
and usage limits depend on the user's account and service.

### Tab 3 --- Local HTML/CSS Design

**Goal:** Generate the third design automatically without depending on
an external design website.

Automated actions:

1.  Read the approved structured design content.
2.  Select a local HTML/CSS template.
3.  Apply brand colors, fonts, spacing, and dimensions.
4.  Generate HTML and CSS files.
5.  Render the page using Playwright.
6.  Capture a PNG screenshot.
7.  Validate the screenshot.
8.  Save the source and rendered image.

Expected assets:

``` text
03_Designs/
└── 03_HTML_CSS/
    ├── design.html
    ├── style.css
    └── html_css_design.png
```

Status rules:

-   `pending`
-   `generating`
-   `rendering`
-   `validating`
-   `completed`
-   `failed`

The HTML/CSS workflow may run while the user works in Canva and ChatGPT,
provided the approved content is available.

------------------------------------------------------------------------

## 5. Tab Registry and Workflow State

Maintain tab records in the database.

### Suggested tab schema

``` python
from pydantic import BaseModel
from typing import Literal

class BrowserTabRecord(BaseModel):
    task_id: str
    workflow_id: str
    tab_type: Literal["canva", "chatgpt", "local_preview"]
    page_url: str
    status: Literal[
        "not_started",
        "opening",
        "opened",
        "waiting_for_user",
        "error",
        "closed"
    ]
    created_at: str
    last_updated_at: str
```

### Suggested workflow schema

``` python
from pydantic import BaseModel
from typing import Literal

class DesignWorkflowRecord(BaseModel):
    task_id: str
    workflow_type: Literal["canva", "chatgpt", "html_css"]
    status: Literal[
        "not_started",
        "opened",
        "in_progress",
        "waiting_for_user",
        "asset_imported",
        "validating",
        "completed",
        "failed",
        "skipped"
    ]
    asset_id: str | None = None
    error_message: str | None = None
    updated_at: str
```

### State transition rules

-   Only move to `opened` after the browser confirms navigation.
-   Only move to `asset_imported` after the backend receives a file.
-   Only move to `completed` after validation passes.
-   Use `partially_completed` at the overall task level when one or more
    required external assets are still missing.
-   Record failure reasons and allow safe retries.
-   Never mark a workflow complete based on an LLM assertion alone.

------------------------------------------------------------------------

## 6. Image Generation Requirements

### V1 image-generation strategy

V1 supports two distinct paths:

**Path A --- User-assisted ChatGPT image generation**

-   Generate a copy-ready prompt from the approved design brief.
-   Open ChatGPT.
-   Let the user submit and review the prompt.
-   Let the user download the selected image.
-   Import and validate the image in Skydive.

**Path B --- Local HTML/CSS graphic rendering**

-   Generate HTML/CSS from structured content.
-   Render the design using Playwright.
-   Capture the rendered page as PNG.
-   Validate dimensions and image integrity.

Do not describe the user-assisted ChatGPT workflow as unattended API
image generation.

### Image requirements

-   Default social graphic canvas: 1080 × 1080 pixels.
-   Keep text inside safe margins.
-   Use configured brand colors and typography.
-   Maintain readable contrast and hierarchy.
-   Avoid unsupported claims and fabricated statistics.
-   Use local assets or user-approved image sources.
-   Store original files and generated outputs separately.
-   Preserve the design prompt used for each image.

### Image validation

Use Pillow to check:

-   File opens successfully.
-   Format is permitted (PNG, JPEG, or WebP).
-   Width and height are within configured limits.
-   File size is below the configured upload limit.
-   Image is not empty or corrupted.
-   Duplicate file hash, if enabled.

Optional quality checks can detect blank images, extreme aspect ratios,
or likely text overflow. These checks should report warnings rather than
make unsupported claims about visual quality.

------------------------------------------------------------------------

## 7. File Collection and Import

### Supported collection methods

1.  User selects a file through the upload control.
2.  User drags and drops a file into the asset-import area.
3.  Optional V1 desktop/local mode can let the user select a configured
    downloads folder and explicitly choose files.

Do not silently scan arbitrary user directories. Do not assume that a
browser download exists at a known path. Browser download directories
vary by operating system and user settings.

### Import workflow

1.  User chooses the downloaded file.
2.  Frontend uploads it to FastAPI.
3.  Backend validates file size and permitted format.
4.  Backend creates a safe unique filename.
5.  Backend stores the file in the task workspace.
6.  Backend calculates a hash and image metadata.
7.  Asset record is created.
8.  Workflow status changes to `asset_imported`.
9.  Quality checks run.
10. Workflow becomes `completed` only when checks pass.

### Suggested asset schema

``` python
from pydantic import BaseModel
from typing import Literal

class AssetRecord(BaseModel):
    asset_id: str
    task_id: str
    asset_type: Literal[
        "canva_image",
        "chatgpt_image",
        "html_css_image",
        "html_source",
        "css_source",
        "research_file",
        "content_file"
    ]
    original_filename: str
    stored_filename: str
    relative_path: str
    mime_type: str
    file_size_bytes: int
    sha256: str
    width: int | None = None
    height: int | None = None
    validation_status: Literal["pending", "valid", "invalid"]
```

### File safety rules

-   Use generated storage names; retain the original filename as
    metadata.
-   Normalize and sanitize filenames.
-   Prevent path traversal and arbitrary destination paths.
-   Enforce upload size limits.
-   Verify actual file content, not only the extension.
-   Allow only configured file formats.
-   Do not execute uploaded files.
-   Avoid overwriting an existing asset without explicit confirmation.
-   Store files inside the configured task workspace.
-   Keep temporary uploads separate from final assets.
-   Do not commit generated assets, credentials, browser profiles, or
    cookies to Git.

------------------------------------------------------------------------

## 8. Final Project Folder Structure

Create one folder per content task.

``` text
ContentPilotAI/
└── Final_Projects/
    └── AI_Agents_India_001/
        ├── 01_Research/
        │   ├── research_report.md
        │   ├── research.json
        │   ├── sources.json
        │   └── topic_analysis.json
        ├── 02_Content/
        │   ├── master_content.md
        │   ├── linkedin_post.md
        │   ├── instagram_caption.md
        │   ├── hashtags.txt
        │   └── design_prompts.md
        ├── 03_Designs/
        │   ├── 01_Canva/
        │   │   └── canva_design.png
        │   ├── 02_ChatGPT/
        │   │   └── chatgpt_generated_image.png
        │   └── 03_HTML_CSS/
        │       ├── design.html
        │       ├── style.css
        │       └── html_css_design.png
        └── 04_Final_Report/
            ├── output_summary.json
            └── quality_report.json
```

### Folder-generation rules

-   Generate a safe project folder name from the task title and unique
    task ID.
-   Create directories idempotently.
-   Never overwrite an existing project.
-   Save relative paths in the database.
-   Keep temporary files outside the final folder.
-   Write a summary of present, missing, and invalid outputs.
-   Do not create fake image files or placeholder images to make the
    project appear complete.

------------------------------------------------------------------------

## 9. Backend API Requirements

Suggested FastAPI endpoints:

  ---------------------------------------------------------------------------------------------------------
  Method                  Endpoint                                                  Purpose
  ----------------------- --------------------------------------------------------- -----------------------
  POST                    `/api/v1/tasks/{task_id}/browser/start`                   Start controlled
                                                                                    browser session

  GET                     `/api/v1/tasks/{task_id}/browser/tabs`                    Get tab registry

  POST                    `/api/v1/tasks/{task_id}/browser/tabs/open`               Open an approved
                                                                                    destination

  POST                    `/api/v1/tasks/{task_id}/browser/stop`                    Stop browser session

  GET                     `/api/v1/tasks/{task_id}/design-workflows`                Get three workflow
                                                                                    statuses

  POST                    `/api/v1/tasks/{task_id}/design-workflows/{type}/start`   Start a design workflow

  POST                    `/api/v1/tasks/{task_id}/assets/import`                   Upload a downloaded
                                                                                    asset

  GET                     `/api/v1/tasks/{task_id}/assets`                          List imported assets

  POST                    `/api/v1/tasks/{task_id}/assets/{asset_id}/validate`      Validate an asset

  POST                    `/api/v1/tasks/{task_id}/export`                          Build final project
                                                                                    package

  GET                     `/api/v1/tasks/{task_id}/quality-report`                  Retrieve validation
                                                                                    report
  ---------------------------------------------------------------------------------------------------------

Validate task ownership and workflow type on every endpoint. Use
authentication if the app is exposed beyond the local machine.

------------------------------------------------------------------------

## 10. Frontend Automation Workspace

The UI should make automation status visible and understandable.

### Design Studio layout

Show three workflow cards:

**Canva Design** - Status - Open Canva action - Design brief - Copy
content action - Import downloaded image action - Validation result

**ChatGPT Image** - Status - Open ChatGPT action - Copy prompt action -
Import downloaded image action - Validation result

**HTML/CSS Design** - Status - Generate action - Preview - Download or
open output action - Validation result

### Overall progress

Show each stage separately:

1.  Research and content approved.
2.  Canva asset imported and validated.
3.  ChatGPT asset imported and validated.
4.  HTML/CSS asset rendered and validated.
5.  Final project exported.

Do not use a single progress percentage that implies all three designs
are complete when external user actions are still pending.

### Interaction requirements

-   Show clear loading states.
-   Disable duplicate start actions while a workflow is running.
-   Allow retry after a recoverable failure.
-   Ask before replacing an imported asset.
-   Show the exact validation error.
-   Provide a stop action for long-running work.
-   Keep the page usable while local rendering runs.

------------------------------------------------------------------------

## 11. Error Handling and Recovery

  -----------------------------------------------------------------------
  Failure                             Expected behavior
  ----------------------------------- -----------------------------------
  Browser fails to launch             Show error; allow retry

  Canva unavailable                   Keep Canva workflow pending or
                                      failed; continue other work

  ChatGPT unavailable                 Keep ChatGPT workflow pending or
                                      failed; continue other work

  User closes a tab                   Mark tab closed; allow user to
                                      reopen

  User does not download an image     Keep workflow waiting for user

  Unsupported file uploaded           Reject and explain accepted formats

  Corrupted image uploaded            Mark invalid; request another file

  Duplicate file uploaded             Warn and ask whether to keep or
                                      replace

  HTML render fails                   Preserve safe source files; allow
                                      retry

  Export fails                        Preserve assets; report export
                                      error and allow retry
  -----------------------------------------------------------------------

Recovery must be idempotent where possible. Retrying export should not
duplicate files or overwrite user assets silently.

------------------------------------------------------------------------

## 12. Security and Privacy Requirements

-   Run the browser in an application-controlled context.
-   Obtain permission before opening external websites.
-   Do not extract passwords, cookies, or unrelated browsing history.
-   Do not bypass CAPTCHA, authentication, paywalls, or website
    restrictions.
-   Use HTTPS for remote access.
-   Validate every uploaded file.
-   Restrict filesystem writes to the configured workspace.
-   Keep API keys and secrets in environment variables.
-   Exclude `.env`, browser profiles, cookies, and private user assets
    from Git.
-   Provide a way to delete a task and its local assets.
-   Log operational events without logging credentials or sensitive file
    contents.

------------------------------------------------------------------------

## 13. Cost and Dependency Requirements

The V1 target is ₹0 in software/API expenditure by using local tools and
existing free website access where available.

Potential components:

-   Playwright: open-source.
-   FastAPI: open-source.
-   Pillow: open-source.
-   SQLite: included with Python.
-   Local HTML/CSS rendering: local.
-   Local LLM and speech recognition: use locally installed models.
-   Canva and ChatGPT: use available account access and applicable
    free-tier limits.

This does not mean total operation is literally free: hardware,
electricity, internet, storage, and the user's time still have costs. Do
not silently switch to paid APIs or services. If a capability requires a
paid plan, disclose that and pause for user choice.

------------------------------------------------------------------------

## 14. Logging and Observability

For each automation event, record:

-   Task ID.
-   Workflow ID.
-   Event type.
-   Start and finish time.
-   Status.
-   Retry count.
-   Safe error code and message.
-   Asset ID where relevant.

Example:

``` json
{
  "task_id": "task_001",
  "workflow_id": "canva_001",
  "event": "browser_tab_opened",
  "status": "success",
  "timestamp": "ISO-8601 timestamp",
  "details": {
    "tab_type": "canva"
  }
}
```

Never log cookies, passwords, access tokens, or private browser storage.

------------------------------------------------------------------------

## 15. Acceptance Criteria

V1 automation is ready when all of the following work:

### Browser

-   [ ] A controlled browser session can start and stop.
-   [ ] Canva and ChatGPT can be opened in separate tabs when available.
-   [ ] Tab states are saved and displayed.
-   [ ] Duplicate tabs are not created on ordinary retries.
-   [ ] Closing a tab is handled correctly.

### Design workflows

-   [ ] Canva brief is visible and copyable.
-   [ ] ChatGPT prompt is visible and copyable.
-   [ ] External workflows remain waiting for the user until an asset is
    imported.
-   [ ] HTML/CSS generation runs locally.
-   [ ] HTML/CSS preview and PNG are produced.

### File collection

-   [ ] PNG, JPEG, and WebP imports are validated.
-   [ ] Invalid files are rejected.
-   [ ] Files are stored under the correct task.
-   [ ] Duplicate and overwrite behavior is safe.
-   [ ] Asset metadata and hashes are recorded.

### Export

-   [ ] The expected project directory is created.
-   [ ] Existing files are not silently overwritten.
-   [ ] Missing assets are listed.
-   [ ] Quality report reflects actual validation results.
-   [ ] Task is marked complete only when all required outputs pass.

------------------------------------------------------------------------

## 16. Recommended Implementation Sequence

1.  Implement the Browser Manager and Tab Registry.
2.  Add the Canva and ChatGPT open-tab actions.
3.  Build the Design Studio UI with independent workflow states.
4.  Add copy-ready briefs and prompts.
5.  Implement HTML/CSS generation and Playwright rendering.
6.  Build secure asset upload and import.
7.  Add Pillow validation and metadata persistence.
8.  Implement final folder generation and quality report.
9.  Add recovery, logging, and end-to-end tests.

Build and test each stage before connecting the complete workflow.

## 17. Final Automation Principle

**Automate local work fully; make external website work user-assisted
and transparent.**

Skydive should coordinate the browser, prepare design instructions,
generate the local HTML/CSS graphic, collect the user's downloaded
assets, validate every file, and export one organized project. It must
always distinguish between an action it performed, an action the user
performed, and an action that is still pending.
