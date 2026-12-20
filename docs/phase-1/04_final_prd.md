# Phase 1 — Consolidated Product Requirements Document (PRD)

**Product:** Skydive ContentPilot AI  
**Version:** V1 (Local-First MVP)  
**Status:** Consolidated from Approved Specifications (Phase 1)

---

## 1. Product Vision & Problem Statement

### Vision
Turn a single natural-language voice (or text) command into a researched, written, designed, quality-validated, and cleanly organized social media content package—running **local-first** with **₹0 mandatory software or API expenditure**.

### Problem Statement
Independent creators, engineers, and small teams spend hours switching between voice notes, search engines, RSS feeds, AI chat tools, Canva, and local folders to produce consistent multi-platform content. Existing cloud tools either charge recurring fees, fabricate unsupported statistics, or falsely promise fully unattended automation of external design platforms (Canva, ChatGPT) that require human judgment and account access.

### Target Users
- **Primary:** Solo creators, AI/tech educators, indie founders, and technical marketers on desktop (Windows/macOS/Linux) who want fast, source-backed LinkedIn and Instagram content packages.
- **V1 Scope:** Single-user, local desktop/web operation.

---

## 2. Core Features & Functional Requirements

| ID | Feature | Functional Requirements |
|---|---|---|
| **FR-01** | **Voice & Text Command Input** | Capture browser microphone audio (`MediaRecorder`), validate upload size/format, transcribe locally via `faster-whisper`, allow user transcript editing, and provide a first-class text input fallback. |
| **FR-02** | **Intent Understanding & Confirmation** | Extract structured `ContentTask` JSON (`niche`, `topic`, `topic_discovery`, `region`, `research_period`, `audience`, `platforms`, `language`, `tone`, `deliverables`) via Ollama + Pydantic; ask focused clarification if essential fields are missing; require user confirmation before research. Preserve user-specified topics. |
| **FR-03** | **Public-Source Trend Research** | Query permitted public sources (RSS/Atom feeds, official blogs, permitted public search/Google Trends pages via Playwright/HTTPX). Store `title`, `url`, `domain`, `published_at` (only if known), `retrieved_at`, and findings. Rank candidate topics transparently; never fabricate search volume or trend scores; report limited evidence honestly. |
| **FR-04** | **Analysis & Content Generation** | Generate a single consistent Master Content Brief (selected topic, headline, hook, key points, LinkedIn post, Instagram caption, hashtags, CTA, source IDs) using Ollama. Support section-level regeneration without overwriting approved versions. Require user approval before launching design workflows. |
| **FR-05** | **Design Prompt Generation** | Derive three consistent design instructions from the approved Master Brief: (1) Canva design brief, (2) ChatGPT image-generation prompt, (3) structured HTML/CSS graphic content, aligned with Brand Settings and target dimensions (`1080×1080`, optional `1200×1200`). |
| **FR-06** | **Three-Tab Design Workflow Coordination** | Open Canva (`canva.com`) and ChatGPT (`chatgpt.com`) in managed Playwright tabs as **user-assisted** workflows with copy-ready briefs/prompts. Execute local HTML/CSS design generation automatically. Track each workflow independently (`not_started`, `opened`, `waiting_for_user`, `asset_imported`, `completed`, `failed`, `skipped`). |
| **FR-07** | **Local HTML/CSS Design Renderer** | Populate deterministic local HTML/CSS templates with approved copy, brand colors, fonts, and logo; render via Playwright Chromium; check for text overflow; export PNG and retain `design.html` and `style.css`. |
| **FR-08** | **Asset Import & Validation** | Support file picker and drag-and-drop import for Canva and ChatGPT downloads. Validate actual file bytes/MIME (PNG, JPEG, WebP), dimensions, file size, and SHA-256 hash via Pillow. Detect duplicates and require confirmation before replacing assets. |
| **FR-09** | **Final Project Export & Quality Report** | Assemble `01_Research/`, `02_Content/`, `03_Designs/` (`01_Canva/`, `02_ChatGPT/`, `03_HTML_CSS/`), and `04_Final_Report/` (`output_summary.json`, `quality_report.json`). Never create fake placeholder images; mark tasks `partially_completed` if external assets are missing. |
| **FR-10** | **History, Brand Settings & Recovery** | Persist projects, tasks, content versions, and workflow events in SQLite. Provide searchable Project History, Brand Settings (name, logo, colors, fonts, default dimensions), and LangGraph checkpoint recovery after restarts/failures. |

