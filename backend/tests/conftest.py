import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

import app.main as main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DATA_DIR", tmp_path)
    monkeypatch.setattr(main, "_conn", None)
    with TestClient(main.app) as c:
        yield c


def garment_png(rgb, size=(200, 240)) -> bytes:
    """A synthetic 'garment': a coloured shape on a white background."""
    img = Image.new("RGB", size, "white")
    ImageDraw.Draw(img).rounded_rectangle((30, 20, size[0] - 30, size[1] - 20), 25, fill=rgb)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


@pytest.fixture
def add_item(client):
    def _add(
        name,
        category,
        rgb,
        warmth=2,
        seasons=("spring", "summer", "autumn", "winter"),
        formality="casual",
    ):
        res = client.post(
            "/api/items",
            data={
                "name": name,
                "category": category,
                "warmth": warmth,
                "seasons": list(seasons),
                "formality": formality,
            },
            files={"image": (f"{name}.png", garment_png(rgb), "image/png")},
        )
        assert res.status_code == 201, res.text
        return res.json()

    return _add
