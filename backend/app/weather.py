"""Current temperature from Open-Meteo (free, no key)."""

from __future__ import annotations

import httpx

URL = "https://api.open-meteo.com/v1/forecast"


def current_temperature(lat: float, lon: float, client: httpx.Client | None = None) -> float:
    client = client or httpx.Client(timeout=5)
    res = client.get(URL, params={"latitude": lat, "longitude": lon, "current": "temperature_2m"})
    res.raise_for_status()
    return float(res.json()["current"]["temperature_2m"])
