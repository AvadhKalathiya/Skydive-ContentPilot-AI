# Phase 1 — Local AI Model Compatibility Analysis

**Project:** Skydive ContentPilot AI  
**Target Hardware:** `12th Gen Intel Core i5-12500H` (16 logical cores), `15.69 GB` Total RAM (`3.19 GB` free under current desktop load), `Intel Iris Xe Graphics` (no NVIDIA/CUDA GPU), NVMe SSD.

---

## 1. Local LLM Compatibility (Ollama)

### Runtime Status
- **Ollama CLI:** Installed (`0.40.24`), currently stopped.
- **Pre-cached Model:** `qwen2.5:1.5b` is already present in `C:\Users\Avadh\.ollama\models\manifests\registry.ollama.ai\library\qwen2.5\1.5b`.
- **Execution Mode:** **CPU-only** (`AVX2` on i5-12500H). No CUDA acceleration is available.

### Model Tier Evaluation (for 15.69 GB System RAM, CPU-Only)

| Tier | Example Models | Quantization | Est. RAM Usage (incl. KV cache) | Expected CPU Performance | Practicality on This Machine |
|---|---|---|---|---|---|
| **Small (1.5B–3B)** | `qwen2.5:1.5b` (already cached), `qwen2.5:3b`, `llama3.2:3b` | `Q4_K_M` | ~1.5 GB – 3.0 GB | Fast (~15–35 tok/s on i5-12500H); 5–15s per structured JSON call | **Highly Practical (Recommended for V1)** |
| **Medium (7B–8B)** | `qwen2.5:7b`, `llama3.1:8b`, `gemma2:9b` | `Q4_K_M` | ~5.0 GB – 7.5 GB | Moderate-Slow (~5–12 tok/s); 30–90s per long content brief; risks swap/paging if IDE + Chrome + Next.js are open | **Usable Only with Free RAM >= 8 GB** (close heavy apps first) |
| **Large (14B+)** | `qwen2.5:14b`, `llama3:70b` | `Q4_K_M` | ~10 GB – 40+ GB | Very slow (<2 tok/s) or fails to load / heavy SSD swapping | **Not Realistic** on 16 GB RAM without discrete VRAM |

### LLM Recommendations & Constraints
- **Primary Development & Default Model:** `qwen2.5:3b` (or already-installed `qwen2.5:1.5b` for fast smoke tests). `qwen2.5:3b` offers strong JSON/schema adherence for Pydantic-validated outputs (A02 Intent, A04 Content, A05 Design Prompts) while staying within ~2.5–3.0 GB RAM.
- **Higher-Quality Optional Model:** `qwen2.5:7b` (`Q4_K_M`) when the user wants richer LinkedIn/Instagram copywriting and has closed background memory-heavy applications.
- **Context Window:** Keep `num_ctx` bounded (e.g., `4096` tokens) to prevent KV-cache RAM spikes.
- **Sequential Execution:** Run A02 → A03 → A04 → A05 sequentially. Do not run concurrent Ollama requests.

---

## 2. Speech Recognition Compatibility (`faster-whisper`)

- **Execution Mode:** **CPU-only** (`device="cpu"`, `compute_type="int8"`). CUDA/cuDNN is unavailable.
- **Installed Status:** `faster-whisper` is not yet installed in Python. Note Python 3.14.2 wheel availability for `ctranslate2` must be verified in Phase 2 (fallback: Python 3.12 `.venv`).

| Model Size | Disk Size | Est. RAM (`int8` CPU) | Speed (i5-12500H CPU) | Suitability |
|---|---|---|---|---|
| `tiny` / `tiny.en` | ~75 MB | ~250–400 MB | <1s for 15s audio | Good for ultra-fast testing; lower accuracy on accented/domain terms |
| `base` / `base.en` | ~145 MB | ~350–500 MB | ~1–2s for 15s audio | **Good lightweight fallback** |
| **`small` / `small.en`** | ~480 MB | **~700 MB – 1.0 GB** | **~2–5s for 15s audio** | **Recommended V1 Default** — best accuracy/RAM balance on CPU |
| `medium` | ~1.5 GB | ~2.0 – 2.5 GB | ~10–20s for 15s audio | Slow on CPU; unnecessary for short voice commands |
| `large-v3` | ~3.0 GB | ~4.0+ GB | >30s on CPU | Not practical on CPU for interactive voice UX |

