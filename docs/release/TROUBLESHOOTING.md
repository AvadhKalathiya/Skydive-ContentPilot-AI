# Troubleshooting Guide

- **Ollama Unavailable (`OLLAMA_BASE_URL` unreachable):**
  - Run `ollama serve` in a terminal and confirm `ollama list` shows `qwen2.5:3b` or `qwen2.5:1.5b`. The app will never silently call a paid cloud API.
- **High RAM Usage on 16 GB Machines:**
  - Close memory-heavy browser tabs before running Ollama, or switch `.env` to `OLLAMA_MODEL=qwen2.5:1.5b`.
- **Microphone Permission Denied:**
  - Allow microphone access in your browser site settings for `localhost:3000`, or use the built-in text command box.
- **Playwright Chromium Not Found:**
  - Run `.\backend\.venv\Scripts\python.exe -m playwright install chromium` or ensure Chrome/Chromium is installed.
- **Asset Import Rejected (`400 ASSET_VALIDATION_FAILED`):**
  - Ensure the file is a valid, non-empty PNG, JPEG, or WebP under `MAX_UPLOAD_MB` (20 MB).
- **Asset Overwrite Warning (`409 ASSET_EXISTS_CONFIRM_REQUIRED`):**
  - Pass `confirm_overwrite=true` when intentionally replacing an existing Canva/ChatGPT upload; the previous file is archived safely under `archive/`.
