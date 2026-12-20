# Skydive ContentPilot AI --- Zero-Cost Requirements

## Local Models, Open-Source Components, and No Mandatory Paid API Dependencies

**Product:** Skydive ContentPilot AI\
**Version:** V1 Cost and Dependency Specification\
**Primary goal:** ₹0 mandatory software/API expenditure for the
local-first MVP\
**Architecture:** Local-first, open-source, user-assisted external
design workflows

------------------------------------------------------------------------

## 1. Purpose

This document defines the cost, model, infrastructure, and dependency
requirements for building and operating Skydive ContentPilot AI without
requiring paid APIs.

The product should be usable with locally installed open-source software
and free-tier external websites where available.

**Zero-cost means zero mandatory software or API subscription/payment
for the V1 workflow.** It does not mean that hardware, electricity,
internet access, storage, or the user's time have no cost.

No agent may silently switch to a paid API, paid model, or paid service
when a local component fails.

## 2. Core Zero-Cost Principles

1.  Prefer local inference over paid cloud inference.
2.  Prefer open-source libraries over paid SaaS dependencies.
3.  Run speech recognition locally.
4.  Run the LLM locally.
5.  Use SQLite and local filesystem storage.
6.  Generate HTML/CSS graphics locally.
7.  Use browser automation only for permitted, user-assisted website
    workflows.
8.  Make optional external integrations replaceable.
9.  Never require a credit card or paid API key to start the local MVP.
10. Clearly disclose any optional paid service and obtain user approval
    before use.

------------------------------------------------------------------------

## 3. Recommended V1 Technology Stack

  -----------------------------------------------------------------------
  Layer             Recommended       Execution         Mandatory paid
                    technology                          API
  ----------------- ----------------- ----------------- -----------------
  Frontend          Next.js,          Local             No
                    TypeScript,                         
                    Tailwind CSS                        

  Backend           Python, FastAPI,  Local             No
                    Pydantic                            

  Agent             LangGraph         Local             No
  orchestration                                         

  Local LLM runtime Ollama            Local             No

  Speech            faster-whisper    Local             No
  recognition                                           

  Database          SQLite            Local             No

  ORM and           SQLAlchemy,       Local             No
  migrations        Alembic                             

  Browser           Playwright        Local             No
  automation                                            

  Image validation  Pillow            Local             No

  HTML/CSS          Playwright        Local             No
  rendering         browser                             

  Feed processing   Python RSS/Atom   Local             No
                    parser                              

  Research sources  Public web pages  Internet required No mandatory paid
                    and RSS feeds                       API

  File storage      Local filesystem  Local             No
  -----------------------------------------------------------------------

All libraries and models should be checked for current license terms and
redistribution requirements before packaging or commercial distribution.

------------------------------------------------------------------------

## 4. Local LLM Requirements

### Runtime: Ollama

Use Ollama to run compatible language models locally.

Responsibilities:

-   Understand the user's content-production instructions.
-   Extract structured intent.
-   Summarize collected research.
-   Analyze source-backed findings.
-   Generate content drafts.
-   Prepare design prompts.
-   Produce structured JSON conforming to Pydantic schemas.

### Model selection

Choose a model based on available RAM, VRAM, CPU, response quality, and
context requirements. Model sizes and quantizations change, so do not
hard-code one model as universally suitable.

Potential model families to evaluate:

-   Qwen instruct models.
-   Llama instruct models.
-   Gemma instruct models.
-   Other locally runnable models with suitable licenses.

Before selecting a model, verify:

-   Model license and commercial-use permissions.
-   Minimum memory requirements.
-   Quantization availability.
-   Context-window support.
-   Tool/structured-output compatibility.
-   Actual quality on the project's task examples.

### Model configuration

Keep the model name configurable:

``` env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=<configured-local-model>
LLM_TEMPERATURE=0.3
LLM_TIMEOUT_SECONDS=180
```

The placeholder must be replaced with a model installed on the user's
machine.

### Local model rules

-   Do not call a paid cloud LLM automatically if Ollama is offline.
-   Show a clear error if the configured local model is unavailable.
-   Allow the user to install or select another local model.
-   Validate generated JSON using Pydantic.
-   Use bounded retries for malformed output.
-   Do not treat model-generated research claims as verified facts.
-   Store the model name and configuration version with each agent run
    where useful.

------------------------------------------------------------------------

## 5. Local Speech-to-Text Requirements

### Runtime: faster-whisper

Use faster-whisper to transcribe microphone recordings locally.

