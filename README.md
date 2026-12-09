# Generative Game Asset Engine

A 2D text-to-image game-asset generator built with FastAPI, Stable Diffusion Turbo and a lightweight browser UI. Users describe an asset, choose a category and art style, generate a PNG, optionally request background removal, and download previous results.

## MVP features

- Text-prompt-based 2D asset generation using `stabilityai/sd-turbo`.
- Category and visual-style conditioning through prompt construction.
- Configurable dimensions (256–768, multiples of 8), 1–4 inference steps and optional seed.
- PNG post-processing and optional transparent-background processing with rembg.
- FastAPI endpoints for generation, health checks, asset history and downloads.
- Browser UI served by the backend; generated assets are stored locally in `outputs/`.

> This MVP generates **2D images**, not 3D meshes, animations or complete game-ready FBX/GLB models. LoRA fine-tuning is not included in this implementation.

## Requirements

- Python 3.10 or newer.
- A CUDA-capable NVIDIA GPU is strongly recommended. CPU inference may be very slow.
- Internet access on first run to download the model weights from Hugging Face.
- Enough disk space for model weights and generated assets.

## Setup

From the repository root:

```bash
python -m venv .venv
```

Activate it:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS/Linux**
```bash
source .venv/bin/activate
```

Install PyTorch appropriate for your hardware from https://pytorch.org/get-started/locally/ . Then install the remaining requirements:

```bash
pip install -r backend/requirements.txt
```

If your environment has trouble installing `rembg`, you may omit it; generation and PNG download still work, but background removal will report that it is unavailable.

## Run

From the repository root:

```bash
uvicorn backend.main:app --reload
```

Open:

- App: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs
- Health: http://127.0.0.1:8000/api/health

On first generation, Diffusers downloads the model. You can change the model with the `MODEL_ID` environment variable if you use a compatible Diffusers text-to-image model.

## API example

```bash
curl -X POST http://127.0.0.1:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "ornate fantasy sword with a glowing blue crystal",
    "category": "weapon",
    "style": "stylized low-poly fantasy RPG",
    "width": 512,
    "height": 512,
    "steps": 4,
    "remove_background": false
  }'
```

Useful endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check API status |
| POST | `/api/generate` | Generate an asset |
| GET | `/api/assets` | List generated assets |
| GET | `/api/assets/{asset_id}` | Read asset metadata |
| GET | `/api/assets/{asset_id}/download` | Download a PNG |

## Project structure

```text
backend/
  __init__.py
  generator.py       # Lazy-loaded Diffusers pipeline
  processor.py       # PNG optimization and optional background removal
  main.py            # FastAPI routes and asset storage
  requirements.txt
frontend/
  index.html         # Browser interface
outputs/             # Generated PNGs and metadata (not committed)
README.md
```

## Notes and limitations

- SD-Turbo is configured for 1–4 steps and uses guidance scale 0.0.
- The first request incurs model-loading time; subsequent requests reuse the loaded pipeline.
- CPU-only generation is supported but may be impractically slow.
- Background removal is optional and depends on rembg's model download and runtime compatibility.
- The API is intended for local development. Before public deployment, restrict CORS, add authentication, rate limiting, upload/output quotas and a job queue.
- Check the model and dependency licenses and comply with the model provider's acceptable-use terms before distributing generated assets.

## Next extensions

LoRA training on a properly licensed game-art dataset, prompt templates per asset category, 3D mesh generation, texture maps, GLB/FBX export, Unity/Unreal plugins, user accounts and cloud job processing.
