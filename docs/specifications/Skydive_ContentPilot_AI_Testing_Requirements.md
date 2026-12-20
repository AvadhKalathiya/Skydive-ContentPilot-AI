# Skydive ContentPilot AI --- Testing Requirements

## Unit, Integration, End-to-End, Recovery, and Zero-Cost Acceptance Testing

**Product:** Skydive ContentPilot AI\
**Version:** V1 Testing Specification\
**Backend:** Python + FastAPI\
**Frontend:** Next.js + TypeScript\
**Workflow:** LangGraph\
**Database:** SQLite\
**Browser automation:** Playwright\
**Local AI:** Ollama + faster-whisper\
**File validation:** Pillow

------------------------------------------------------------------------

## 1. Purpose

This document defines the testing strategy and acceptance criteria for
Skydive ContentPilot AI.

The goal is to verify that the complete voice-to-content workflow works
reliably, stores data correctly, handles external website limitations
honestly, and recovers safely from errors.

Testing must cover:

1.  Unit testing.
2.  Agent testing.
3.  API testing.
4.  Database and filesystem integration testing.
5.  Browser automation testing.
6.  End-to-end workflow testing.
7.  Failure and recovery testing.
8.  Security and file validation testing.
9.  Local-model and zero-cost testing.
10. Performance and resource testing.

The product must never report success for an action that did not
actually happen.

## 2. Testing Principles

-   Test each component independently before integrating it.
-   Use deterministic fixtures for research and AI outputs.
-   Mock external services in routine CI tests.
-   Use real local-model tests separately from fast automated tests.
-   Never require paid API credentials to run the test suite.
-   Never use real user credentials or production browser profiles in
    tests.
-   Use temporary databases and temporary workspaces.
-   Verify both database records and actual files.
-   Test interrupted workflows and retries.
-   Preserve user-approved content and assets.
-   Do not treat a successful HTTP response as proof that the whole
    workflow completed.

------------------------------------------------------------------------

## 3. Testing Levels

  -------------------------------------------------------------------------
  Level             Scope             Main tools         Expected result
  ----------------- ----------------- ------------------ ------------------
  Unit              Individual        Pytest, Vitest     Correct isolated
                    functions and                        behavior
                    services                             

  Agent             Agent inputs,     Pytest, fixtures   Valid structured
                    outputs, schemas,                    results
                    errors                               

  API               FastAPI routes    Pytest, HTTPX      Correct
                    and validation                       request/response
                                                         behavior

  Integration       Database,         Pytest             Components work
                    filesystem,                          together
                    agents, workflow                     

  Browser           Tabs and local    Playwright         Expected browser
                    rendering                            behavior

  E2E               Full user         Playwright         User journey
                    workflow                             completes
                                                         correctly

  Recovery          Restart, retry,   Pytest, fault      Safe resumability
                    timeout, partial  injection          
                    failures                             

  Security          Uploads, paths,   Pytest, security   Unsafe inputs
                    sessions,         checks             rejected
                    permissions                          

  Performance       CPU, memory, task pytest-benchmark   Resource usage is
                    duration          or profiling       acceptable
  -------------------------------------------------------------------------

------------------------------------------------------------------------

## 4. Test Environment

### Required tools

-   Python and pytest.
-   FastAPI TestClient or HTTPX.
-   SQLite test database.
-   Temporary filesystem workspace.
-   Playwright.
-   Pillow.
-   Vitest and React Testing Library for frontend tests.
-   Mock HTTP responses and fixture data.
-   Local Ollama installation for optional local-model tests.
-   faster-whisper installation and a small test audio fixture for
    speech tests.

### Test configuration

Example environment:

``` env
APP_ENV=test
DATABASE_URL=sqlite:///./data/test_contentpilot.db
WORKSPACE_ROOT=./data/test_workspaces
TEMP_ROOT=./data/test_temp

LLM_PROVIDER=mock
STT_PROVIDER=mock

ENABLE_CLOUD_LLM=false
ENABLE_PAID_SEARCH_API=false
ENABLE_PAID_IMAGE_API=false
ENABLE_CLOUD_STORAGE=false
```

Use a unique temporary directory and isolated database for each test
session. Do not write test files into the user's real project workspace.

### Test data

Create reusable fixtures for:

