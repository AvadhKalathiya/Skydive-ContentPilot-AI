# System Requirements — Skydive ContentPilot AI (v0.1.0-rc1)

## Hardware Requirements
- **CPU:** Multi-core x86_64 processor (tested on 12th Gen Intel Core i5-12500H, 16 logical cores)
- **RAM:** 16 GB minimum recommended for local LLM + `faster-whisper` + browser rendering (run heavy stages sequentially)
- **GPU:** Optional. CPU-only execution is supported for Ollama (`qwen2.5:1.5b`/`3b`), `faster-whisper` (`small`, `int8`), and Playwright HTML/CSS rendering. An NVIDIA CUDA GPU (8+ GB VRAM) is required only if enabling optional ComfyUI diffusion.
- **Storage:** At least 10 GB free SSD space (for Python/Node dependencies, Chromium, `faster-whisper`, and 1–2 quantized Ollama models)

## Software Prerequisites
- **Operating System:** Windows 11 (`AMD64`)
- **Python:** 3.11+ (verified on Python 3.14.2)
- **Node.js & npm:** Node.js 20+ LTS (verified on `v22.19.0`, `npm 10.9.3`)
- **Ollama:** Installed locally (`0.40.24`+) with `qwen2.5:3b` or `qwen2.5:1.5b` pulled
- **Browser:** Chromium (via Playwright) or Google Chrome
