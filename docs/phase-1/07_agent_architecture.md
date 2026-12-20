# Phase 1 — AI Agent Architecture

**Orchestration:** Single LangGraph `StateGraph` (`ContentWorkflowState`) with SQLite checkpointing  
**Runtime Agents:** `A01`–`A08` (logical nodes/services inside the modular monolith; no separate microservices)  
**Development-Support Agents:** `ARCH-01`, `DEV-01`, `QA-01`

---

## 1. LangGraph Shared State & Communication

Agents do not call each other ad hoc or pass untrusted raw dicts. Each node reads from and writes to a typed `ContentWorkflowState` (`TypedDict` backed by Pydantic validation at node boundaries) and logs an `agent_runs` record + `workflow_events` entry.

```python
class ContentWorkflowState(TypedDict, total=False):
    project_id: str
    task_id: str
    user_command: str
    transcript: str
    intent: dict[str, Any]
    intent_confirmed: bool
    research_results: dict[str, Any]
    sources: list[dict[str, Any]]
    selected_topic: str
    master_content: dict[str, Any]
    design_prompts: dict[str, Any]
    content_approved: bool
    design_workflow_status: dict[str, Any]
    generated_assets: list[dict[str, Any]]
    imported_assets: list[dict[str, Any]]
    validation_results: dict[str, Any]
    errors: list[dict[str, Any]]
    current_stage: str
    overall_status: str
```

Execution pauses via LangGraph `interrupt()` / approval gates at:
1. **Intent Confirmation** (after `A02`, before `A03`).
2. **Content & Prompt Approval** (after `A05`, before `A06`/`A07`).
3. **External Design Assets** (during `A06`, waiting for Canva & ChatGPT uploads before final `A08` `completed` status).

---

## 2. Runtime Content-Production Agents (`A01`–`A08`)

### A01 — Voice Input & Transcription
- **Responsibility:** Validate uploaded browser audio (`webm`/`ogg`/`wav`) and transcribe locally via `faster-whisper` (`small`, `cpu`, `int8`), or pass through text fallback.
- **Input / Output Schema:** `VoiceTranscribeRequest(task_id, audio_path, language_hint)` → `VoiceTranscribeResult(task_id, transcript, language, confidence, requires_user_correction)`.
- **Tools & Permissions:** `faster-whisper`, temporary audio workspace (`99_Temp/`). No browser or arbitrary filesystem access.
- **Dependencies:** `faster-whisper` (+ `PyAV`/`ffmpeg`).
- **Error Handling & Retry:** 1 retry on transient decode; on failure, preserve audio/offer manual text input.
- **Validation & Approval:** Reject empty/oversized (>20 MB) audio; user edits/confirms transcript.
- **Completion Criteria:** Non-empty transcript returned and displayed for user review.

### A02 — Intent Understanding Agent
- **Responsibility:** Parse confirmed transcript/text into a structured `ContentTask` specification (`niche`, `topic`, `topic_discovery`, `region`, `research_period`, `audience`, `platforms`, `language`, `tone`, `deliverables`).
- **Input / Output Schema:** `IntentRequest(task_id, transcript)` → `ContentTask` (Pydantic).
- **Tools & Permissions:** Ollama (`qwen2.5:3b`) + Pydantic validator. No shell, DB, or browser tools.
- **Dependencies:** Ollama service.
- **Error Handling & Retry:** Up to 2 bounded JSON-correction retries on malformed LLM output; if essential fields are missing, return `awaiting_clarification`.
- **Validation & Approval:** Pydantic enum validation; user-specified `topic` must never be silently overwritten. **Requires explicit user confirmation.**
- **Completion Criteria:** Validated `ContentTask` saved to `task_inputs` and approved by user.

### A03 — Trend Research Agent
- **Responsibility:** Collect source-backed evidence from permitted public sources (RSS/Atom feeds, official blogs, permitted public search/Google Trends pages) and rank candidate topics transparently.
- **Input / Output Schema:** `ResearchRequest(task_id, niche, topic, topic_discovery, region, research_period)` → `ResearchResult(candidate_topics, recommended_topic, sources, findings, limitations)`.
- **Tools & Permissions:** `feedparser`, `httpx`, `Playwright` (read-only public pages), `beautifulsoup4`, optional Ollama summarization. **Prohibited:** CAPTCHA/login bypass, fabricated metrics.
- **Dependencies:** Internet access, `A02` confirmed task.
- **Error Handling & Retry:** Per-source timeout (15s) + 1 retry; if a source fails, log warning and continue with remaining sources. Return `limited_evidence` honestly if <3 sources found.
- **Validation & Approval:** Valid URLs, non-empty titles, separate `published_at` vs `retrieved_at`. User can review/switch selected topic.
- **Completion Criteria:** `research_report.md`, `research.json`, `sources.json`, `topic_analysis.json` saved and persisted to `research_sources` + `research_findings`.

