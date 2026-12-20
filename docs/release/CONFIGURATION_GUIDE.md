# Configuration Guide — Skydive ContentPilot AI (v0.1.0-rc1)

Copy `.env.example` to `.env` in the repository root. Never commit `.env` to Git.

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | `development`, `test`, or `production` |
| `APP_HOST` / `APP_PORT` | `127.0.0.1` / `8000` | Backend bind address (keep `127.0.0.1` for local security) |
| `FRONTEND_ORIGIN` | `http://localhost:3000` | Allowed CORS origin for Next.js UI |
| `DATABASE_URL` | `sqlite:///./data/database/contentpilot.db` | SQLite database URL (relative to repo root) |
| `WORKSPACE_ROOT` | `./data/workspaces` | Sandboxed root for project and task folders |
| `TEMP_ROOT` / `BACKUP_ROOT` | `./data/temp` / `./data/backups` | Staging and backup directories |
| `LLM_PROVIDER` | `ollama` | `ollama` (live local) or `mock` (CI/offline tests) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Local Ollama API endpoint |
| `OLLAMA_MODEL` | `qwen2.5:3b` | Installed Ollama model (`qwen2.5:1.5b` for lower RAM) |
| `LLM_TEMPERATURE` / `LLM_TIMEOUT_SECONDS` | `0.3` / `120` | Inference temperature and timeout |
| `STT_PROVIDER` | `faster_whisper` | `faster_whisper` (local) or `mock` (CI tests) |
| `STT_MODEL_SIZE` | `small` | Whisper model (`tiny`, `base`, `small`) |
| `STT_DEVICE` / `STT_COMPUTE_TYPE` | `cpu` / `int8` | CPU-optimized quantization for `faster-whisper` |
| `PLAYWRIGHT_HEADLESS` | `true` | `false` for visible Canva/ChatGPT browser tabs |
| `BROWSER_PROFILE_DIR` | `./data/browser_profiles/private_local_profile` | Isolated Playwright profile (excluded from Git) |
| `MAX_UPLOAD_MB` | `20` | Maximum audio/image upload size |
| `ENABLE_COMFYUI` | `false` | Optional local ComfyUI adapter (`127.0.0.1:8188`) |
| `ENABLE_CLOUD_LLM` / `ENABLE_PAID_*` | `false` | Mandatory `false` for ₹0 local-first policy |
