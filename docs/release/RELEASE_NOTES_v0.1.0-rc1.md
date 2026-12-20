# Release Notes — Skydive ContentPilot AI v0.1.0-rc1

**Release Date:** 2026-12-19  
**Package:** `dist/Skydive-ContentPilot-AI-v0.1.0-rc1-local.zip`

## What's Included in v0.1.0-rc1
- **Voice-First Light-Theme Dashboard:** Next.js 15 + TypeScript + Tailwind CSS UI with microphone recording (`MediaRecorder`), text fallback, intent confirmation, research viewer, editable Content Studio, 3-card Design Studio, Asset Manager, History, and Brand Settings.
- **Multi-Agent Engine (`A01`–`A08`):** LangGraph orchestration + FastAPI services for Voice (`faster-whisper`), Intent (`Ollama`), Public Trend Research (`RSS`/Atom + `robots.txt` + prompt-injection sanitization), Content Generation (separating `verified_facts` from `ai_interpretation`), Design Prompts, Workflow Controller, Local HTML/CSS PNG Renderer (Playwright + Pillow), and Output Manager (`00_Input/`–`04_Final_Report/`).
- **Zero-Cost & Security Guardrails:** ₹0 mandatory API cost, no silent paid fallback, workspace path-traversal protection, `409` asset overwrite confirmation with archiving, and online SQLite backup/restore scripts.

## Known Limitations
1. **CPU-Only Hosts:** Local diffusion via ComfyUI is disabled by default (`ENABLE_COMFYUI=false`).
2. **User-Assisted External Workflows:** Canva and ChatGPT require manual user login, editing/generation, download, and import.
3. **CI / Sandbox Test Scope:** Automated CI tests use `LLM_PROVIDER=mock` and `STT_PROVIDER=mock` when Ollama is stopped or network is isolated; live Ollama, live `faster-whisper`, and live `canva.com`/`chatgpt.com` sessions require manual runtime verification on the user's host.
4. **Deferred to P2:** `WorkflowRunnerService` executes HTTP APIs imperatively alongside the `MemorySaver`-backed LangGraph `StateGraph`; SSE `/events` returns a snapshot with `/events/list` polling fallback; Linux/macOS `.sh` scripts not yet included.
