# Skydive ContentPilot AI — Release Report & Checklist (v0.1.0)

## 1. Desktop Packaging Strategy Evaluation
- **Evaluated Options:** Electron, Tauri, and Local Launcher + Clean Release Bundle.
- **Decision:** **Local Launcher Scripts (`scripts/install.ps1`, `scripts/start.ps1`, `scripts/doctor.py`) + Clean Portable Release Zip (`dist/Skydive-ContentPilot-AI-v0.1.0-local.zip`)**.
- **Rationale:** Wrapping Next.js + Python 3.14 + `faster-whisper` + Playwright Chromium inside Electron or Tauri adds 300–600 MB+ installer bloat, extra RAM overhead on a 15.69 GB host, and complex multi-runtime process supervision without changing core functionality. Tauri remains a clean P2 option if a signed `.msi`/tray wrapper is desired later.

## 2. Known Limitations
1. **CPU-Only Hardware (i5-12500H, 15.69 GB RAM, no CUDA GPU):**
   - Local LLM (`qwen2.5:3b`) and `faster-whisper` (`small int8`) run sequentially on CPU.
   - Local diffusion via ComfyUI is disabled by default (`ENABLE_COMFYUI=false`) due to prohibitive CPU render times.
2. **User-Assisted External Workflows:** Canva and ChatGPT require manual user login, generation/editing, download, and import in V1.
3. **CI / Sandbox Mocked Providers:** Automated test suites use `LLM_PROVIDER=mock` and `STT_PROVIDER=mock` when Ollama is stopped or network is restricted; live Playwright Chromium rendering, Pillow validation, and SQLite persistence run against the real engines.

## 3. Release Verification Checklist
- [x] **Preflight & Startup Checks:** `scripts/doctor.py` and `GET /api/v1/system/preflight` implemented and verified.
- [x] **Secrets Excluded:** `.gitignore` and `scripts/package_release.py` exclude `.env`, `*.db`, `data/`, `browser_profiles/`, `.venv/`, and `node_modules/`.
- [x] **Backend Unit, Agent, Integration, Security & Recovery Tests:** **30 passed** (`pytest tests -v`).
- [x] **Frontend Component Tests:** **4 passed** (`npm test`).
- [x] **Frontend Production Build:** **Passed** (`npm run build`, 12 routes).
- [x] **Playwright Browser E2E:** **4 passed** (`npx playwright test --reporter=list`).
- [x] **Backup & Restore:** Verified online SQLite `.backup()` + `PRAGMA integrity_check;`.
- [x] **Release Package:** `dist/Skydive-ContentPilot-AI-v0.1.0-local.zip` built and verified secret-free.
