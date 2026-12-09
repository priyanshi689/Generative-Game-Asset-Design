"""Image post-processing helpers for generated game assets."""
from __future__ import annotations

from pathlib import Path
from PIL import Image


def process_image(source: Path, destination: Path, remove_background: bool = False) -> tuple[Path, str]:
    """Optimize a PNG and optionally remove its background with rembg.

    If rembg is unavailable, keep the generated image and return a clear note.
    """
    image = Image.open(source).convert("RGBA")
    note = "PNG optimized."
    if remove_background:
        try:
            from rembg import remove
            image = remove(image).convert("RGBA")
            note = "Background removed; transparent PNG optimized."
        except ImportError:
            note = "rembg is not installed; saved the generated image without background removal."
        except Exception as exc:
            note = f"Background removal failed ({type(exc).__name__}); saved the original generated image."

    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, format="PNG", optimize=True)
    return destination, note
