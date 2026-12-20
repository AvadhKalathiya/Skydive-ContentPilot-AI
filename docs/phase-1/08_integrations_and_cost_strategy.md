# Phase 1 — Integration & Zero-Cost Strategy

**Cost Target:** **₹0 mandatory software/API expenditure** for the V1 local-first MVP.  
**Core Rule:** No hidden paid API fallbacks. If a local model or free external website is unavailable, fail transparently and provide a documented manual fallback.

---

## 1. Integration Matrix

| Integration | Purpose | Local / External | Auth Required | Free-Tier / Operational Limits | Hardware / Runtime Requirements | Failure Handling | Alternative / Fallback |
|---|---|---|---|---|---|---|---|
| **Ollama** | Local LLM inference (`A02`, `A04`, `A05`) | Local (`127.0.0.1:11434`) | None | Unlimited local runs; bound by CPU speed & RAM | `qwen2.5:3b` (~2.5–3 GB RAM, CPU); `qwen2.5:1.5b` (~1.5 GB) | Detect offline/missing model; show setup guidance; **never call paid cloud LLM** | Switch to smaller cached model (`qwen2.5:1.5b`) or manual brief entry |
| **`faster-whisper`** | Local speech-to-text (`A01`) | Local (in-process) | None | Unlimited local runs; CPU latency ~2–5s for short clips | `small` `int8` (~1 GB RAM, CPU) | Catch decode/load errors; preserve audio if needed | **Built-in text command input** on Voice Workspace |
| **Public Web & RSS** | Trend research (`A03`) | External (HTTP/HTTPS) | None | Rate limits, `robots.txt`, layout changes, no official free Google Trends API | Internet connection, `httpx`, `feedparser`, Playwright | Per-source timeout; skip failing source; report `limited_evidence` | User-provided topic + manual source/notes entry |
| **Playwright** | Browser tab orchestration & local PNG rendering | Local Chromium process | None | Consumes ~200–500 MB RAM per context | Cached Chromium in `ms-playwright` + `playwright` Python pkg | Catch launch/timeout errors; isolate external failure from local render | User opens Canva/ChatGPT URLs manually in regular browser |
| **Canva** | User-assisted template design (Tab 1) | External (`canva.com`) | User's Canva Free account | Free-tier template/export limits; no Canva Autofill API | Browser tab only | Mark workflow `waiting_for_user` or `failed`; never block local design | Skip Canva or rely on local HTML/CSS PNG |
| **ChatGPT** | User-assisted AI image generation (Tab 2) | External (`chatgpt.com`) | User's ChatGPT Free account | Daily free-tier image generation caps & rate limits | Browser tab only | Mark workflow `waiting_for_user` or `failed`; never claim image created | Skip ChatGPT or rely on local HTML/CSS PNG |
| **Local HTML/CSS** | Automated brand graphic generation (`A07`) | Local | None | Deterministic templates (not free-form generative photography) | Playwright Chromium + Pillow | Preserve `design.html`/`style.css`; allow template tweak & retry | Edit HTML/CSS directly or use Canva |
| **SQLite** | Metadata, state, history, checkpoints | Local file (`contentpilot.db`) | None | Single-writer concurrency (sufficient for single-user V1) | Built into Python (`3.50.4`) + SQLAlchemy + Alembic | Short transactions, `WAL` mode, `busy_timeout=5000`, bounded retry | Restore from consistent `.backup()` snapshot |
| **Local Filesystem** | Workspaces, audio, images, exports | Local NVMe SSD | OS file permissions | Disk space (~65 GB free on `D:`) | `WORKSPACE_ROOT` (`./data/workspaces`) | Atomic temp-write → validate → move; prevent overwrites | Manual export/cleanup of old task folders |

---

## 2. Explicit Cost & Policy Guardrails

1. **Disabled by Default:** `ENABLE_CLOUD_LLM=false`, `ENABLE_PAID_SEARCH_API=false`, `ENABLE_PAID_IMAGE_API=false`, `ENABLE_CLOUD_STORAGE=false`.
2. **No Anti-Bot / Auth Bypass:** Never bypass CAPTCHAs, paywalls, or login walls on Google, Canva, or ChatGPT.
3. **Honest Cost Disclosure:** ₹0 applies strictly to software/API licensing. Hardware, electricity, internet, and user time are real operating costs.
4. **CI / Automated Testing:** Default test suite runs with `LLM_PROVIDER=mock` and `STT_PROVIDER=mock` so tests require zero network, zero paid keys, and minimal RAM.