---

## 3. Non-Functional Requirements

- **NFR-01 (Zero Mandatory Cost):** ₹0 mandatory software/API cost; no silent fallback to paid cloud APIs.
- **NFR-02 (Truthful UI):** Never show a workflow as `completed` merely because a browser tab opened or a prompt was generated.
- **NFR-03 (Hardware Awareness):** Must run on CPU-only 16 GB RAM machines by executing heavy AI stages sequentially (`qwen2.5:3b` + `faster-whisper small int8`).
- **NFR-04 (Security & Privacy):** Localhost-only binding by default; strict workspace path sandboxing (no path traversal); untrusted handling of web/LLM output; `.env` and browser profiles excluded from Git.
- **NFR-05 (Reliability):** Bounded retries, timeouts, atomic file import, short SQLite transactions, and resumable checkpoints.
- **NFR-06 (UI/UX):** Light theme (`#F7F9FC`, `#FFFFFF`, `#2563EB`), desktop-first responsive layout, accessible controls, SSE real-time progress with polling fallback.

---

## 4. User Journeys (7-Step Core Flow)

1. **Voice/Text Command:** User speaks or types a request on Dashboard / Voice Workspace.
2. **Transcription & Intent Confirmation:** `faster-whisper` transcribes; `A02` extracts structured task; user edits/confirms.
3. **Trend Research:** `A03` gathers public sources and ranks candidate topics; user reviews evidence.
4. **Content Studio & Approval:** `A04` + `A05` generate Master Brief, social posts, and design prompts; user edits and approves.
5. **Three-Tab Design Studio:** `A06` opens Canva and ChatGPT tabs (waiting for user) while `A07` renders the local HTML/CSS PNG.
6. **Asset Import & Validation:** User uploads downloaded Canva and ChatGPT images; `A08` validates all 3 designs with Pillow.
7. **Final Project & Export:** `A08` writes `output_summary.json` and `quality_report.json` and presents the completed project gallery.

---

## 5. V1 Scope vs. Out-of-Scope

### In Scope (V1)
- Local voice & text input, Ollama LLM, `faster-whisper` STT, LangGraph orchestration, SQLite + local filesystem, RSS/public web research, LinkedIn + Instagram copy, Canva + ChatGPT user-assisted workflows, automated HTML/CSS Playwright PNG renderer, Pillow validation, structured project export, light-theme Next.js dashboard.

### Out of Scope (V1)
- Auto-publishing to LinkedIn or Instagram.
- Unattended Canva template editing or unattended ChatGPT image generation.
- Bypassing login, CAPTCHA, paywalls, or rate limits.
- Local neural image generation (Stable Diffusion / Flux).
- Multi-user SaaS, auth/billing, cloud DB/storage, or PostgreSQL (deferred to P2).

---

## 6. Success Criteria, Constraints & Assumptions

- **Success Criteria:** All 12 mandatory E2E scenarios (`E2E-01`–`E2E-12`) and P0 Definition of Done gates pass with paid integrations disabled.
- **Constraints:** Hardware has 15.69 GB RAM and no CUDA GPU; external sites (Canva/ChatGPT/Google) may rate-limit or require manual login.
- **Assumptions:** User has internet access for public research and external tabs, and free-tier accounts for Canva/ChatGPT if they choose to use those optional paths.
