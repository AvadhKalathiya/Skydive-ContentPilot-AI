# Installation & Local Model Setup

## 1. Prerequisites
- **OS:** Windows 11 (`AMD64`), 16 GB RAM recommended
- **Python:** 3.11+ (tested on Python 3.14.2)
- **Node.js:** 20+ LTS & npm
- **Ollama:** Installed locally (`ollama --version`)

## 2. Automated Installation
Run from the repository root:
```powershell
.\scripts\install.ps1
```
This script creates `.env` from `.env.example`, initializes `data/` directories, sets up `backend/.venv`, applies Alembic SQLite migrations, builds the Next.js frontend, and runs `scripts/doctor.py`.

## 3. Local AI Model Setup
### Ollama (Local LLM)
```powershell
ollama serve
ollama pull qwen2.5:3b    # Recommended default (~2.5-3.0 GB RAM on CPU)
# Or lightweight fallback:
ollama pull qwen2.5:1.5b  # ~1.5 GB RAM on CPU
```
Set `OLLAMA_MODEL=qwen2.5:3b` in `.env`.

### faster-whisper (Local Speech-to-Text)
`faster-whisper` (`small`, `cpu`, `int8`) downloads its ~480 MB model automatically on first transcription. To use text-only mode without downloading speech weights, simply type commands in the dashboard.

### Optional ComfyUI Setup
ComfyUI is **disabled by default** (`ENABLE_COMFYUI=false`) because CPU-only hosts without CUDA VRAM take 3–40+ minutes per image. If you have a CUDA GPU, run ComfyUI on `127.0.0.1:8188` and set `ENABLE_COMFYUI=true` in `.env`.

## 4. Dependency & Preflight Check
```powershell
.\backend\.venv\Scripts\python.exe scripts\doctor.py
```
Or inspect `GET http://127.0.0.1:8000/api/v1/system/preflight`.