### Audio Processing Limitations
- Short voice commands (5–30 seconds) transcribe comfortably on CPU with `small` + `int8`.
- **Memory Co-residency:** Unload or lazy-load `faster-whisper` after transcription, or keep `WHISPER_MODEL=small` (`~1 GB`) so it does not compete with a 7B Ollama model.
- **Browser Audio Format:** Browser `MediaRecorder` typically produces `audio/webm` (Opus). `faster-whisper` uses `PyAV` (`av`) internally, which handles most `webm` streams, but having `ffmpeg` available (or Playwright's bundled `ffmpeg`) is recommended as a reliable fallback.

---

## 3. Image & Design Generation Compatibility

### Local Image Generation (Stable Diffusion / Flux)
- **Hardware Reality:** No NVIDIA GPU, `0 GB` dedicated VRAM, `15.69 GB` shared system RAM (`3.19 GB` currently available).
- **Feasibility:** Running Stable Diffusion XL or Flux locally on CPU/Iris Xe would take **10–40+ minutes per image** or fail with out-of-memory errors. Even SD 1.5 on CPU takes several minutes per image and produces lower text-rendering quality for social media graphics.
- **Verdict:** **Local neural image generation is NOT realistic on this hardware.**

### Comparison with Planned V1 Workflows

| Approach | Hardware Load | Cost | Quality & Reliability | V1 Role |
|---|---|---|---|---|
| **Local Diffusion (SD/Flux)** | Prohibitive (CPU-only, 16 GB RAM) | ₹0 | Unacceptably slow / OOM | **Rejected for V1** |
| **ChatGPT Image Workflow (User-Assisted)** | Negligible (browser tab only) | ₹0 (free tier limits apply) | High-quality AI imagery; human-reviewed | **Approved V1 Path 2** |
| **Canva Workflow (User-Assisted)** | Low-Medium (browser tab) | ₹0 (free tier limits apply) | Professional templates; human-edited | **Approved V1 Path 1** |
| **Local HTML/CSS + Playwright** | Low (~200–400 MB RAM for headless Chromium, <2s render) | ₹0 (100% local) | Deterministic, crisp typography, brand-accurate, 1080×1080 PNG | **Approved V1 Path 3 (Automated)** |

---

## 4. Recommended V1 Model & Tool Configuration

| Capability | Recommended Model / Tool | Hardware Requirement | Cost | Reason |
|---|---|---|---|---|
| **Local LLM (Default)** | Ollama + `qwen2.5:3b` (`Q4_K_M`) | ~2.5–3.0 GB RAM, CPU | ₹0 | Best balance of structured JSON reliability, speed (~15–30 tok/s on i5-12500H), and low memory footprint |
| **Local LLM (Ultra-light)** | Ollama + `qwen2.5:1.5b` (already cached) | ~1.5 GB RAM, CPU | ₹0 | Already downloaded; ideal for CI/smoke tests and low-RAM multitasking |
| **Local LLM (Quality Opt-in)** | Ollama + `qwen2.5:7b` (`Q4_K_M`) | ~5.5–7.0 GB free RAM, CPU | ₹0 | Higher copywriting quality when background apps are closed |
| **Speech-to-Text** | `faster-whisper` (`small`, `cpu`, `int8`) | ~1.0 GB RAM, CPU | ₹0 | Accurate English/Indian-accent recognition in 2–5s for short voice commands |
| **AI Image Generation** | User-assisted ChatGPT (`chatgpt.com`) | Browser tab only | ₹0 (free tier limits) | Offloads heavy diffusion compute; no local GPU required |
| **Template Design** | User-assisted Canva (`canva.com`) | Browser tab only | ₹0 (free tier limits) | Professional templates with human control |
| **Automated Local Graphic** | Local HTML/CSS + Playwright + Pillow | ~300 MB RAM, <2s render | ₹0 | 100% local, deterministic, zero-cost automated fallback & deliverable |
