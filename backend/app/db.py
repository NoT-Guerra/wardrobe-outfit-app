"""SQLite persistence for items and outfits."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS items (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    category    TEXT NOT NULL,
    color_hex   TEXT NOT NULL,
    color_name  TEXT NOT NULL,
    hue         REAL NOT NULL,
    saturation  REAL NOT NULL,
    lightness   REAL NOT NULL,
    warmth      INTEGER NOT NULL CHECK (warmth BETWEEN 1 AND 3),
    seasons     TEXT NOT NULL,          -- JSON list
    formality   TEXT NOT NULL,
    image_file  TEXT NOT NULL,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS outfits (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    layout     TEXT NOT NULL,           -- JSON list of placements
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def connect(path: str | Path) -> sqlite3.Connection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    # FastAPI may open the connection in one worker thread and run the endpoint in another.
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def row_to_item(row: sqlite3.Row) -> dict:
    item = dict(row)
    item["seasons"] = json.loads(item["seasons"])
    return item


def row_to_outfit(row: sqlite3.Row) -> dict:
    outfit = dict(row)
    outfit["layout"] = json.loads(outfit["layout"])
    return outfit