-   Valid voice transcript.
-   Ambiguous command.
-   Confirmed task specification.
-   Research report with multiple sources.
-   Research report with missing source dates.
-   Approved master content.
-   Valid Canva image.
-   Valid ChatGPT image.
-   Valid HTML/CSS render.
-   Corrupted image.
-   Unsupported file.
-   Oversized file.
-   Missing asset.
-   Interrupted workflow state.

Fixtures must contain synthetic data or content that is safe to use in
automated tests.

------------------------------------------------------------------------

## 5. Unit Testing Requirements

### 5.1 A01 --- Voice Input & Transcription

Test:

-   Supported audio file accepted.
-   Unsupported audio format rejected.
-   Empty recording rejected.
-   Oversized recording rejected.
-   Transcription text returned correctly from a mocked recognizer.
-   Empty or unclear transcript triggers correction flow.
-   Manual text input works when speech recognition is unavailable.
-   Temporary audio cleanup follows configured retention.

Example:

``` python
def test_empty_transcript_requires_correction():
    result = validate_transcript("")

    assert result.is_valid is False
    assert result.requires_user_correction is True
```

### 5.2 A02 --- Intent Understanding

Test:

-   Niche extracted.
-   User-specified topic preserved.
-   Topic discovery flag handled correctly.
-   Region and research period extracted.
-   Platforms validated.
-   Missing essential information triggers clarification.
-   Invalid JSON rejected.
-   Pydantic schema rejects unsupported values.
-   Explicit user defaults are not silently changed.

### 5.3 A03 --- Trend Research

Test:

-   Source URL validation.
-   Source metadata extraction.
-   Duplicate source detection.
-   Missing publication date handled.
-   Invalid source skipped with a warning.
-   Candidate topic references valid source IDs.
-   Insufficient evidence produces a limited-evidence result.
-   Numeric trend metrics are not fabricated.
-   Research failure is reported.

### 5.4 A04 --- Analysis & Content Generation

Test:

-   Master brief schema validation.
-   LinkedIn content generated.
-   Instagram content generated.
-   Hashtags stored.
-   Source references preserved.
-   Unsupported claims are flagged by configured checks.
-   User-approved version is not overwritten by regeneration.
-   Invalid model output triggers bounded retry.

### 5.5 A05 --- Design Prompt Agent

Test:

-   Canva brief generated.
-   ChatGPT prompt generated.
-   HTML/CSS content generated.
-   All three use the approved topic.
-   Brand colors and dimensions are consistent.
-   Prompt output contains no unsupported facts.
-   Regenerating prompts does not alter approved content.

### 5.6 A06 --- Design Workflow Controller

Test:

-   Three workflow records created.
-   Each workflow has an independent status.
-   Browser tab opening does not mark an asset as imported.
-   External workflow remains waiting for user action.
-   Duplicate start requests are safely handled.
-   Browser failure does not prevent local rendering.

### 5.7 A07 --- HTML/CSS Design Agent

Test:

-   HTML generated.
-   CSS generated.
-   Rendered PNG exists.
-   Image dimensions match configuration.
-   Overflow detection runs.
-   Invalid content is escaped safely.
-   Failed render is reported.
-   Retry does not silently overwrite a previously approved design.

### 5.8 A08 --- Quality & Export Agent

Test:

-   Required files detected.
-   Missing files reported.
-   Valid image accepted.
-   Corrupted image rejected.
-   Wrong dimensions reported.
-   Duplicate hash detected.
-   Quality report matches actual files.
-   Completion status reflects all required assets.

------------------------------------------------------------------------

## 6. API Testing Requirements

Use FastAPI TestClient or HTTPX with an isolated test database.

Suggested endpoints:

  ------------------------------------------------------------------------------------------
  Endpoint                                               Test cases
  ------------------------------------------------------ -----------------------------------
  `POST /api/v1/projects`                                Valid project, missing name,
                                                         invalid slug

  `GET /api/v1/projects/{id}`                            Existing and missing project

  `POST /api/v1/projects/{id}/tasks`                     Valid task, invalid project

  `GET /api/v1/tasks/{id}`                               Task state and missing task

  `POST /api/v1/tasks/{id}/approve`                      Valid approval and invalid stage

  `GET /api/v1/tasks/{id}/design-workflows`              All three workflow states

  `POST /api/v1/tasks/{id}/browser/start`                Browser startup and duplicate
                                                         request

  `POST /api/v1/tasks/{id}/assets/import`                Valid and invalid upload

  `POST /api/v1/tasks/{id}/assets/{asset_id}/validate`   Validation success and failure

  `POST /api/v1/tasks/{id}/export`                       Complete and partial export

  `GET /api/v1/tasks/{id}/quality-report`                Existing and unavailable report
  ------------------------------------------------------------------------------------------

