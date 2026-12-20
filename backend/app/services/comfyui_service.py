import asyncio
from pathlib import Path
from uuid import uuid4

import httpx
from PIL import Image

from app.core.config import Settings


class ComfyUIUnavailableError(RuntimeError):
    """Raised when optional local ComfyUI is disabled or unreachable. Never falls back to paid APIs."""


class ComfyUIService:
    """Optional modular local image-generation adapter for ComfyUI."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def get_status(self) -> dict:
        if not self.settings.ENABLE_COMFYUI:
            return {
                "enabled": False,
                "available": False,
                "base_url": self.settings.COMFYUI_BASE_URL,
                "reason": "ComfyUI is disabled (ENABLE_COMFYUI=false). Local HTML/CSS rendering remains active.",
            }
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"{self.settings.COMFYUI_BASE_URL.rstrip('/')}/system_stats")
                ok = resp.status_code == 200
                return {
                    "enabled": True,
                    "available": ok,
                    "base_url": self.settings.COMFYUI_BASE_URL,
                    "reason": "Ready" if ok else f"Unexpected status {resp.status_code}",
                }
        except Exception as exc:
            return {
                "enabled": True,
                "available": False,
                "base_url": self.settings.COMFYUI_BASE_URL,
                "reason": f"ComfyUI unreachable at {self.settings.COMFYUI_BASE_URL}: {exc}",
            }

    async def generate_image(
        self,
        prompt: str,
        width: int,
        height: int,
        output_path: Path,
    ) -> dict:
        if not self.settings.ENABLE_COMFYUI:
            raise ComfyUIUnavailableError(
                "Local ComfyUI image generation is disabled (ENABLE_COMFYUI=false). "
                "Use the HTML/CSS Design Agent or user-assisted ChatGPT/Canva workflows. No paid API was called."
            )

        base = self.settings.COMFYUI_BASE_URL.rstrip("/")
        workflow = {
            "3": {
                "class_type": "KSampler",
                "inputs": {
                    "seed": 42,
                    "steps": 20,
                    "cfg": 7.5,
                    "sampler_name": "euler",
                    "scheduler": "normal",
                    "denoise": 1.0,
                    "model": ["4", 0],
                    "positive": ["6", 0],
                    "negative": ["7", 0],
                    "latent_image": ["5", 0],
                },
            },
            "4": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": self.settings.COMFYUI_MODEL}},
            "5": {"class_type": "EmptyLatentImage", "inputs": {"width": width, "height": height, "batch_size": 1}},
            "6": {"class_type": "CLIPTextEncode", "inputs": {"text": prompt, "clip": ["4", 1]}},
            "7": {"class_type": "CLIPTextEncode", "inputs": {"text": "blurry, watermark, low quality", "clip": ["4", 1]}},
            "8": {"class_type": "VAEDecode", "inputs": {"samples": ["3", 0], "vae": ["4", 2]}},
            "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": f"contentpilot_{uuid4().hex[:8]}", "images": ["8", 0]}},
        }

        try:
            async with httpx.AsyncClient(timeout=float(self.settings.COMFYUI_TIMEOUT_SECONDS)) as client:
                res = await client.post(f"{base}/prompt", json={"prompt": workflow})
                res.raise_for_status()
                prompt_id = res.json()["prompt_id"]

                image_info = None
                for _ in range(60):
                    hist = await client.get(f"{base}/history/{prompt_id}")
                    if hist.status_code == 200:
                        data = hist.json()
                        if prompt_id in data:
                            outputs = data[prompt_id].get("outputs", {})
                            for node_out in outputs.values():
                                imgs = node_out.get("images") or []
                                if imgs:
                                    image_info = imgs[0]
                                    break
                    if image_info:
                        break
                    await asyncio.sleep(1.0)

                if not image_info:
                    raise ComfyUIUnavailableError("ComfyUI timed out before returning an output image.")

                img_resp = await client.get(
                    f"{base}/view",
                    params={
                        "filename": image_info["filename"],
                        "subfolder": image_info.get("subfolder", ""),
                        "type": image_info.get("type", "output"),
                    },
                )
                img_resp.raise_for_status()
                output_path.parent.mkdir(parents=True, exist_ok=True)
                output_path.write_bytes(img_resp.content)
        except ComfyUIUnavailableError:
            raise
        except Exception as exc:
            raise ComfyUIUnavailableError(
                f"ComfyUI at {base} failed or is unreachable ({exc}). No paid API or fake image was used."
            ) from exc

        with Image.open(output_path) as img:
            img.verify()
        with Image.open(output_path) as img:
            actual_w, actual_h = img.size

        return {"path": str(output_path), "width": actual_w, "height": actual_h}