Responsibilities:

-   Accept recorded audio.
-   Convert supported audio into a transcription-compatible format.
-   Transcribe speech.
-   Return transcript text and available language/confidence metadata.
-   Allow the user to correct the transcript.

### Requirements

-   No mandatory cloud speech-to-text API.
-   Audio processing must happen on the local machine.
-   Use configurable model size according to available hardware.
-   Provide text-command fallback.
-   Remove temporary audio after processing according to the retention
    setting.
-   Do not claim perfect transcription; ask for correction when speech
    is unclear.

Example configuration:

``` env
STT_PROVIDER=faster_whisper
STT_MODEL_SIZE=<configured-model-size>
STT_DEVICE=auto
STT_COMPUTE_TYPE=auto
AUDIO_TEMP_RETENTION_MINUTES=60
```

Actual compute type and device must be selected based on the installed
hardware and supported runtime.

------------------------------------------------------------------------

## 6. Zero-Cost Research Strategy

### Research sources

The Trend Research Agent may use:

-   Public search-result pages where access is permitted.
-   Public Google Trends website.
-   Public RSS and Atom feeds.
-   Official company blogs.
-   Official product announcements.
-   Public news and technology publications.
-   Public research reports and documentation.

### Research implementation

Use:

-   Playwright for permitted public browser navigation.
-   Python HTTP clients for permitted feeds and pages.
-   RSS/Atom parsing libraries.
-   Local parsing and summarization.
-   SQLite to store source metadata and findings.

### Important limitations

-   Do not assume Google Trends has a free, stable, official API for
    this application.
-   Do not invent search volume, trend percentages, or engagement
    metrics.
-   Public websites can change layout, rate-limit requests, or block
    automation.
-   Respect terms of service, robots.txt where applicable, rate limits,
    and copyright.
-   Do not bypass login, CAPTCHA, paywalls, or access controls.
-   If a source is inaccessible, record the limitation and continue with
    other permitted sources.

### Research fallback

If browser research is unavailable:

1.  Try approved RSS feeds.
2.  Try official public pages.
3.  Use other permitted public sources.
4.  Report limited evidence if sources remain unavailable.
5.  Never switch to a paid research API without user approval.

------------------------------------------------------------------------

## 7. Zero-Cost Design and Image Workflow

The product has three design paths.

### Path 1 --- Canva (user-assisted)

-   Open Canva in a browser tab.
-   Show the prepared design brief.
-   User selects and edits a template.
-   User downloads the image.
-   User imports it into Skydive.

Canva account access and feature availability depend on Canva's current
plan and limits. Do not assume all templates or features are free. V1
must not require Canva Autofill API access.

### Path 2 --- ChatGPT image generation (user-assisted)

-   Open ChatGPT in a browser tab.
-   Show a copy-ready image prompt.
-   User submits the prompt.
-   User reviews and downloads the selected image.
-   User imports it into Skydive.

Image generation availability and limits depend on the user's current
ChatGPT access. Do not assume unlimited free image generation. Do not
automate around account restrictions or claim that opening ChatGPT
generated an image.

### Path 3 --- Local HTML/CSS design (automated)

-   Generate HTML and CSS from approved structured content.
-   Render with local Playwright.
-   Capture a PNG.
-   Validate with Pillow.
-   Save source and output files locally.

This path is the reliable automated design fallback when external image
generation is unavailable.

------------------------------------------------------------------------

## 8. Database and File Storage Costs

Use SQLite and the local filesystem.

### Requirements

-   Store structured metadata in SQLite.
-   Store image and document binaries on disk.
-   Use a configurable workspace root.
-   Avoid mandatory cloud database services.
-   Avoid mandatory cloud object storage.
-   Store relative paths in database records.
-   Back up the database and workspace together.
-   Provide configurable cleanup for temporary files.

Example:

``` env
DATABASE_URL=sqlite:///./data/database/contentpilot.db
WORKSPACE_ROOT=./data/workspaces
TEMP_ROOT=./data/temp
BACKUP_ROOT=./data/backups
```

Ensure paths are resolved safely for the operating system and deployment
environment. Do not expose absolute local paths to untrusted clients.

------------------------------------------------------------------------

## 9. Browser Automation Costs and Limits

Use Playwright with a locally installed browser.

### Requirements

-   No paid browser automation service is required.
-   Run browser automation on the user's machine.
-   Use a dedicated application-controlled browser context.
-   Allow the user to log in manually where required.
-   Do not copy or extract unrelated browser profiles or cookies.
-   Do not bypass CAPTCHA or other access restrictions.
-   Provide manual workflow fallback if browser automation fails.

