"""FastAPI application for the Generative Game Asset Engine."""
from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from .generator import generate_image
from .processor import process_image

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "outputs"
FRONTEND_DIR = ROOT / "frontend"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Generative Game Asset Engine",
    description="Generate and prepare 2D game assets from text prompts.",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict this to your deployed frontend origin before production.
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)
app.mount("/outputs", StaticFiles(directory=str(OUTPUT_DIR)), name="outputs")


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=4, max_length=600)
    category: str = Field(default="prop", max_length=40)
    style: str = Field(default="stylized game art", max_length=80)
    width: int = Field(default=512, ge=256, le=768)
    height: int = Field(default=512, ge=256, le=768)
    steps: int = Field(default=4, ge=1, le=4)
    seed: Optional[int] = None
    remove_background: bool = False


def build_prompt(request: GenerateRequest) -> str:
    return (
        f"{request.prompt.strip()}, {request.category} game asset, "
        f"{request.style}, clear silhouette, detailed game concept art"
    )


@app.get("/", include_in_schema=False)
def home():
    page = FRONTEND_DIR / "index.html"
    if not page.exists():
        raise HTTPException(status_code=404, detail="Frontend not found.")
    return FileResponse(page)


@app.get("/api/health")
def health():
    return {"status": "ok", "model": os.getenv("MODEL_ID", "stabilityai/sd-turbo")}


@app.post("/api/generate")
async def generate(request: GenerateRequest):
    if request.width % 8 or request.height % 8:
        raise HTTPException(status_code=422, detail="Width and height must be multiples of 8.")

    asset_id = uuid.uuid4().hex[:12]
    prompt = build_prompt(request)
    raw_path = OUTPUT_DIR / f"{asset_id}_raw.png"
    final_path = OUTPUT_DIR / f"{asset_id}.png"

    try:
        image = await run_in_threadpool(
            generate_image, prompt, request.width, request.height, request.steps, request.seed
        )
        await run_in_threadpool(image.save, raw_path, "PNG")
        processed_path, processing_note = await run_in_threadpool(
            process_image, raw_path, final_path, request.remove_background
        )
        raw_path.unlink(missing_ok=True)
    except ValueError as exc:
        raw_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        raw_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"Generation failed: {type(exc).__name__}: {str(exc)[:300]}",
        ) from exc

    metadata = {
        "id": asset_id,
        "prompt": request.prompt,
        "full_prompt": prompt,
        "category": request.category,
        "style": request.style,
        "width": request.width,
        "height": request.height,
        "steps": request.steps,
        "seed": request.seed,
        "remove_background_requested": request.remove_background,
        "processing_note": processing_note,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "filename": processed_path.name,
    }
    (OUTPUT_DIR / f"{asset_id}.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {
        **metadata,
        "image_url": f"/outputs/{processed_path.name}",
        "download_url": f"/outputs/{processed_path.name}",
    }


@app.get("/api/assets")
def list_assets():
    assets = []
    for metadata_file in OUTPUT_DIR.glob("*.json"):
        try:
            item = json.loads(metadata_file.read_text(encoding="utf-8"))
            if (OUTPUT_DIR / item.get("filename", "")).is_file():
                item["image_url"] = f"/outputs/{item['filename']}"
                item["download_url"] = item["image_url"]
                assets.append(item)
        except (OSError, json.JSONDecodeError, KeyError):
            continue
    return sorted(assets, key=lambda item: item.get("created_at", ""), reverse=True)


@app.get("/api/assets/{asset_id}")
def get_asset(asset_id: str):
    metadata_file = OUTPUT_DIR / f"{asset_id}.json"
    if not metadata_file.is_file():
        raise HTTPException(status_code=404, detail="Asset not found.")
    return json.loads(metadata_file.read_text(encoding="utf-8"))


@app.get("/api/assets/{asset_id}/download")
def download_asset(asset_id: str):
    metadata_file = OUTPUT_DIR / f"{asset_id}.json"
    if not metadata_file.is_file():
        raise HTTPException(status_code=404, detail="Asset not found.")
    metadata = json.loads(metadata_file.read_text(encoding="utf-8"))
    file_path = OUTPUT_DIR / metadata.get("filename", "")
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Asset file not found.")
    return FileResponse(file_path, media_type="image/png", filename=f"{asset_id}.png")
