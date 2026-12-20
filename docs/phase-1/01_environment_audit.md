# Phase 1 — Development Environment Audit

**Project:** Skydive ContentPilot AI  
**Audit Date:** 2026-12-19  
**Audit Scope:** Read-only inspection of host hardware, OS, runtimes, installed tools, Python packages, and workspace state. No software was installed, upgraded, or modified.

---

## 1. Hardware Inspection

All hardware metrics below were collected using read-only PowerShell, Windows Registry, and Python standard-library/Win32 API queries.

| Component | Detected Value | Inspection Method |
|---|---|---|
| **Operating System** | Windows 11 (`Windows-11-10.0.26300-SP0`), `AMD64` | `python -c "import platform; print(platform.platform(), platform.machine())"` |
| **CPU Model** | `12th Gen Intel(R) Core(TM) i5-12500H` (~3110 MHz base) | `Get-ItemProperty "HKLM:\HARDWARE\DESCRIPTION\System\CentralProcessor\0"` |
| **CPU Logical Cores** | 16 logical processors | `python -c "import os; print(os.cpu_count())"` |
| **Total Physical RAM** | `15.69 GB` | Win32 `GlobalMemoryStatusEx` via `ctypes` |
| **Available Physical RAM** | `3.19 GB` (79% memory load at time of inspection) | Win32 `GlobalMemoryStatusEx` via `ctypes` |
| **GPU Model** | `Intel(R) Iris(R) Xe Graphics` (integrated GPU; no discrete NVIDIA GPU detected) | `HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}` |
| **GPU Driver Version** | `31.0.101.4255` | Windows Registry Display Class |
| **VRAM / CUDA** | Dedicated CUDA GPU: **None** (`nvidia-smi` not found; `torch.cuda.is_available() == False`; `torch 2.14.0+cpu`) | `nvidia-smi`, `python -c "import torch; print(torch.__version__, torch.cuda.is_available())"` |
| **Storage Hardware** | `NVMe` SSD (`EM280512GTTCB5-E`) | `reg query "HKLM\SYSTEM\CurrentControlSet\Services\disk\Enum"` |
| **Disk Space (Drive `D:`)** | `69,921,636,352` bytes free (~65.12 GB free) out of `135,317,680,128` bytes (~126.02 GB total) | `shutil.disk_usage('D:\\')` |
| **Disk Space (Drive `C:`)** | `74,411,765,760` bytes free (~69.30 GB free) out of `299,586,883,584` bytes (~279.00 GB total) | `shutil.disk_usage('C:\\')` |
| **Network Connectivity** | Not verifiable from inside the execution sandbox (outbound DNS/HTTP blocked: `socket.gaierror: [Errno 11001] getaddrinfo failed`) | `urllib.request.urlopen('https://ollama.com', timeout=5)` |

> [!NOTE]
> `Get-CimInstance` returned `Access to a CIM resource was not available to the client` inside the execution sandbox. All hardware details were instead verified via Windows Registry, `ctypes` Win32 APIs, and Python `platform`/`shutil`/`os` modules.

---

## 2. Core Runtimes & Installed Software Inspection