The application must not rely on a paid hosted browser or remote
automation service.

------------------------------------------------------------------------

## 10. Optional Services --- Never Mandatory

The following may be considered optional future integrations, but must
not be required for V1:

  -----------------------------------------------------------------------
  Service category        V1 requirement          Policy
  ----------------------- ----------------------- -----------------------
  Cloud LLM API           Not required            Only with explicit user
                                                  choice

  Paid speech API         Not required            Local faster-whisper
                                                  first

  Paid search API         Not required            Public sources and
                                                  feeds first

  Cloud database          Not required            SQLite first

  Cloud storage           Not required            Local filesystem first

  Paid image-generation   Not required            User-assisted ChatGPT
  API                                             and local HTML/CSS

  Paid browser automation Not required            Local Playwright

  Paid hosting            Not required            Local development and
                                                  execution
  -----------------------------------------------------------------------

If a paid integration is added in a future version, it must be optional,
disabled by default, and clearly identified in settings.

------------------------------------------------------------------------

## 11. Dependency and License Management

### Requirements

-   Pin tested dependency versions.
-   Maintain a reproducible Python environment.
-   Maintain a JavaScript lockfile.
-   Record model names and versions.
-   Review licenses before commercial distribution.
-   Avoid unmaintained or unnecessary libraries.
-   Keep the dependency set as small as practical.
-   Run vulnerability checks periodically.
-   Do not download or execute unknown binaries automatically.

### Python environment

Use `pyproject.toml` and a lockfile, managed with a suitable package
manager such as `uv`.

Example dependency groups:

``` toml
[project]
name = "skydive-contentpilot-ai"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
  "fastapi",
  "uvicorn",
  "pydantic",
  "sqlalchemy",
  "alembic",
  "langgraph",
  "playwright",
  "faster-whisper",
  "pillow"
]
```

This is a starting list, not a complete pinned production dependency
manifest. Add only packages actually used by the implementation and pin
tested versions in the lockfile.

### Frontend

-   Use npm, pnpm, or another supported package manager.
-   Commit the corresponding lockfile.
-   Avoid dependencies that require paid hosted services at runtime.
-   Keep frontend features functional when optional integrations are
    disconnected.

------------------------------------------------------------------------

## 12. Runtime Hardware Requirements

Local inference has no mandatory API fee, but it consumes local compute
resources.

Actual requirements depend on the chosen LLM, quantization, speech
model, context length, browser workload, and concurrent tasks.

### Hardware guidance

  -----------------------------------------------------------------------
  Hardware situation                  Expected approach
  ----------------------------------- -----------------------------------
  Lower-memory machine                Use a small quantized LLM and
                                      smaller speech model; process
                                      sequentially

  Mid-range machine                   Use a medium local model if memory
                                      allows

  GPU-equipped machine                Configure supported acceleration
                                      after testing

  No compatible GPU                   CPU inference may work but can be
                                      slower

  Insufficient memory                 Reduce model size/context or use
                                      text-only mode
  -----------------------------------------------------------------------

Do not promise a specific response speed or guarantee that every model
runs on every computer.

### Resource management

-   Do not run multiple large model instances unnecessarily.
-   Process heavy tasks sequentially on constrained hardware.
-   Allow cancellation of long-running tasks.
-   Provide progress and timeout states.
-   Release temporary memory and files when possible.
-   Let the user configure model size and concurrency.

------------------------------------------------------------------------

## 13. No Silent Paid Fallback Policy

This is a mandatory application rule.

If a local component fails:

1.  Stop the affected stage safely.
2.  Display which component is unavailable.
3.  Explain the local recovery option.
4.  Offer a manual fallback if available.
5.  Do not transmit user content to a cloud service automatically.
6.  Do not request a paid API key unless the user explicitly chooses
    that integration.
7.  Record the failure and allow a safe retry.

Example:

``` json
{
  "component": "ollama",
  "status": "unavailable",
  "fallback": "manual_input_or_local_model_setup",
  "paid_api_fallback": false,
  "message": "The configured local model is not responding. No paid API was called."
}
```

------------------------------------------------------------------------

## 14. Environment Configuration

Keep optional providers disabled by default.

Example `.env.example`:

``` env
APP_ENV=development
APP_HOST=127.0.0.1
APP_PORT=8000

DATABASE_URL=sqlite:///./data/database/contentpilot.db
WORKSPACE_ROOT=./data/workspaces
TEMP_ROOT=./data/temp
BACKUP_ROOT=./data/backups

LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=<configured-local-model>
LLM_TIMEOUT_SECONDS=180

STT_PROVIDER=faster_whisper
STT_MODEL_SIZE=<configured-model-size>
STT_DEVICE=auto
STT_COMPUTE_TYPE=auto

BROWSER_ENGINE=playwright
BROWSER_HEADLESS=false

ENABLE_CLOUD_LLM=false
ENABLE_PAID_SEARCH_API=false
ENABLE_PAID_IMAGE_API=false
ENABLE_CLOUD_STORAGE=false
```

Never put actual API keys, passwords, cookies, or personal credentials
in `.env.example` or source control.

------------------------------------------------------------------------

## 15. Cost Transparency

### Mandatory software/API expenditure

The V1 architecture is designed to require **₹0 in mandatory
software/API subscriptions or usage fees**, provided the user runs the
local components and uses only available free access for optional
external websites.

### Costs that still exist

-   Computer or laptop hardware.
-   Electricity.
-   Internet connection.
-   Disk space and backups.
-   User time.
-   Optional paid model or website access if the user independently
    chooses it.

Do not describe the system as literally free to operate.

### Cost-control requirements

-   No mandatory API billing account.
-   No hidden cloud inference.
-   No background paid requests.
-   No automatic plan upgrades.
-   No automatic purchase of credits.
-   Display optional paid dependencies clearly.
-   Keep the local workflow usable without optional services.

------------------------------------------------------------------------

## 16. Zero-Cost Acceptance Criteria

The V1 release passes the cost requirements only when:

-   [ ] The application starts without a paid API key.
-   [ ] Intent extraction runs with the configured local LLM.
-   [ ] Content generation runs with the configured local LLM.
-   [ ] Voice transcription runs locally.
-   [ ] Research can use permitted public sources without a paid search
    API.
-   [ ] SQLite and local filesystem storage work without cloud accounts.
-   [ ] HTML/CSS graphics render locally.
-   [ ] Playwright runs locally.
-   [ ] Canva and ChatGPT workflows remain optional user-assisted paths.
-   [ ] The app does not silently call paid services.
-   [ ] A missing local model produces a clear error.
-   [ ] The user can complete a reduced text-only workflow if microphone
    or external websites are unavailable.
-   [ ] Optional paid integrations are disabled by default.

------------------------------------------------------------------------

## 17. Implementation Order

1.  Build the local application shell.
2.  Configure SQLite and local filesystem storage.
3.  Install and verify Ollama.
4.  Install and verify the selected local LLM.
5.  Integrate faster-whisper and test local transcription.
6.  Implement LangGraph using local model calls.
7.  Implement permitted public-source research.
8.  Implement local HTML/CSS design rendering.
9.  Add Playwright browser workflows for Canva and ChatGPT.
10. Add asset import, validation, and export.
11. Test with all paid integrations disabled.
12. Verify no network requests are made to paid APIs during the
    local-only acceptance test.

------------------------------------------------------------------------

## 18. Final Zero-Cost Architecture

``` mermaid
flowchart TD
    U["User Voice or Text"] --> STT["faster-whisper (Local)"]
    STT --> LLM["Ollama + Local LLM"]
    LLM --> GRAPH["LangGraph Workflow"]
    GRAPH --> R["Public Research + RSS"]
    GRAPH --> C["Local Content Generation"]
    GRAPH --> D["Design Prompt Generation"]
    D --> CANVA["Canva: User Assisted"]
    D --> CHATGPT["ChatGPT: User Assisted"]
    D --> HTML["HTML/CSS: Local Generation"]
    HTML --> PW["Playwright Local Renderer"]
    CANVA --> IMPORT["User Asset Import"]
    CHATGPT --> IMPORT
    PW --> IMPORT
    IMPORT --> VALIDATE["Pillow + File Validation"]
    VALIDATE --> STORE["SQLite + Local Filesystem"]
```

## 19. Final Principle

**Local-first by default. Paid services only by explicit choice.**

Skydive ContentPilot AI must remain usable without mandatory paid API
dependencies. Local models handle speech and language tasks, public
sources support research, HTML/CSS handles automated graphic generation,
and user-assisted Canva/ChatGPT workflows provide optional external
design capabilities.

The system must be transparent about hardware requirements, external
free-tier limits, model licenses, and any optional costs.
