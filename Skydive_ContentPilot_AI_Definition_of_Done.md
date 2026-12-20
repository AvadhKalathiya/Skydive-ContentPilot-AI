# Skydive ContentPilot AI --- Definition of Done

## V1 Release Readiness, Functional Requirements, Quality Gates, and Sign-Off Checklist

**Product:** Skydive ContentPilot AI\
**Version:** V1 Definition of Done\
**Release type:** Local-first MVP\
**Architecture:** Next.js + FastAPI + LangGraph + Ollama +
faster-whisper + Playwright + SQLite

------------------------------------------------------------------------

## 1. Purpose

This document defines the conditions that must be met before Skydive
ContentPilot AI V1 can be considered complete and released.

A feature is not complete merely because its UI exists, its API returns
success, or an AI agent produces text. It is complete only when:

-   The expected behavior works.
-   Inputs and outputs are validated.
-   Data is saved correctly.
-   Errors are handled safely.
-   Tests pass.
-   The user can understand the current status.
-   Documentation is available.

The release must deliver a working end-to-end content-production
workflow, not just a visual prototype.

## 2. Product Outcome

A user must be able to:

1.  Give a voice or text command.
2.  Confirm the structured task.
3.  Research a niche or topic using permitted public sources.
4.  Review source-backed research.
5.  Generate and approve content.
6.  Prepare Canva and ChatGPT design instructions.
7.  Generate an HTML/CSS design locally.
8.  Open the external design websites in separate browser tabs.
9.  Download and import the Canva and ChatGPT images manually.
10. Validate all three design assets.
11. Export an organized final project folder.
12. Review a quality report that accurately identifies completed and
    missing outputs.

**The application must distinguish automated work from user-assisted
work.**

------------------------------------------------------------------------

## 3. P0 --- Mandatory Release Requirements

All P0 requirements must pass before V1 release.

### 3.1 Application Setup and Startup

-   [ ] Frontend installs and builds successfully.
-   [ ] Backend installs and starts successfully.
-   [ ] Configuration is managed through environment variables.
-   [ ] First-time setup instructions are documented.
-   [ ] Application creates required local data directories safely.
-   [ ] Database migrations run successfully.
-   [ ] Health-check endpoint reports backend status.
-   [ ] Missing local dependencies produce clear setup instructions.
-   [ ] No paid API key is required to start the application.

**Acceptance:** A developer can follow the setup guide on a supported
machine and start the local application without purchasing an API
subscription.

### 3.2 Voice and Text Command Input

-   [ ] User can enter a command using text.
-   [ ] User can record a voice command on supported browsers.
-   [ ] Audio upload is validated.
-   [ ] faster-whisper transcribes audio locally.
-   [ ] Transcript is visible to the user.
-   [ ] User can correct an inaccurate transcript.
-   [ ] Empty or unclear input is handled.
-   [ ] Text input works when microphone access or speech recognition is
    unavailable.

**Acceptance:** A valid text or voice command becomes a confirmed task
without silently changing the user's intent.

### 3.3 Intent Understanding

-   [ ] Local Ollama model can process the confirmed command.
-   [ ] Niche is extracted.
-   [ ] Explicit topic is preserved.
-   [ ] Topic discovery is identified correctly.
-   [ ] Region and research period are extracted when supplied.
-   [ ] Audience, platforms, language, and tone are extracted where
    available.
-   [ ] Deliverables are identified.
-   [ ] Output conforms to a validated Pydantic schema.
-   [ ] Missing essential information triggers clarification.
-   [ ] User can confirm or edit the task before research begins.

**Acceptance:** The application stores a validated task specification
and does not proceed with unresolved essential ambiguity.

### 3.4 Trend Research

