# Creative Subsystem — ComfyUI Hardware Evaluation & Integration Guide

**Target Hardware (Audited):**
- **CPU:** `12th Gen Intel(R) Core(TM) i5-12500H` (16 logical cores)
- **RAM:** `15.69 GB` total (`3.19 GB` free under typical desktop load)
- **GPU / VRAM:** `Intel(R) Iris(R) Xe Graphics` (**0 GB dedicated NVIDIA VRAM**, `CUDA: False`, `torch 2.14.0+cpu`)
- **Storage:** NVMe SSD (`~65.12 GB` free on `D:`, `~69.30 GB` free on `C:`)

---

## 1. Compatibility Verdict

**Can this computer realistically run ComfyUI?**  
- **Technically:** Yes, ComfyUI can start in `--cpu` mode.
- **Practically for interactive V1 use:** **No — not recommended as a primary path.** Without a CUDA GPU, diffusion inference runs on CPU (`--cpu`), which is orders of magnitude slower and competes heavily for the 15.69 GB shared system RAM.

| Model Family | Disk Storage | Min VRAM (GPU) | CPU-Mode RAM (This Machine) | Est. Time per 1080×1080 Image (CPU) | Practicality |
|---|---|---|---|---|---|
| **SD 1.5 (`v1-5-pruned-emaonly`)** | ~4.3 GB | 4 GB VRAM | ~6–8 GB RAM | ~3–8 minutes | Marginal (slow; poor text rendering) |
| **SDXL 1.0** | ~6.9 GB | 8 GB VRAM | ~12–16 GB RAM | ~15–40+ minutes | Not practical (high OOM/swap risk) |
| **Flux.1 Dev / Schnell** | ~12–24 GB | 12–16 GB VRAM | >24 GB RAM | Fails / OOM | Not compatible |

---

## 2. Modular Integration Strategy

1. **Optional by Default (`ENABLE_COMFYUI=false`):** The application operates completely without ComfyUI using **Local HTML/CSS + Playwright + Pillow** (automated, <2s) and **Canva / ChatGPT** (user-assisted).
2. **No Paid Fallback & No Fake Images:** If ComfyUI is enabled (`ENABLE_COMFYUI=true`) but unreachable at `COMFYUI_BASE_URL` (`http://127.0.0.1:8188`), the service raises `ComfyUIUnavailableError` with setup guidance.
3. **Optional Setup (For GPU-Equipped Machines or CPU Experimentation):**
   1. Install ComfyUI in a separate folder outside this repo.
   2. Download a compact checkpoint (e.g., SD 1.5) into `ComfyUI/models/checkpoints/`.
   3. Start ComfyUI (`python main.py --listen 127.0.0.1 --port 8188`, adding `--cpu` if no NVIDIA GPU).
   4. Set `ENABLE_COMFYUI=true` and `COMFYUI_MODEL=<checkpoint_filename>` in `.env`.
