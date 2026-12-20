# Phase 12 — Live Host Acceptance Testing Report

**Product:** Skydive ContentPilot AI (`v0.1.0-rc1`)  
**Test Date:** 2026-12-19  
**Host OS:** Windows 11 (`Windows-11-10.0.26300-SP0`, `AMD64`)

---

## 1. Environment Verification (`PASSED` with Warnings)

| Component | Detected Value | Status |
|---|---|---|
| **CPU** | `12th Gen Intel(R) Core(TM) i5-12500H` (16 logical cores) | `PASSED` |
| **RAM** | `15.69 GB` total (`2.68 GB` free / `82%` load at audit) | `PASSED` (Tight headroom) |
| **GPU / VRAM** | `Intel(R) Iris(R) Xe Graphics` (0 GB CUDA VRAM, `torch 2.14.0+cpu`) | `PASSED` (CPU-only mode) |
| **Disk Space** | `64.25 GB` free on `D:` (NVMe SSD) | `PASSED` |
| **Python / Node.js** | Python `3.14.2` (`backend/.venv`), Node.js `v22.19.0`, npm `10.9.3` | `PASSED` |
| **`faster-whisper`** | Installed (`1.2.1` + `ctranslate2 4.9.4`); HuggingFace Whisper weights not pre-cached | `PASSED` (Pkg) / `BLOCKED` (Model download) |
| **Playwright Chromium** | Installed (`1.66.1`); cached Chromium (`chromium-1248`) | `PASSED` |
| **Ollama Service** | Installed (`0.40.24`), `qwen2.5:1.5b` manifest cached; daemon not running on `127.0.0.1:11434` | `BLOCKED` (In sandbox) |

---

## 2. Live Service & Workflow Acceptance Matrix

> [!IMPORTANT]
> Mock provider results (`LLM_PROVIDER=mock`, `STT_PROVIDER=mock`) from earlier CI phases are **not** counted as live integration passes here.

| Area / Stage | Status | Observed Evidence & Notes |
|---|---|---|
| **1. Environment & Preflight (`doctor.py`)** | `PASSED` | `status: ready` for workspace, SQLite, `faster-whisper`, Playwright, ComfyUI (`disabled`), and zero-cost policy (`paid_apis_enabled: false`). |
| **2. Live Ollama Inference (`qwen2.5:3b` / `1.5b`)** | `BLOCKED` | `ollama serve` started in sandbox could not accept TCP connections on `127.0.0.1:11434` (`httpcore.ConnectError: All connection attempts failed`). Failure handling (`OllamaUnavailableError` + zero paid API fallback) **PASSED**. |
| **3. Live `faster-whisper` Transcription** | `BLOCKED` | `faster-whisper 1.2.1` is installed, but Whisper model weights are not cached in `C:\Users\Avadh\.cache\huggingface\hub` and outbound network to HuggingFace is blocked by the sandbox. Text fallback **PASSED**. |
| **4. Real Microphone Hardware Recording** | `NOT_TESTED` | No interactive user microphone audio was recorded inside the headless sandbox (previously verified only with Chromium fake media stream). |
| **5. Live Public RSS Research (`A03`)** | `BLOCKED` | Outbound DNS/HTTPS requests to public RSS feeds are blocked inside the execution sandbox (`socket.gaierror: [Errno 11001]`). |
| **6. Live Canva & ChatGPT Browser Sessions** | `NOT_TESTED` | Live `canva.com` and `chatgpt.com` login/generation require interactive user browser sessions outside the sandbox. |
| **7. Local HTML/CSS Design & Playwright Render (`A07`)** | `PASSED` | Executed live non-mock `run_a07_html_css` on host: rendered `1080×1080` PNG in `3.09s`, validated with Pillow, generated `360×360` preview thumbnail. |
| **8. Asset Import, Pillow Validation & Output Manager (`A08`)** | `PASSED` | Executed live `AssetService` + `OutputManager.export_task_package` in `0.190s`: `status: completed`, `15` files verified across `00_Input`–`04_Final_Report`, `quality_report.json` & `export_manifest.json` valid. |
| **9. SQLite Persistence & Backup/Restore** | `PASSED` | Live SQLite `WAL` + `PRAGMA foreign_keys=ON` persistence and `.backup()` / `restore.py` (`PRAGMA integrity_check; = ok`) verified. |

---

## 3. Performance Measurements (Actual Host)
- **Intent Extraction (Ollama Unavailable Fallback):** `21.880s` (two TCP connectex attempts before heuristic fallback; note: checking `/api/tags` with a 2s timeout before `/api/generate` would reduce this delay).
- **A07 Playwright `1080×1080` Render + Pillow + Thumbnail:** `3.09s`
- **OutputManager Full Export & SHA-256 Manifest (15 files):** `0.190s`
- **Python Process Memory (RSS):** `80.2 MB` → `96.7 MB` (`+16.5 MB` delta)
- **Host RAM Headroom:** `2.68 GB` free of `15.69 GB` (`82%` load) — confirms sequential execution + `qwen2.5:1.5b`/`3b` is essential.

---

## 4. Final Release Recommendation

**Status:** **NOT YET PRODUCTION-READY FOR LIVE HOST USE — PENDING USER'S MANUAL LIVE-SERVICE SMOKE TEST.**

Automated local engines (FastAPI, SQLite, Playwright Chromium HTML/CSS rendering, Pillow validation, Output Manager, and zero-paid-API guards) **PASSED** on this host. However, **Live Ollama inference**, **Live `faster-whisper` audio transcription**, **Live public RSS research**, and **Live Canva/ChatGPT user-assisted workflows** were **BLOCKED / NOT_TESTED** inside the network-isolated execution sandbox.

### Required User Actions on Host (Outside Sandbox) to Complete Acceptance
1. Open a Windows terminal, start Ollama (`ollama serve`), and pull `qwen2.5:3b` (or use cached `qwen2.5:1.5b`).
2. Run `.\scripts\start.ps1` and open `http://127.0.0.1:3000/dashboard`.
3. Record one real microphone voice command (downloads `faster-whisper` `small` weights ~480 MB on first run), confirm intent, run live research, approve content, complete Canva + ChatGPT imports, and verify the final exported folder.
