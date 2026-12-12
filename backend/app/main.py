"""FastAPI application."""

from __future__ import annotations

import io
import json
import os
import sqlite3
import uuid
from collections.abc import Iterator
from datetime import date
from pathlib import Path
from typing import Literal, cast

import httpx
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from . import db
from .background import crop_to_content, remove_background
from .colors import dominant_color
from .suggest import CATEGORIES, SEASONS, season_for_month, suggest
from .weather import current_temperature

DATA_DIR = Path(os.environ.get("WARDROBE_DATA", "data"))
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_SIDE = 1024
# Refuse "decompression bombs": a tiny file that declares a huge resolution and would
# need gigabytes of memory once decoded. 40 MP is far above any phone photo.
MAX_PIXELS = 40_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS

app = FastAPI(title="Wardrobe API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("WARDROBE_CORS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_conn() -> Iterator[sqlite3.Connection]:
    """One SQLite connection per request.

    Sync endpoints run in a thread pool, so a single shared connection would let
    concurrent requests (e.g. all thumbnails loading at once) read each other's rows.
    """
    conn = db.connect(DATA_DIR / "wardrobe.db")
    try:
        yield conn
    finally:
        conn.close()


def images_dir() -> Path:
    path = DATA_DIR / "images"
    path.mkdir(parents=True, exist_ok=True)
    return path


Category = Literal["top", "bottom", "dress", "shoes", "outerwear", "accessory"]
Season = Literal["spring", "summer", "autumn", "winter"]
Formality = Literal["casual", "smart", "formal", "sport"]


class Placement(BaseModel):
    item_id: int
    x: float = Field(ge=0, le=1)  # relative position on the canvas
    y: float = Field(ge=0, le=1)
    scale: float = Field(default=1.0, gt=0, le=4)
    z: int = 0


class OutfitIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    layout: list[Placement] = Field(min_length=1)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/meta")
def meta() -> dict:
    return {
        "categories": CATEGORIES,
        "seasons": SEASONS,
        "formality": ["casual", "smart", "formal", "sport"],
    }


@app.post("/api/items", status_code=201)
async def create_item(
    image: UploadFile = File(...),
    name: str = Form(..., min_length=1, max_length=80),
    category: Category = Form(...),
    warmth: int = Form(2, ge=1, le=3),
    seasons: list[Season] = Form(default=["spring", "summer", "autumn", "winter"]),
    formality: Formality = Form("casual"),
    remove_bg: bool = Form(True),
    conn=Depends(get_conn),
) -> dict:
    raw = await image.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image larger than 10 MB")
    img: Image.Image
    try:
        img = Image.open(io.BytesIO(raw))
        if img.width * img.height > MAX_PIXELS:
            raise HTTPException(413, "Image resolution too large")
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise HTTPException(400, "Not a valid image") from exc
    img = img.convert("RGBA")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    method = "none"
    if remove_bg:
        img, method = remove_background(img)
        img = crop_to_content(img)
    color = dominant_color(img)
    filename = f"{uuid.uuid4().hex}.png"  # never trust the uploaded file name
    img.save(images_dir() / filename, "PNG")  # re-encoding also strips EXIF metadata
    cur = conn.execute(
        "INSERT INTO items(name, category, color_hex, color_name, hue, saturation, lightness, "
        "warmth, seasons, formality, image_file) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (
            name,
            category,
            color.hex,
            color.name,
            color.hue,
            color.saturation,
            color.lightness,
            warmth,
            json.dumps(sorted(set(seasons))),
            formality,
            filename,
        ),
    )
    conn.commit()
    item = _get_item(conn, cur.lastrowid)
    item["background_removal"] = method
    return item


def _get_item(conn, item_id: int) -> dict:
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Item not found")
    return db.row_to_item(row)


@app.get("/api/items")
def list_items(category: Category | None = None, conn=Depends(get_conn)) -> list[dict]:
    query, params = "SELECT * FROM items", cast(tuple[str, ...], ())
    if category:
        query, params = query + " WHERE category = ?", (category,)
    return [db.row_to_item(r) for r in conn.execute(query + " ORDER BY id", params)]


@app.get("/api/items/{item_id}")
def get_item(item_id: int, conn=Depends(get_conn)) -> dict:
    return _get_item(conn, item_id)


@app.get("/api/items/{item_id}/image")
def item_image(item_id: int, conn=Depends(get_conn)) -> FileResponse:
    item = _get_item(conn, item_id)
    return FileResponse(images_dir() / item["image_file"], media_type="image/png")


@app.delete("/api/items/{item_id}", status_code=204)
def delete_item(item_id: int, conn=Depends(get_conn)) -> None:
    item = _get_item(conn, item_id)
    conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    (images_dir() / item["image_file"]).unlink(missing_ok=True)


@app.post("/api/outfits", status_code=201)
def create_outfit(outfit: OutfitIn, conn=Depends(get_conn)) -> dict:
    for p in outfit.layout:
        _get_item(conn, p.item_id)  # 404 if an item does not exist
    cur = conn.execute(
        "INSERT INTO outfits(name, layout) VALUES (?, ?)",
        (outfit.name, json.dumps([p.model_dump() for p in outfit.layout])),
    )
    conn.commit()
    row = conn.execute("SELECT * FROM outfits WHERE id = ?", (cur.lastrowid,)).fetchone()
    return db.row_to_outfit(row)


@app.get("/api/outfits")
def list_outfits(conn=Depends(get_conn)) -> list[dict]:
    return [db.row_to_outfit(r) for r in conn.execute("SELECT * FROM outfits ORDER BY id DESC")]


@app.delete("/api/outfits/{outfit_id}", status_code=204)
def delete_outfit(outfit_id: int, conn=Depends(get_conn)) -> None:
    if not conn.execute("DELETE FROM outfits WHERE id = ?", (outfit_id,)).rowcount:
        raise HTTPException(404, "Outfit not found")
    conn.commit()


@app.get("/api/suggestions")
def suggestions(
    temp: float | None = Query(None, description="Temperature in °C"),
    lat: float | None = None,
    lon: float | None = None,
    season: Season | None = None,
    formality: Formality | None = None,
    limit: int = Query(5, ge=1, le=20),
    conn=Depends(get_conn),
) -> dict:
    weather_note = None
    if temp is None and lat is not None and lon is not None:
        try:
            temp = current_temperature(lat, lon)
        except httpx.HTTPError:
            weather_note = "weather unavailable, temperature ignored"
    chosen_season = season or season_for_month(date.today().month)
    items = list_items(None, conn)
    found = suggest(items, temp, chosen_season, formality, limit)
    return {
        "temperature": temp,
        "season": chosen_season,
        "note": weather_note,
        "suggestions": [
            {"item_ids": [i["id"] for i in s.items], "score": s.score, "reasons": s.reasons}
            for s in found
        ],
    }