-   [ ] Research agent receives the confirmed task specification.
-   [ ] Permitted public sources can be queried.
-   [ ] RSS/Atom feeds can be processed where configured.
-   [ ] Source title, URL, domain, and retrieval date are stored.
-   [ ] Publication date is stored only when available.
-   [ ] Research findings link to their source records.
-   [ ] Candidate topics or the user-provided topic are analyzed.
-   [ ] Evidence limitations are reported.
-   [ ] Unsupported metrics are not fabricated.
-   [ ] Research report is saved to the task workspace.

**Acceptance:** Every factual research finding presented as sourced has
a traceable source reference. If evidence is insufficient, the
application says so.

### 3.5 Content Generation

-   [ ] Local LLM generates a master content brief.
-   [ ] LinkedIn post is generated when requested.
-   [ ] Instagram caption is generated when requested.
-   [ ] Hashtags and call to action are generated where requested.
-   [ ] Content is consistent with the approved research.
-   [ ] Source references are retained for supported factual claims.
-   [ ] User can edit and approve content.
-   [ ] Regeneration creates a new version or preserves the previous
    version.
-   [ ] Approved content is not silently overwritten.

**Acceptance:** The user can review and approve the content that will be
used by all design workflows.

### 3.6 Design Prompt Generation

-   [ ] Canva design brief is generated.
-   [ ] ChatGPT image prompt is generated.
-   [ ] HTML/CSS structured design content is generated.
-   [ ] All three use the same approved topic and core message.
-   [ ] Dimensions and brand settings are specified.
-   [ ] Prompts do not add unsupported facts.
-   [ ] Design instructions can be copied from the UI.

**Acceptance:** All three design paths receive consistent instructions
based on the approved content.

### 3.7 Browser and External Design Workflows

-   [ ] Controlled Playwright browser session can start and stop.
-   [ ] Canva can be opened in its own tab when accessible.
-   [ ] ChatGPT can be opened in its own tab when accessible.
-   [ ] Tab records and workflow states are persisted.
-   [ ] User can see the design brief and image prompt.
-   [ ] User can copy the required instructions.
-   [ ] Each external workflow remains waiting for user action until an
    asset is imported.
-   [ ] Closed tabs and navigation failures are handled.
-   [ ] No CAPTCHA, login, or access restrictions are bypassed.
-   [ ] No unrelated personal browser data is accessed.

**Acceptance:** The app opens and coordinates the external workflows but
never claims that Canva or ChatGPT generated an image without evidence
of an imported file.

### 3.8 Local HTML/CSS Design Generation

-   [ ] Local template can be selected.
-   [ ] Approved content is inserted into the template.
-   [ ] Brand colors and typography are applied.
-   [ ] HTML file is generated.
-   [ ] CSS file is generated.
-   [ ] Playwright renders the design.
-   [ ] PNG screenshot is produced.
-   [ ] Output dimensions match the configured canvas.
-   [ ] Image opens and passes validation.
-   [ ] Source files are saved with the image.
-   [ ] Rendering failures are reported and recoverable.

**Acceptance:** The local design path produces a valid PNG and retains
the HTML/CSS source used to create it.

### 3.9 File Import and Asset Validation

-   [ ] User can import Canva image.
-   [ ] User can import ChatGPT image.
-   [ ] User can view imported assets.
-   [ ] PNG, JPEG, and WebP are handled according to configured policy.
-   [ ] Actual file content is checked, not only extension.
-   [ ] File size and pixel limits are enforced.
-   [ ] Corrupted and unsupported files are rejected.
-   [ ] Asset metadata is stored in SQLite.
-   [ ] SHA-256 hash is recorded.
-   [ ] Duplicate files are detected.
-   [ ] Replacement requires explicit confirmation.
-   [ ] Missing assets are clearly identified.

**Acceptance:** An asset becomes complete only after the file exists in
the workspace and passes validation.

### 3.10 Database and Workspace Storage

