"""Lazy-loaded Stable Diffusion Turbo image generator."""
from __future__ import annotations

import os
import threading
from typing import Optional

import torch
from diffusers import AutoPipelineForText2Image
from PIL import Image

MODEL_ID = os.getenv("MODEL_ID", "stabilityai/sd-turbo")
_pipeline = None
_pipeline_lock = threading.Lock()


def _get_pipeline():
    global _pipeline
    if _pipeline is not None:
        return _pipeline

    with _pipeline_lock:
        if _pipeline is not None:
            return _pipeline

        use_cuda = torch.cuda.is_available()
        dtype = torch.float16 if use_cuda else torch.float32
        kwargs = {"torch_dtype": dtype}
        if use_cuda:
            kwargs["variant"] = "fp16"

        _pipeline = AutoPipelineForText2Image.from_pretrained(MODEL_ID, **kwargs)
        _pipeline = _pipeline.to("cuda" if use_cuda else "cpu")
        if not use_cuda:
            # Keeps CPU inference memory use more manageable.
            try:
                _pipeline.enable_attention_slicing()
            except Exception:
                pass
    return _pipeline


def generate_image(
    prompt: str,
    width: int = 512,
    height: int = 512,
    steps: int = 4,
    seed: Optional[int] = None,
) -> Image.Image:
    """Generate one image. SD-Turbo is designed for low-step inference."""
    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")
    if not (256 <= width <= 768 and 256 <= height <= 768):
        raise ValueError("Width and height must be between 256 and 768.")
    if width % 8 or height % 8:
        raise ValueError("Width and height must be multiples of 8.")
    if not (1 <= steps <= 4):
        raise ValueError("SD-Turbo supports 1–4 inference steps in this app.")

    pipe = _get_pipeline()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    generator = torch.Generator(device=device)
    if seed is not None:
        generator.manual_seed(seed)

    result = pipe(
        prompt=prompt.strip(),
        width=width,
        height=height,
        num_inference_steps=steps,
        guidance_scale=0.0,
        generator=generator,
    )
    return result.images[0].convert("RGBA")