| Tool / Software | Status | Detected Version / Path | Notes |
|---|---|---|---|
| **Python** | Installed | `Python 3.14.2` at `C:\Program Files\Python314\python.exe` | Newer than `>=3.11` baseline; verify wheel compatibility for `faster-whisper` / `ctranslate2` on Python 3.14 |
| **Node.js** | Installed | `v22.19.0` at `C:\Program Files\nodejs\node.exe` | LTS-compatible for Next.js |
| **npm** | Installed | `10.9.3` at `C:\Program Files\nodejs\npm.ps1` | Ready for frontend package management |
| **Git** | Installed | `git version 2.50.1.windows.1` at `C:\Program Files\Git\cmd\git.exe` | Ready |
| **VS Code** | Installed | `1.32.3` (`a3db5be9b5c6ba46bb7555ec5d60178ecc2eaae4`) at `C:\Program Files (x86)\Microsoft VS Code\bin\code.cmd` | Ready |
| **Antigravity IDE** | Installed | `C:\Users\Avadh\AppData\Local\Programs\Antigravity\Antigravity.exe` | Not on `PATH`, executable present |
| **Ollama** | Installed (daemon stopped) | Client `0.40.24` at `C:\Users\Avadh\AppData\Local\Programs\Ollama\ollama.exe` | Local model cached: `qwen2.5:1.5b`; service was not running during audit (`could not connect to a running Ollama instance`) |
| **Docker Desktop** | Installed | `Docker version 29.6.2, build dfc4efb` at `C:\Program Files\Docker\Docker\resources\bin\docker.exe` | Config file read blocked in sandbox (`Access is denied` on `.docker\config.json`); not required for V1 |
| **PostgreSQL (`psql`)** | **Not Installed** | `NOT FOUND` on PATH | Not required for V1 (SQLite is baseline); Python drivers `psycopg 3.3.10` and `psycopg2 2.9.12` are installed in global pip |
| **SQLite** | Installed (via Python) | `SQLite 3.50.4` via Python `sqlite3` module (`sqlite3.exe` CLI not on PATH) | Fully usable via Python / SQLAlchemy |
| **FFmpeg** | **Not on PATH** | `NOT FOUND` on PATH | Playwright-bundled `ffmpeg-1011` and `ffmpeg-1013` exist in `C:\Users\Avadh\AppData\Local\ms-playwright\`, but system `ffmpeg` is missing |
| **Playwright** | **Not in Python/Global PATH** | `playwright` CLI and Python package not installed globally | Browser binaries (`chromium-1208`, `chromium-1243`, `chromium-1248`, `chromium_headless_shell-*`) are already cached in `C:\Users\Avadh\AppData\Local\ms-playwright\` |
| **Google Chrome** | Installed | `159.0.8154.108` at `C:\Program Files\Google\Chrome\Application\chrome.exe` | Present (also `msedge.exe` present) |

---

## 3. Existing Virtual Environments & Python Packages

### Virtual Environments
- **Workspace (`d:\MY PROJECTS\Skydive ContentPilot AI`):** Contains only the 13 specification `.md` files. No `.venv`, `venv`, `node_modules`, or `.git` directory exists yet.
- **User Home (`C:\Users\Avadh`):** Neither `.conda` nor `.virtualenvs` exists.

### Relevant Global Python Packages (`python -m pip list`)
Already installed globally in Python 3.14.2:
- **Web & Validation:** `fastapi 0.109.0`, `uvicorn 0.27.0`, `pydantic 2.12.5`, `pydantic-settings 2.16.2`, `httpx 0.27.0`, `python-multipart 0.0.6`
- **Database:** `SQLAlchemy 2.0.54`, `alembic 1.13.1`
- **AI / Orchestration:** `langgraph 1.3.4`, `langgraph-checkpoint 4.4.1`, `langchain 1.7.0`, `langchain-core 1.9.5`, `torch 2.14.0+cpu`, `transformers 5.17.0`, `onnxruntime 1.30.0`, `accelerate 1.15.0`
- **Image & Scraping:** `pillow 12.2.0`, `beautifulsoup4 4.15.0`, `lxml 6.1.1`, `html5lib 1.1`
- **Testing:** `pytest 9.2.0`, `pytest-asyncio 1.4.1`

### Missing Python / System Dependencies for V1
1. **`faster-whisper` (and `ctranslate2`)** — Not installed in global Python. Also note **Python 3.14.2** compatibility risk: `ctranslate2` wheels may not yet publish prebuilt binaries for Python 3.14 on Windows; a Python 3.11 or 3.12 `.venv` may be required if wheel builds fail.
2. **`playwright` Python package** — Not installed in global Python (though Chromium binaries are already cached in `AppData\Local\ms-playwright`).
3. **`ffmpeg` (system PATH)** — Not on PATH; useful for browser audio (`webm`/`ogg`) conversion if `faster-whisper` / `PyAV` cannot decode directly.
4. **Feed parser (`feedparser`)** — Not installed in global Python; needed for RSS/Atom research feeds.
5. **Project-isolated `.venv` & `frontend/node_modules`** — Not yet created (expected in Phase 2).

---

## 4. Hardware Limitations & Recommendations

1. **RAM Bottleneck (15.69 GB Total, ~3.19 GB Available at Audit):**
   - With OS, IDE, browser, and Next.js + FastAPI running, free RAM is tight. Running a 7B–8B LLM (`~4.5–6 GB` RAM) alongside `faster-whisper` and Playwright Chromium (`~500 MB–1.5 GB`) simultaneously can cause paging or OOM.
   - **Recommendation:** Run heavy AI stages **sequentially** (never load `faster-whisper` and a large Ollama model simultaneously in memory; unload/keep `OLLAMA_KEEP_ALIVE` short or use a 1.5B–3B quantized model). Close background memory-heavy apps during local AI runs.
2. **No Discrete GPU / No CUDA (`Intel Iris Xe` only):**
   - All LLM inference (`Ollama`) and speech recognition (`faster-whisper`) will execute on **CPU** (`i5-12500H`, 16 logical cores).
   - **Recommendation:** Configure `WHISPER_DEVICE=cpu` and `WHISPER_COMPUTE_TYPE=int8`, and select compact Q4_K_M quantized Ollama models (`qwen2.5:1.5b`, `qwen2.5:3b`, or `llama3.2:3b`).
3. **Python 3.14.2 Compatibility:**
   - **Recommendation:** During Phase 2 setup, verify `faster-whisper` and `langgraph` installation inside a dedicated project `.venv`. If `ctranslate2` lacks a Python 3.14 wheel on Windows, install Python 3.12 alongside 3.14 for the backend `.venv`.
4. **Disk Space (~65 GB free on `D:`, ~69 GB free on `C:`):**
   - Sufficient for V1 codebase, SQLite DB, Playwright Chromium (~400 MB), `faster-whisper` (`small` ~500 MB), and 1–2 small/medium Ollama models (1–4 GB total). Monitor `C:\Users\Avadh\.ollama\models` usage if pulling multiple models.