-   [ ] SQLite database initializes correctly.
-   [ ] SQLAlchemy models and Alembic migrations are available.
-   [ ] Foreign-key enforcement is enabled.
-   [ ] Project records are created.
-   [ ] Tasks are linked to the correct project.
-   [ ] Agent runs and workflow states are persisted.
-   [ ] Research sources and content versions are persisted.
-   [ ] Design workflow states are persisted independently.
-   [ ] Assets reference their project and task.
-   [ ] Files are stored under the configured workspace root.
-   [ ] Relative paths are used in database records.
-   [ ] Database and filesystem remain consistent after failures.

**Acceptance:** Restarting the application does not lose saved project
metadata, workflow status, or valid generated assets.

### 3.11 Final Export and Quality Report

-   [ ] Expected project folder is created.
-   [ ] Research files are included.
-   [ ] Content files are included.
-   [ ] Canva asset is included when imported.
-   [ ] ChatGPT asset is included when imported.
-   [ ] HTML, CSS, and rendered PNG are included.
-   [ ] Output summary is generated.
-   [ ] Quality report is generated.
-   [ ] Missing assets are listed.
-   [ ] Invalid assets are listed.
-   [ ] Export does not silently overwrite an existing project.
-   [ ] Task completion status reflects actual outputs.

**Acceptance:** The final folder contains all available outputs and an
accurate report. Missing external images must never be replaced with
fake placeholders.

------------------------------------------------------------------------

## 4. P1 --- Required Reliability and Operational Quality

P1 items should pass before a stable public release. Any exception must
be explicitly documented and accepted.

### 4.1 Workflow Orchestration

-   [ ] LangGraph coordinates the logical agent stages.
-   [ ] Agent inputs and outputs use shared schemas.
-   [ ] State is checkpointed at safe stage boundaries.
-   [ ] User approval interrupts and resumes the workflow correctly.
-   [ ] Retry count is bounded.
-   [ ] Completed stages are not unnecessarily repeated.
-   [ ] External actions are not repeated automatically when duplicate
    user work may result.

### 4.2 Error Handling and Recovery

-   [ ] Ollama unavailable state is handled.
-   [ ] faster-whisper failure is handled.
-   [ ] Research timeout is handled.
-   [ ] Browser crash is handled.
-   [ ] External website unavailable state is handled.
-   [ ] HTML render failure is handled.
-   [ ] Interrupted upload is handled.
-   [ ] Database write failure is handled.
-   [ ] Export failure is handled.
-   [ ] User cancellation is handled.
-   [ ] Recoverable tasks can resume from a safe checkpoint.

### 4.3 User Interface

-   [ ] Dashboard shows task status.
-   [ ] Research and content stages are visible.
-   [ ] Approval actions are clear.
-   [ ] Three design workflow cards show independent states.
-   [ ] Loading, waiting, success, warning, and failure states are
    distinct.
-   [ ] Validation errors are understandable.
-   [ ] User can retry recoverable failures.
-   [ ] User can stop supported running operations.
-   [ ] UI does not show false completion indicators.
-   [ ] Basic desktop and responsive layouts work.

### 4.4 Security and Privacy

-   [ ] File uploads are validated.
-   [ ] Path traversal is prevented.
-   [ ] Symlink escape is prevented where applicable.
-   [ ] Uploaded files are not executed.
-   [ ] Model output cannot run arbitrary shell commands.
-   [ ] Retrieved web content is treated as untrusted.
-   [ ] Secrets are stored outside source control.
-   [ ] Cookies and credentials are not logged.
-   [ ] Browser uses an application-controlled context.
-   [ ] Local data is not transmitted to paid services without explicit
    user choice.

### 4.5 Backup and Data Management

-   [ ] Database backup process is documented.
-   [ ] Workspace backup process is documented.
-   [ ] Restore procedure is tested.
-   [ ] Orphaned file detection is available or documented.
-   [ ] Temporary file cleanup works.
-   [ ] Project/task deletion is confirmed and workspace-restricted.

### 4.6 Observability

-   [ ] Task ID is included in operational logs.
-   [ ] Agent execution status is recorded.
-   [ ] Retry count is recorded.
-   [ ] Safe error details are recorded.
-   [ ] No secrets or sensitive browser state appear in logs.
-   [ ] User can identify which stage failed.

