# Generative Game Asset Engine

A 2D text-to-image game-asset generator with a browser UI, a local FastAPI backend, and Google Colab GPU inference. The FastAPI application sends prompts to an authenticated Gradio API running in a Colab notebook, receives the generated image, optionally processes its background, and saves a downloadable PNG.

## Current architecture

- **Frontend:** HTML, CSS and JavaScript in `frontend/index.html`.
- **Backend:** FastAPI in `backend/main.py`.
- **Image generation:** Google Colab GPU (the notebook `Generative_Game_Asset_GPU.ipynb`) using a Gradio endpoint.
- **Connection:** `gradio_client` connects the backend to the authenticated Colab Gradio app.
- **Image processing:** Pillow optimizes PNG files; optional background removal uses `rembg` when installed.
- **Storage:** Generated PNGs and JSON metadata are written to `outputs/`.

The Colab runtime must remain connected while generation requests are being made. If the runtime restarts, its public Gradio URL may change; update `GRADIO_URL` before using the app again.

## Features

- Generate 2D game-art images from text prompts.
- Choose an asset category and visual style.
- Choose image width (256–768 pixels) and inference steps (1–4).
- Provide a seed or use a random seed.
- Request optional background removal.
- Preview and download generated PNG files.
- Browse recent generations and asset metadata.
- FastAPI health endpoint and interactive API documentation.

> **Scope:** This project generates 2D PNG images. It does not currently generate 3D meshes, animations, FBX/GLB models, or game-engine-ready scenes. LoRA fine-tuning and Unity/Unreal integration are not included.

## Requirements

- Python 3.10 or newer (Python 3.10/3.11 is a practical choice).
- A Google account for running the Colab notebook.
- A GPU runtime in Colab (the project has been demonstrated with a Tesla T4).
- Internet access so the local backend can reach the Gradio endpoint.
- A modern browser.

## Run locally (recommended for development and demos)

The website and FastAPI backend run on your computer. Google Colab supplies the GPU for image generation.

### 1. Clone the repository

```bash
git clone https://github.com/priyanshi689/Generative-Game-Asset-Design.git
cd Generative-Game-Asset-Design
```

If you already have the repository, update it first:

```bash
git pull origin main
```

### 2. Create and activate a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install the application dependencies

From the repository root:

```bash
python -m pip install --upgrade pip
pip install -r requirements-deploy.txt
```

The lightweight `requirements-deploy.txt` installs the FastAPI and Gradio client dependencies needed by the current Colab-backed architecture. The older `backend/requirements.txt` contains the Diffusers/PyTorch local-inference stack and additional development/image-processing packages.

### 4. Start the Colab GPU endpoint

1. Open `Generative_Game_Asset_GPU.ipynb` in Google Colab.
2. Connect to a GPU runtime (for example, T4).
3. Run the notebook cells in order, including the cell that launches the Gradio app.
4. Keep the runtime active.
5. Copy the current Gradio public URL and the authentication credentials configured by the notebook.

The URL usually has the form `https://<session-id>.gradio.live`. It can change after a runtime restart.

### 5. Configure the local environment

Create a file named `.env` in the repository root (next to this README) and add the current connection details:

```env
GRADIO_URL=https://your-current-session.gradio.live
GRADIO_USERNAME=your_gradio_username
GRADIO_PASSWORD=your_gradio_password
```

Replace the example values with the actual values from your notebook/session. Do not commit `.env`, paste credentials into source code, or share them publicly. The repository's `.gitignore` excludes `.env`.

If Colab restarts and provides a different URL, update `GRADIO_URL` and restart the FastAPI server. The backend reads the environment file when its Python process starts.

### 6. Start FastAPI

From the repository root, with the virtual environment active:

```powershell
uvicorn backend.main:app --reload
```

Open these local addresses:

- **App:** http://127.0.0.1:8000
- **API docs:** http://127.0.0.1:8000/docs
- **Health:** http://127.0.0.1:8000/api/health

