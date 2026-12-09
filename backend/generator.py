
"""Image generation through an authenticated Google Colab GPU endpoint."""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from gradio_client import Client
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

_client = None
_client_lock = threading.Lock()


def _get_client():
    """Create and reuse an authenticated connection to the Colab app."""
    global _client

    if _client is not None:
        return _client

    with _client_lock:
        if _client is not None:
            return _client

        url = os.getenv("GRADIO_URL", "").strip().rstrip("/")
        username = os.getenv("GRADIO_USERNAME", "").strip()
        password = os.getenv("GRADIO_PASSWORD", "")

        if not url or not username or not password:
            raise RuntimeError(
                "Colab connection settings are missing. "
                "Check GRADIO_URL, GRADIO_USERNAME and GRADIO_PASSWORD in .env."
            )

        _client = Client(
            url,
            auth=(username, password),
            verbose=False,
        )

    return _client


def generate_image(
    prompt: str,
    width: int = 512,
    height: int = 512,
    steps: int = 4,
    seed: Optional[int] = None,
) -> Image.Image:
    """Generate one image remotely on the Colab GPU."""

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if not (256 <= width <= 768 and 256 <= height <= 768):
        raise ValueError("Width and height must be between 256 and 768.")

    if width % 8 or height % 8:
        raise ValueError("Width and height must be multiples of 8.")

    if not (1 <= steps <= 4):
        raise ValueError("Inference steps must be between 1 and 4.")

    client = _get_client()

    # The Colab notebook uses -1 to request a random seed.
    remote_seed = -1 if seed is None else int(seed)

    try:
        result = client.predict(
            prompt.strip(),
            int(width),
            int(steps),
            remote_seed,
            api_name="/generate",
        )

        # Gradio image outputs are normally returned as a local file path.
        if isinstance(result, dict):
            image_path = result.get("path") or result.get("name")
        elif isinstance(result, (list, tuple)):
            image_path = result[0] if result else None
        else:
            image_path = result

        if not image_path:
            raise RuntimeError("Colab returned no image file.")

        image = Image.open(image_path).convert("RGBA")

        if image.size != (width, height):
            image = image.resize(
                (width, height),
                Image.Resampling.LANCZOS,
            )

        return image

    except Exception as exc:
        raise RuntimeError(
            f"Colab GPU generation failed: {type(exc).__name__}: {exc}"
        ) from exc