------------------------------------------------------------------------

## 5. P2 --- Optional Enhancements, Not V1 Release Blockers

These features may be deferred without blocking the V1 release:

-   [ ] Multiple user accounts and team workspaces.
-   [ ] Cloud synchronization.
-   [ ] Remote deployment.
-   [ ] PostgreSQL migration.
-   [ ] Automated social media publishing.
-   [ ] Fully unattended Canva design creation.
-   [ ] Fully unattended ChatGPT image generation.
-   [ ] Paid search or image-generation provider integrations.
-   [ ] Advanced brand kits and reusable templates.
-   [ ] Advanced analytics dashboard.
-   [ ] Scheduled content production.
-   [ ] Multi-language voice commands.
-   [ ] Distributed agent execution.

Do not present deferred capabilities as completed V1 features.

------------------------------------------------------------------------

## 6. Mandatory End-to-End Release Scenarios

All scenarios below must pass in a controlled test environment.

  -----------------------------------------------------------------------
  Test                    Scenario                Expected result
  ----------------------- ----------------------- -----------------------
  E2E-01                  Full text command       Completed task and
                          workflow with all three valid final folder
                          images                  

  E2E-02                  Full voice command      Correct transcript and
                          workflow                task

  E2E-03                  Canva image missing     Partial status and
                                                  missing-asset report

  E2E-04                  ChatGPT unavailable     Local HTML/CSS path
                                                  still works

  E2E-05                  Ollama unavailable      Clear local error; no
                                                  paid fallback

  E2E-06                  Invalid image uploaded  Upload rejected;
                                                  workflow not completed

  E2E-07                  Backend restart         Resume from safe
                          mid-workflow            checkpoint

  E2E-08                  Export failure          Valid assets preserved;
                                                  export retry works

  E2E-09                  User rejects generated  New version created;
                          content                 approval required again

  E2E-10                  Duplicate image         Duplicate detected; no
                          imported                silent overwrite

  E2E-11                  User cancels workflow   Safe cancellation and
                                                  state preservation

  E2E-12                  All paid integrations   Core local workflow
                          disabled                remains usable
  -----------------------------------------------------------------------

The full E2E suite must use fixture data or controlled test websites.
Live Canva and ChatGPT checks can be separate manual smoke tests because
their access and page behavior may change.

------------------------------------------------------------------------

## 7. Definition of Complete for Each Agent

  -----------------------------------------------------------------------
  Agent                               Done when
  ----------------------------------- -----------------------------------
  A01 Voice                           Audio is validated, transcribed
                                      locally, and transcript can be
                                      corrected

  A02 Intent                          Structured task passes schema
                                      validation and user confirmation

  A03 Research                        Findings and source metadata are
                                      saved with limitations disclosed

  A04 Content                         Master and requested platform
                                      content are generated and approval
                                      is recorded

  A05 Design Prompt                   Three consistent design
                                      instructions are generated

  A06 Workflow Controller             External tabs and independent
                                      workflow states are managed
                                      accurately

  A07 HTML/CSS                        HTML, CSS, and valid rendered PNG
                                      are saved

  A08 Quality/Export                  All available files are validated
                                      and export report reflects actual
                                      status
  -----------------------------------------------------------------------

An agent is not complete just because its Python function returns
without an exception.

------------------------------------------------------------------------

## 8. Definition of Complete for a Project

A content-production task is `completed` only if:

1.  The task specification is confirmed.
2.  Required research and content outputs exist.
3.  Required approvals are recorded.
4.  Canva image exists and passes validation.
5.  ChatGPT image exists and passes validation.
6.  HTML/CSS image and source files exist and pass validation.
7.  All required files are registered in the asset database.
8.  Final folder is created.
9.  Quality report passes required checks.
10. No unresolved blocking error remains.

