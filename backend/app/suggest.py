"""Rule-based outfit suggestions.

An outfit is either top + bottom + shoes or dress + shoes, plus an outer layer
when it is cold. Candidates are filtered by weather and season, then scored by
colour harmony; each suggestion comes with the reasons behind its score.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

from .colors import Color, harmony

CATEGORIES = ("top", "bottom", "dress", "shoes", "outerwear", "accessory")
SEASONS = ("spring", "summer", "autumn", "winter")


def season_for_month(month: int) -> str:
    return {
        12: "winter",
        1: "winter",
        2: "winter",
        3: "spring",
        4: "spring",
        5: "spring",
        6: "summer",
        7: "summer",
        8: "summer",
    }.get(month, "autumn")


def warmth_range(temp_c: float | None) -> tuple[int, int]:
    """Acceptable item warmth (1 light .. 3 heavy) for a temperature."""
    if temp_c is None:
        return 1, 3
    if temp_c < 8:
        return 2, 3
    if temp_c < 18:
        return 1, 3
    if temp_c < 25:
        return 1, 2
    return 1, 1


def needs_outerwear(temp_c: float | None) -> bool:
    return temp_c is not None and temp_c < 15


def _color(item: dict) -> Color:
    return Color(
        item["color_hex"], item["color_name"], item["hue"], item["saturation"], item["lightness"]
    )


@dataclass
class Suggestion:
    items: list[dict]
    score: float
    reasons: list[str] = field(default_factory=list)


def score_outfit(items: list[dict]) -> tuple[float, list[str]]:
    reasons: list[str] = []
    pairs = list(itertools.combinations(items, 2))
    if not pairs:
        return 0.0, reasons
    scores = []
    for a, b in pairs:
        s, why = harmony(_color(a), _color(b))
        scores.append(s)
        if why != "neutral":
            reasons.append(
                f"{a['color_name']} {a['category']} + {b['color_name']} {b['category']}: {why}"
            )
    score = sum(scores) / len(scores)
    colorful = [i for i in items if not _color(i).is_neutral]
    if len(colorful) <= 1:
        reasons.append("one accent colour on a neutral base")
        score += 0.05
    elif len(colorful) >= 3:
        reasons.append("many colours: bold look")
        score -= 0.1
    return round(min(score, 1.0), 3), reasons


def suggest(
    items: list[dict],
    temp_c: float | None = None,
    season: str | None = None,
    formality: str | None = None,
    limit: int = 5,
) -> list[Suggestion]:
    lo, hi = warmth_range(temp_c)

    def ok(item: dict, check_warmth: bool = True) -> bool:
        if season and season not in item["seasons"]:
            return False
        if formality and item["formality"] != formality:
            return False
        return not check_warmth or lo <= item["warmth"] <= hi

    by_cat = {
        c: [i for i in items if i["category"] == c and ok(i, c != "outerwear")] for c in CATEGORIES
    }
    shoes: list[dict | None] = [*by_cat["shoes"]] or [None]
    bases = [[t, b] for t in by_cat["top"] for b in by_cat["bottom"]]
    bases += [[d] for d in by_cat["dress"]]
    outers: list[dict | None] = [*by_cat["outerwear"]] if needs_outerwear(temp_c) else []
    if needs_outerwear(temp_c) and not outers:
        outers = [None]

    results = []
    for base, shoe in itertools.product(bases, shoes):
        for outer in outers or [None]:
            outfit = [*base, *(x for x in (shoe, outer) if x is not None)]
            score, reasons = score_outfit(outfit)
            if needs_outerwear(temp_c) and outer is None:
                reasons.append(f"{temp_c:g}°C: consider a jacket")
                score -= 0.1
            results.append(Suggestion(outfit, round(score, 3), reasons))
    results.sort(key=lambda s: (-s.score, [i["id"] for i in s.items]))
    return results[:limit]
