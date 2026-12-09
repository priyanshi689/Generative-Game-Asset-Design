from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend import main as app_module


client = TestClient(app_module.app)


def fake_generate_image(prompt, width=512, height=512, steps=4, seed=None):
    return Image.new("RGBA", (width, height), (30, 90, 160, 255))


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_generate_and_download(monkeypatch, tmp_path):
    monkeypatch.setattr(app_module, "OUTPUT_DIR", tmp_path)
    app_module.app.mount("/test-outputs", app_module.StaticFiles(directory=str(tmp_path)), name="test-outputs")
    monkeypatch.setattr(app_module, "generate_image", fake_generate_image)
    monkeypatch.setattr(app_module, "process_image", lambda source, destination, remove_background=False: (
        (Image.open(source).save(destination, "PNG") or destination),
        "PNG optimized."
    ))

    response = client.post("/api/generate", json={
        "prompt": "A blue fantasy sword",
        "category": "weapon",
        "style": "stylized RPG art",
        "width": 512,
        "height": 512,
        "steps": 2
    })
    assert response.status_code == 200, response.text
    asset = response.json()
    assert asset["id"]
    assert (tmp_path / asset["filename"]).is_file()

    listing = client.get("/api/assets")
    assert listing.status_code == 200
    assert any(item["id"] == asset["id"] for item in listing.json())

    download = client.get(f"/api/assets/{asset['id']}/download")
    assert download.status_code == 200
    assert download.headers["content-type"] == "image/png"


def test_invalid_generation_request():
    response = client.post("/api/generate", json={
        "prompt": "bad",
        "width": 513,
        "height": 512,
        "steps": 4
    })
    assert response.status_code == 422