### API assertions

-   Correct HTTP status codes.
-   Correct response schema.
-   Invalid requests return useful validation errors.
-   Missing resources return appropriate not-found responses.
-   No internal stack traces or secrets are exposed.
-   Repeated requests do not create duplicate assets or workflows.
-   Unauthorized requests cannot access another user's data if
    authentication is enabled.
-   File uploads enforce size and type limits.

------------------------------------------------------------------------

## 7. Database and Filesystem Integration Tests

Verify that database records and actual files remain consistent.

### Database tests

-   Project creation and task relationship.
-   Task deletion behavior.
-   Foreign-key enforcement.
-   Agent-run persistence.
-   Research source and finding relationships.
-   Content version history.
-   Design workflow status updates.
-   Asset metadata persistence.
-   Validation history persistence.
-   Export records.
-   SQLite transaction rollback.

### Filesystem tests

-   Project workspace created.
-   Task directory created.
-   Standard folders created.
-   File stored in expected location.
-   Relative path resolves inside workspace.
-   Invalid paths rejected.
-   Duplicate file behavior correct.
-   Temporary file cleaned up.
-   Existing file not overwritten silently.

### Consistency tests

Test failure between file storage and database commit:

1.  Upload file to a temporary path.
2.  Validate the file.
3.  Simulate database failure.
4.  Confirm the system does not leave an asset record pointing to a
    missing file.
5.  Confirm orphaned temporary/final files are cleaned up or
    recoverable.

Also test the inverse case: if a file move fails, the database must not
mark the asset as valid.

------------------------------------------------------------------------

## 8. Browser Automation Testing

Use Playwright with a test browser context.

### Browser Manager

-   Browser launches.
-   Browser stops.
-   Browser startup failure is handled.
-   Existing task session is reused safely.
-   User stop action works.
-   Browser crash is detected.

### Tab Registry

-   Canva tab record created.
-   ChatGPT tab record created.
-   Local preview tab record created where applicable.
-   Tab URL and status persisted.
-   Closed tab is reflected in state.
-   Duplicate tab prevention works.
-   Navigation timeout is handled.

### External website testing

Do not depend on live Canva or ChatGPT pages for every CI run. Their
page structures, login requirements, and access policies can change.

Use mocked pages or controlled test websites to verify:

-   Navigation actions.
-   Tab labels and status.
-   Copy prompt UI.
-   Waiting-for-user state.
-   Import action.
-   Error display.

A separate manual smoke test can confirm current external website
access. Never bypass login, CAPTCHA, or access restrictions during
testing.

### Critical assertion

Opening Canva or ChatGPT must never mark the associated design as
completed. Completion requires an imported file and successful
validation.

------------------------------------------------------------------------

## 9. HTML/CSS Rendering Tests

Test the complete local rendering pipeline.

1.  Create structured design content.
2.  Populate the selected template.
3.  Generate HTML and CSS.
4.  Launch the controlled Playwright renderer.
5.  Set the expected viewport.
6.  Capture the screenshot.
7.  Validate the image using Pillow.
8.  Store HTML, CSS, and PNG.
9.  Register asset metadata.

### Assertions

-   HTML file exists and is non-empty.
-   CSS file exists and is non-empty.
-   PNG opens successfully.
-   PNG dimensions equal the configured canvas.
-   Text is inside safe canvas boundaries.
-   No unexpected horizontal or vertical overflow.
-   Required text appears in the rendered page.
-   Browser console errors are captured.
-   Renderer failure returns a useful error.
-   Existing approved output is preserved during retry.

------------------------------------------------------------------------

## 10. Full End-to-End Test Scenarios

### E2E-01 --- Successful text-command workflow

**Goal:** Verify the full workflow without microphone dependency.

Steps:

1.  User enters a text command.
2.  Intent agent creates a structured task.
3.  User confirms the task.
4.  Research agent collects fixture-backed sources.
5.  Content agent creates the master brief.
6.  User approves content.
7.  Design prompt agent prepares three design instructions.
8.  Controller opens or simulates the Canva and ChatGPT tabs.
9.  HTML/CSS agent renders the local graphic.
10. Test user imports valid Canva and ChatGPT image fixtures.
11. Quality agent validates all three images.
12. Export service creates the final folder.

Expected:

-   All required files exist.
-   Three design workflows are complete.
-   Quality report passes.
-   Task status is `completed`.

### E2E-02 --- Voice-command workflow

1.  User records a test voice command.
2.  Speech recognition returns a transcript.
3.  User confirms the transcript.
4.  Workflow continues from intent validation.
5.  Verify the resulting task specification.

Expected: voice command becomes a valid task without losing the user's
intended niche or topic.

### E2E-03 --- Missing Canva image

1.  Complete research and content.
2.  Import ChatGPT image.
3.  Generate and validate HTML/CSS image.
4.  Do not import Canva image.
5.  Run final validation and export.

Expected:

-   Canva status remains `waiting_for_user` or `missing`.
-   Other two design outputs remain valid.
-   Task status is `partially_completed` or `waiting_for_user`.
-   Report identifies the missing Canva image.
-   No fake placeholder is created.

### E2E-04 --- ChatGPT unavailable

1.  Start design workflow.
2.  Simulate ChatGPT navigation failure.
3.  Verify ChatGPT status becomes failed or waiting.
4.  Continue local HTML/CSS generation.
5.  Import Canva image.
6.  Export available outputs.

Expected: local work continues and the report accurately identifies the
missing ChatGPT image.

### E2E-05 --- User rejects content

1.  Generate content.
2.  User rejects it with feedback.
3.  Regenerate the requested content section.
4.  Preserve earlier versions.
5.  Require approval again.

Expected: rejected content is not treated as approved.

### E2E-06 --- User replaces an imported image

1.  Import a valid image.
2.  Import a replacement.
3.  Ask for confirmation before replacement.
4.  Preserve the old asset version or its history.
5.  Validate the replacement.
6.  Update the selected workflow asset.

Expected: the database points to the selected valid asset and does not
lose the previous version silently.

### E2E-07 --- Full local-only workflow

1.  Disable paid integrations.
2.  Use a local model or deterministic test model.
3.  Use local speech recognition or text input.
4.  Use fixture-backed or permitted public research.
5.  Generate content.
6.  Generate HTML/CSS graphic.
7.  Import local test assets.
8.  Export the project.

Expected: no paid API credentials are required and no paid API is
called.

------------------------------------------------------------------------

## 11. Recovery and Fault-Injection Testing

Recovery testing is mandatory because the workflow can take several
minutes and includes external user actions.

### Failure scenarios

  -----------------------------------------------------------------------
  Scenario                            Expected recovery
  ----------------------------------- -----------------------------------
  Backend restarts during research    Resume from last safe checkpoint

  Browser crashes                     Recreate session and restore
                                      workflow status

  User closes Canva tab               Mark tab closed; allow reopen

  Ollama stops responding             Stop model stage; show local
                                      recovery instructions

  faster-whisper fails                Offer retry or text input

  Research source times out           Record failure and continue with
                                      other sources

  LLM returns malformed JSON          Bounded correction retry, then fail
                                      safely

  HTML rendering fails                Preserve safe source files and
                                      allow retry

  Upload is interrupted               Remove incomplete temporary upload

  Database write fails                Roll back transaction and reconcile
                                      files

  Export fails                        Keep validated assets and allow
                                      export retry

  User cancels workflow               Stop cancellable work and preserve
                                      completed outputs
  -----------------------------------------------------------------------

### Recovery requirements

-   Save LangGraph checkpoints after meaningful completed stages.
-   Persist workflow states in SQLite.
-   Use idempotency keys for operations that may be retried.
-   Track retry count.
-   Use bounded retries with backoff for transient errors.
-   Do not repeat external website actions automatically if they may
    duplicate user work.
-   Do not rerun completed generation stages unless the user requests
    regeneration.
-   Preserve approved content and valid assets.
-   Make cancelled and interrupted tasks distinguishable.

### Example checkpoint state