If Canva or ChatGPT output is missing, the task must be
`partially_completed` or `waiting_for_user`, not `completed`.

### Overall status definitions

  Status                  Meaning
  ----------------------- -----------------------------------------------
  `draft`                 Task has been created but not confirmed
  `queued`                Ready to run
  `running`               System is executing a stage
  `waiting_for_user`      User approval or download/import is required
  `partially_completed`   Some required outputs are missing or invalid
  `completed`             All required outputs passed validation
  `failed`                Blocking system failure prevents continuation
  `cancelled`             User cancelled the task

------------------------------------------------------------------------

## 9. Code Quality and Repository Readiness

Before release:

-   [ ] No critical TODOs remain in P0 workflows.
-   [ ] No hard-coded API keys or secrets.
-   [ ] No unused paid API dependencies.
-   [ ] Python formatting and lint checks pass.
-   [ ] Frontend lint and build pass.
-   [ ] Type checks pass for configured projects.
-   [ ] Database migrations are committed.
-   [ ] Error handling is consistent.
-   [ ] Important services have tests.
-   [ ] No generated user assets or private browser state are committed.
-   [ ] `.env.example` is provided.
-   [ ] `.gitignore` covers local data, databases, secrets, and browser
    profiles.
-   [ ] README contains installation and run instructions.

------------------------------------------------------------------------

## 10. Documentation Required Before Release

The repository must include or link to:

-   [ ] Product definition.
-   [ ] Final user workflow.
-   [ ] UI/UX reference.
-   [ ] Technical architecture.
-   [ ] AI agent specifications.
-   [ ] Automation requirements.
-   [ ] Database and file structure.
-   [ ] Zero-cost requirements.
-   [ ] Testing requirements.
-   [ ] Definition of Done.
-   [ ] Installation guide.
-   [ ] Environment configuration guide.
-   [ ] Troubleshooting guide.
-   [ ] Backup and restore guide.

Documentation must match the implemented behavior. If implementation
differs from the original plan, update the documentation before release.

------------------------------------------------------------------------

## 11. Release Verification Procedure

Perform these steps on a clean test environment:

1.  Clone the repository.
2.  Follow the documented installation steps.
3.  Configure local data directories.
4.  Start SQLite-backed backend.
5.  Start the frontend.
6.  Verify local Ollama integration.
7.  Verify faster-whisper or text fallback.
8.  Run unit and API tests.
9.  Run integration tests.
10. Run browser and E2E tests.
11. Run recovery and security tests.
12. Disable all paid integrations.
13. Complete a full fixture-backed workflow.
14. Inspect database records and generated files.
15. Verify the final quality report.
16. Restart the application and verify project persistence.
17. Confirm no paid API calls were made.
18. Review all release blockers.

------------------------------------------------------------------------

## 12. Release Sign-Off

V1 can be marked ready only when the responsible developer has reviewed
the evidence.

  Sign-off area        Required evidence                       Status
  -------------------- --------------------------------------- ---------
  Core functionality   Passing core E2E scenarios              Pending
  Agent behavior       Agent and schema tests                  Pending
  Browser workflows    Playwright and manual smoke tests       Pending
  File storage         Database/filesystem consistency tests   Pending
  Recovery             Restart and failure-injection tests     Pending
  Security             Upload and path tests                   Pending
  Zero-cost            Tests with paid integrations disabled   Pending
  Documentation        Current setup and operation guides      Pending

Do not pre-mark these as passed. Update the status only after the
corresponding tests have actually run.

------------------------------------------------------------------------

## 13. Final Release Rule

**Release only when the product works end to end, survives expected
failures, and reports the truth.**

A polished dashboard is not sufficient. A generated prompt is not an
image. An opened browser tab is not a completed design. A database
record is not proof that a file exists.

Skydive ContentPilot AI V1 is done when a user can issue a voice or text
command, review the research and content, complete the three design
paths, import and validate external assets, and receive an accurate,
organized final project folder --- with no mandatory paid API
dependency.
