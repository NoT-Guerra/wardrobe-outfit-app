import httpx

from app import main
from app.suggest import season_for_month, warmth_range
from tests.conftest import garment_png


def test_upload_detects_color_and_removes_background(client, add_item):
    item = add_item("Red tee", "top", (200, 30, 30), warmth=1)
    assert item["color_name"] == "red"
    assert item["background_removal"] in {"flood-fill", "rembg"}
    img = client.get(f"/api/items/{item['id']}/image")
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"


def test_upload_validation(client):
    bad = client.post(
        "/api/items",
        data={"name": "x", "category": "top"},
        files={"image": ("x.png", b"not an image", "image/png")},
    )
    assert bad.status_code == 400
    wrong_cat = client.post(
        "/api/items",
        data={"name": "x", "category": "hat"},
        files={"image": ("x.png", garment_png((0, 0, 0)), "image/png")},
    )
    assert wrong_cat.status_code == 422


def test_upload_rejects_decompression_bomb(client):
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("1", (8000, 6000)).save(buf, "PNG")  # 48 MP but only a few KB on disk
    res = client.post(
        "/api/items",
        data={"name": "x", "category": "top"},
        files={"image": ("bomb.png", buf.getvalue(), "image/png")},
    )
    assert res.status_code == 413


def test_list_filter_and_delete(client, add_item):
    a = add_item("Jeans", "bottom", (40, 60, 120))
    add_item("Sneakers", "shoes", (240, 240, 240))
    assert [i["name"] for i in client.get("/api/items?category=bottom").json()] == ["Jeans"]
    assert client.delete(f"/api/items/{a['id']}").status_code == 204
    assert client.get(f"/api/items/{a['id']}").status_code == 404
    assert len(client.get("/api/items").json()) == 1


def test_outfits_crud(client, add_item):
    top = add_item("Shirt", "top", (240, 240, 240))
    res = client.post(
        "/api/outfits",
        json={
            "name": "Office",
            "layout": [{"item_id": top["id"], "x": 0.5, "y": 0.3, "scale": 1.2, "z": 1}],
        },
    )
    assert res.status_code == 201
    assert client.get("/api/outfits").json()[0]["layout"][0]["scale"] == 1.2
    missing = client.post(
        "/api/outfits", json={"name": "x", "layout": [{"item_id": 999, "x": 0, "y": 0}]}
    )
    assert missing.status_code == 404
    out_of_canvas = client.post(
        "/api/outfits", json={"name": "x", "layout": [{"item_id": top["id"], "x": 2, "y": 0}]}
    )
    assert out_of_canvas.status_code == 422


def test_suggestions_respect_weather_and_colors(client, add_item):
    add_item("Linen shirt", "top", (240, 240, 240), warmth=1, seasons=["summer"])
    add_item("Wool sweater", "top", (200, 30, 30), warmth=3, seasons=["winter", "autumn"])
    add_item("Green sweater", "top", (30, 160, 60), warmth=3, seasons=["winter"])
    add_item("Jeans", "bottom", (25, 35, 70), warmth=2, seasons=["winter", "summer", "autumn"])
    add_item("Red trousers", "bottom", (190, 30, 40), warmth=2, seasons=["winter"])
    add_item("Boots", "shoes", (60, 40, 20), warmth=3, seasons=["winter"])
    add_item("Coat", "outerwear", (25, 25, 25), warmth=3, seasons=["winter"])

    cold = client.get("/api/suggestions?temp=3&season=winter").json()
    best = cold["suggestions"][0]
    names = {i["id"]: i["name"] for i in client.get("/api/items").json()}
    chosen = [names[i] for i in best["item_ids"]]
    assert "Coat" in chosen and "Linen shirt" not in chosen
    # red sweater with navy jeans beats green sweater with red trousers
    assert chosen[:2] == ["Wool sweater", "Jeans"]
    assert cold["suggestions"][-1]["score"] <= best["score"]

    hot = client.get("/api/suggestions?temp=30&season=summer").json()
    assert hot["suggestions"] == []  # jeans are too warm for 30°C: nothing to suggest


def test_suggestions_without_weather_service(client, add_item, monkeypatch):
    def boom(lat, lon):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(main, "current_temperature", boom)
    res = client.get("/api/suggestions?lat=44.1&lon=12.2").json()
    assert res["note"] == "weather unavailable, temperature ignored"


def test_helpers():
    assert season_for_month(12) == "winter" and season_for_month(10) == "autumn"
    assert warmth_range(30) == (1, 1) and warmth_range(None) == (1, 3)


def test_concurrent_requests_do_not_share_a_cursor(client, add_item):
    # The front end loads every thumbnail at once; FastAPI runs sync endpoints in a
    # thread pool, so a single shared SQLite connection returned mixed-up rows (500/404).
    from concurrent.futures import ThreadPoolExecutor

    ids = [add_item(f"item {i}", "top", (30 * i, 60, 120))["id"] for i in range(6)]
    with ThreadPoolExecutor(max_workers=12) as pool:
        codes = list(pool.map(lambda i: client.get(f"/api/items/{i}/image").status_code, ids * 20))
    assert codes == [200] * len(codes)