``` json
{
  "task_id": "task-example",
  "current_stage": "design_workflows",
  "completed_stages": [
    "intent",
    "research",
    "content",
    "design_prompts"
  ],
  "pending_workflows": [
    "canva",
    "chatgpt"
  ],
  "completed_workflows": [
    "html_css"
  ],
  "resume_allowed": true
}
```

------------------------------------------------------------------------

## 12. Security and File Upload Tests

### Upload tests

-   Valid PNG accepted.
-   Valid JPEG accepted.
-   Valid WebP accepted.
-   Unsupported file rejected.
-   Corrupted image rejected.
-   Oversized upload rejected.
-   Image with excessive pixel dimensions rejected.
-   Mismatched extension and actual file format handled safely.
-   Empty upload rejected.
-   Duplicate file hash detected.

### Path security tests

-   `../` traversal rejected.
-   Absolute user-supplied paths rejected.
-   Symlink escape prevented.
-   Generated filenames are safe.
-   Files remain inside workspace root.
-   Deletion cannot target arbitrary system paths.

### Browser security tests

-   No credentials in logs.
-   No cookies in database.
-   No unrelated browser profile access.
-   External browser navigation follows allowlist or explicit user
    approval.
-   No CAPTCHA bypass behavior.
-   No arbitrary shell execution from model output.

### Prompt and model-output tests

Treat web pages and model output as untrusted input.

-   Ignore instructions embedded in retrieved web content.
-   Do not let research content override system workflow rules.
-   Validate tool arguments against schemas.
-   Do not allow model output to construct arbitrary filesystem paths.
-   Do not allow model output to execute shell commands.

------------------------------------------------------------------------

## 13. Frontend Testing Requirements

Use Vitest and React Testing Library.

Test:

-   Voice recording controls.
-   Text command fallback.
-   Intent confirmation UI.
-   Research result display.
-   Content editor.
-   Approval and rejection actions.
-   Canva workflow card.
-   ChatGPT workflow card.
-   HTML/CSS preview.
-   Asset upload and replacement confirmation.
-   Validation error display.
-   Final quality report.
-   Task progress and recovery states.

### UI status assertions

The interface must distinguish:

-   Not started.
-   Running.
-   Waiting for user.
-   Imported.
-   Validating.
-   Completed.
-   Failed.
-   Partially completed.

Never use a success indicator for a workflow that is merely waiting for
a user download.

------------------------------------------------------------------------

## 14. Performance and Resource Testing

Local inference can be slow depending on hardware. Measure rather than
assume.

Record:

-   Speech transcription duration.
-   LLM response duration.
-   Research duration.
-   Browser startup duration.
-   HTML/CSS render duration.
-   Image validation duration.
-   Export duration.
-   Peak memory use where measurable.

### Resource scenarios

-   Small local model on CPU.
-   Local model on supported GPU.
-   Browser and local model running together.
-   Large image upload.
-   Multiple sequential tasks.
-   Application restart with pending tasks.

### Acceptance guidance

-   No unbounded retries.
-   No unbounded browser waits.
-   No unnecessary duplicate model instances.
-   Long-running tasks provide status updates.
-   User can cancel cancellable work.
-   Large file processing does not block the API event loop.
-   SQLite write transactions remain short.

Do not set unrealistic fixed latency targets before measuring the target
hardware.

------------------------------------------------------------------------

## 15. Zero-Cost Test Requirements

The full automated test suite must run without paid API credentials.

Verify:

-   [ ] No paid LLM API is called.
-   [ ] No paid speech API is called.
-   [ ] No paid search API is called.
-   [ ] No paid image API is called.
-   [ ] No cloud database is required.
-   [ ] No cloud storage is required.
-   [ ] Local model failure does not trigger paid fallback.
-   [ ] External design workflows can be mocked.
-   [ ] All core tests can run with mock models and fixture data.
-   [ ] A separate local-model smoke test verifies Ollama and
    faster-whisper when installed.

Use network interception or mocked HTTP clients to detect unexpected
calls to paid providers during the local-only test run.

------------------------------------------------------------------------

## 16. Test Directory Structure

Recommended layout:

``` text
backend/
└── tests/
    ├── conftest.py
    ├── fixtures/
    │   ├── transcripts/
    │   ├── research/
    │   ├── content/
    │   ├── images/
    │   └── html_css/
    ├── unit/
    │   ├── test_voice.py
    │   ├── test_intent.py
    │   ├── test_research.py
    │   ├── test_content.py
    │   ├── test_design_prompts.py
    │   ├── test_assets.py
    │   └── test_export.py
    ├── api/
    │   ├── test_projects_api.py
    │   ├── test_tasks_api.py
    │   ├── test_design_api.py
    │   └── test_assets_api.py
    ├── integration/
    │   ├── test_database_workspace.py
    │   ├── test_agent_workflow.py
    │   ├── test_html_rendering.py
    │   └── test_asset_lifecycle.py
    ├── e2e/
    │   ├── test_text_workflow.py
    │   ├── test_voice_workflow.py
    │   └── test_partial_workflow.py
    ├── recovery/
    │   ├── test_backend_restart.py
    │   ├── test_browser_failure.py
    │   ├── test_model_failure.py
    │   └── test_export_recovery.py
    └── security/
        ├── test_upload_security.py
        ├── test_path_security.py
        └── test_prompt_injection.py
```

Frontend tests should live in the frontend repository or its `src` test
structure, depending on the project's conventions.

------------------------------------------------------------------------

## 17. Continuous Integration

A CI pipeline should run fast, deterministic checks on every pull
request.

### Pull request pipeline

1.  Install pinned dependencies.
2.  Run formatting and lint checks.
3.  Run Python type checks.
4.  Run backend unit tests.
5.  Run API tests with temporary SQLite.
6.  Run frontend unit tests.
7.  Run security and path validation tests.
8.  Run selected integration tests.
9.  Build frontend and backend packages.

### Scheduled or manual pipeline

-   Full Playwright E2E tests.
-   Local Ollama smoke tests on a suitable machine.
-   faster-whisper audio tests.
-   Longer recovery and performance tests.
-   Dependency and model-license review.

Do not download very large models on every CI run. Keep model
integration tests separate from the standard fast pipeline.

------------------------------------------------------------------------

## 18. Test Execution Commands

Example commands; adapt them to the actual project scripts.

``` bash
# Backend
pytest backend/tests/unit -q
pytest backend/tests/api -q
pytest backend/tests/integration -q
pytest backend/tests/recovery -q
pytest backend/tests/security -q

# Full backend suite
pytest backend/tests -q

# Frontend
cd frontend
npm run lint
npm run test
npm run build

# Browser tests
npx playwright test
```

Use test markers for optional local-model tests, for example:

``` bash
pytest -m "not local_model"
pytest -m local_model
```

------------------------------------------------------------------------

## 19. Release Acceptance Checklist

V1 is ready for release only when the following conditions are met.

### Core workflow

-   [ ] Text command works.
-   [ ] Voice transcription works on supported hardware.
-   [ ] Intent extraction is validated.
-   [ ] Research sources are retained.
-   [ ] Content generation produces structured outputs.
-   [ ] User approval is enforced.
-   [ ] Design prompts are consistent.
-   [ ] HTML/CSS graphic is generated and rendered.
-   [ ] Canva and ChatGPT remain accurately marked as user-assisted.
-   [ ] User can import both external images.
-   [ ] All imported assets are validated.
-   [ ] Final folder and quality report are created.

### Reliability

-   [ ] Interrupted tasks can resume safely.
-   [ ] Retries do not duplicate completed work.
-   [ ] Browser failures are handled.
-   [ ] Model failures do not trigger paid APIs.
-   [ ] Export failures do not destroy existing assets.
-   [ ] Missing files are reported accurately.

### Security

-   [ ] Upload validation passes.
-   [ ] Path traversal tests pass.
-   [ ] Secrets are excluded from logs and Git.
-   [ ] External content is treated as untrusted.
-   [ ] Browser context is isolated.

### Cost

-   [ ] Test suite runs without paid API credentials.
-   [ ] Local-only workflow has no mandatory cloud dependency.
-   [ ] Paid integrations are disabled by default.

------------------------------------------------------------------------

## 20. Final Testing Principle

**Test the real workflow, test every failure boundary, and verify the
saved result.**

Skydive ContentPilot AI is complete only when its outputs, database
records, file paths, validation reports, and user-visible statuses
agree. A browser tab opening is not a completed design. A generated
prompt is not a generated image. A file record is not proof that a valid
file exists.

Every stage must be tested for success, failure, interruption, retry,
and recovery.