### A04 — Analysis & Content Generation Agent
- **Responsibility:** Synthesize research into one Master Content Brief (headline, hook, key points, LinkedIn post, Instagram caption, hashtags, CTA, `source_ids`).
- **Input / Output Schema:** `ContentRequest(task_id, research_report, sources, selected_topic, audience, platforms, language, tone)` → `MasterContentBrief` (Pydantic).
- **Tools & Permissions:** Ollama (`qwen2.5:3b`), `content_outputs` repository. No external publishing tools.
- **Dependencies:** Ollama, `A03` research outputs.
- **Error Handling & Retry:** Up to 2 bounded retries on schema failure; preserve prior approved versions (`version + 1`) on regeneration.
- **Validation & Approval:** Required fields non-empty; `source_ids` reference valid task sources. **Requires explicit user approval before design workflows.**
- **Completion Criteria:** Approved `content_outputs` version persisted and `02_Content/*.md` files written.

### A05 — Design Prompt Agent
- **Responsibility:** Generate three aligned design instructions from the approved Master Brief + Brand Settings: Canva brief, ChatGPT image prompt, and structured HTML/CSS copy.
- **Input / Output Schema:** `DesignPromptRequest(task_id, approved_content, brand_settings, dimensions)` → `DesignPromptsOutput(visual_direction, canva_design_brief, chatgpt_image_prompt, html_css_content)`.
- **Tools & Permissions:** Ollama (`qwen2.5:3b`), Brand Settings reader.
- **Dependencies:** Ollama, `A04` approved content.
- **Error Handling & Retry:** Up to 2 bounded retries; regenerating prompts never mutates approved `A04` content.
- **Validation & Approval:** Consistent topic/message/brand colors across all 3 outputs; reviewed alongside Content Studio approval.
- **Completion Criteria:** `design_prompts.md` written and `design_workflows.instructions_json` populated.

### A06 — Design Workflow Controller (Deterministic)
- **Responsibility:** Manage Playwright browser lifecycle, open Canva and ChatGPT tabs for user-assisted work, trigger `A07`, and track each workflow state independently.
- **Input / Output Schema:** `WorkflowLaunchRequest(task_id, content_approved, design_prompts)` → `DesignWorkflowStatusMap(canva, chatgpt, html_css)`.
- **Tools & Permissions:** Playwright `BrowserManager`, `TabRegistry`, `design_workflows` repository. **Prohibited:** Auto-submitting prompts, bypassing login/CAPTCHA, marking external tabs complete without file import.
- **Dependencies:** Playwright Chromium, `A05` prompts, user approval.
- **Error Handling & Retry:** No automatic tab-reopening loops; if Canva/ChatGPT fails to load, mark that workflow `failed`/`waiting_for_user` and continue `A07`.
- **Validation & Approval:** Opening tab transitions only to `opened` / `waiting_for_user`.
- **Completion Criteria:** Tabs launched (if requested) and workflow states accurately persisted.

### A07 — HTML/CSS Design Agent
- **Responsibility:** Populate a deterministic local HTML/CSS template with approved structured content and Brand Settings, render via Playwright Chromium, check overflow, and export PNG.
- **Input / Output Schema:** `HtmlRenderRequest(task_id, content, brand, canvas_size, template_id)` → `HtmlRenderResult(html_path, css_path, png_path, validation)`.
- **Tools & Permissions:** Jinja2/HTML template engine, Playwright headless renderer, Pillow, `WorkspaceManager`. **Prohibited:** Executing arbitrary LLM-generated JS/shell.
- **Dependencies:** Playwright Chromium, Pillow, `A05` `html_css_content`.
- **Error Handling & Retry:** 1 retry on transient Playwright timeout; preserve source files on failure.
- **Validation & Approval:** Exact canvas dimensions (`1080×1080` or `1200×1200`), DOM overflow check (`scrollHeight <= clientHeight`), Pillow readability check. User can preview/regenerate.
- **Completion Criteria:** `design.html`, `style.css`, and validated `html_css_design.png` saved under `03_Designs/03_HTML_CSS/` and registered in `assets`.

### A08 — Quality & Export Agent (Deterministic)
- **Responsibility:** Validate all imported and generated assets (MIME, Pillow decode, dimensions, SHA-256), detect missing deliverables, write `output_summary.json` + `quality_report.json`, and finalize task status.
- **Input / Output Schema:** `ExportRequest(task_id)` → `ExportResult(status, outputs, missing_items, quality_report_path)`.
- **Tools & Permissions:** `WorkspaceManager`, Pillow, `hashlib` (SHA-256), SQLite repositories. **Prohibited:** Creating fake placeholder images or overwriting existing exports silently.
- **Dependencies:** `A03`, `A04`, `A07`, and user-imported assets (if provided).
- **Error Handling & Retry:** Atomic write to `04_Final_Report/`; idempotent export retry.
- **Validation & Approval:** `completed` only if all required outputs pass; `partially_completed` if Canva or ChatGPT image is missing.
- **Completion Criteria:** `04_Final_Report/output_summary.json` and `quality_report.json` written and `exports` row committed.

---

## 3. Development-Support Agents (Non-Runtime)

- **`ARCH-01` (Architect Agent):** Designs/reviews system architecture, DB schemas, API contracts, and ADRs. Read-only on production data; proposes changes for developer approval.
- **`DEV-01` (Developer Agent):** Implements approved frontend, backend, LangGraph nodes, migrations, and tests. Must not silently redesign architecture or fabricate test results.
- **`QA-01` (QA Agent):** Plans tests, reviews diffs, runs Pytest/Vitest/Playwright, verifies security/recovery, and issues evidence-based release recommendations.