Generate a test asset from the web page. Keep both the Colab runtime and local FastAPI process running while you use the generator.

### Stop the local app

Press `Ctrl+C` in the terminal running Uvicorn. You can then disconnect the Colab runtime. To use image generation again later, reconnect Colab, rerun the notebook, update `GRADIO_URL` if it changed, and start Uvicorn again.

## Deploy on Render (optional)

Render hosts the FastAPI website/backend, but **does not provide the Colab GPU**. Image generation still depends on the separate Colab Gradio runtime being online.

Use these settings when creating a Render Web Service:

| Setting | Value |
|---|---|
| Runtime | Python 3 |
| Branch | `main` |
| Build command | `pip install -r requirements-deploy.txt` |
| Start command | `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` |

In Render's **Environment** settings, add:

| Variable | Value |
|---|---|
| `GRADIO_URL` | Current public Gradio URL from the running Colab notebook |
| `GRADIO_USERNAME` | Gradio username configured in the notebook |
| `GRADIO_PASSWORD` | Matching Gradio password configured in the notebook |

Save the environment variables and redeploy. If Colab restarts and the Gradio URL changes, update `GRADIO_URL` in Render and redeploy/restart the service.

The free Render instance may spin down after inactivity, and the Colab runtime may disconnect. Therefore, this is a demonstration setup rather than an always-available production GPU service. Local and Render output files may also be ephemeral; download assets you need to keep.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check API status |
| POST | `/api/generate` | Generate an asset |
| GET | `/api/assets` | List generated assets |
| GET | `/api/assets/{asset_id}` | Read asset metadata |
| GET | `/api/assets/{asset_id}/download` | Download a generated PNG |

Example request:

```bash
curl -X POST http://127.0.0.1:8000/api/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "ornate fantasy sword with a glowing blue crystal",
    "category": "weapon",
    "style": "stylized fantasy RPG",
    "width": 512,
    "height": 512,
    "steps": 4,
    "remove_background": false
  }'
```

## Background removal

Background removal is optional. It is performed by the backend with `rembg` when that package and its model dependencies are installed. The current lightweight `requirements-deploy.txt` does not install `rembg`; for local background-removal support, install it in the active virtual environment:

```bash
pip install rembg
```

The first use may download a segmentation model and can take additional time. If `rembg` is unavailable or fails, the application keeps the generated image and reports a processing note; it does not produce a transparent background in that case.

## Troubleshooting

- **Could not login to a gradio.live URL:** Check that the Colab runtime is connected, the Gradio app launch cell has completed, and all three `.env`/Render variables match the current session.
- **Gradio URL no longer works:** Rerun the notebook's Gradio launch cell, copy the newly issued URL, update `GRADIO_URL`, and restart the backend or redeploy Render.
- **Generation times out:** Colab may be busy, disconnected, or still loading the model. Check the Colab cell output and runtime status.
- **Background removal says rembg is not installed:** Install it with `pip install rembg` in the same Python environment running FastAPI.
- **App does not open locally:** Confirm Uvicorn is running and visit `http://127.0.0.1:8000`.

## Security and production notes

- Never commit `.env` or expose Gradio credentials.
- Restrict CORS origins before production; the current API configuration is permissive for development.
- A production version should use a persistent GPU inference service instead of a temporary Colab session, plus authentication, rate limiting, job management, durable object storage, and monitoring.
- Review the licenses and acceptable-use terms for the models and dependencies used by the notebook.

## Project structure

```text
backend/
  __init__.py
  generator.py          # Authenticated Gradio client for Colab GPU
  processor.py          # PNG optimization and optional rembg processing
  main.py               # FastAPI routes and asset storage
  requirements.txt      # Diffusers/PyTorch and development dependencies
frontend/
  index.html            # Browser interface
outputs/                # Generated PNGs and JSON metadata (not committed)
Generative_Game_Asset_GPU.ipynb  # Google Colab GPU inference notebook
requirements-deploy.txt # Lightweight backend/deployment dependencies
.env                    # Local secrets; do not commit
README.md
```
