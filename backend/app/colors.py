"""Colour extraction and colour-harmony rules."""

from __future__ import annotations

import colorsys
from dataclasses import dataclass

from PIL import Image


@dataclass(frozen=True)
class Color:
    hex: str
    name: str
    hue: float  # degrees 0-360
    saturation: float  # 0-1
    lightness: float  # 0-1

    @property
    def is_neutral(self) -> bool:
        """Black, white, greys, beiges and navy go with almost everything."""
        return self.name in NEUTRALS


NEUTRALS = {"black", "white", "grey", "beige", "navy", "brown"}


def name_color(h: float, s: float, l: float) -> str:  # noqa: E741 (h, s, l is the standard naming)
    """Map HSL to a small, human vocabulary of clothing colours."""
    if l < 0.15:
        return "black"
    if l > 0.9 and s < 0.3:
        return "white"
    if s < 0.15:
        return "grey"
    if 20 <= h < 50 and s < 0.5 and l > 0.55:
        return "beige"
    if 15 <= h < 45 and l < 0.45:
        return "brown"
    if 200 <= h < 250 and l < 0.3:
        return "navy"
    for limit, name in (
        (15, "red"),
        (40, "orange"),
        (65, "yellow"),
        (160, "green"),
        (200, "teal"),
        (250, "blue"),
        (290, "purple"),
        (335, "pink"),
        (360, "red"),
    ):
        if h < limit:
            return name
    return "red"


def make_color(r: int, g: int, b: int) -> Color:
    h, l, s = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)  # noqa: E741
    hue = h * 360
    return Color(
        f"#{r:02x}{g:02x}{b:02x}", name_color(hue, s, l), round(hue, 1), round(s, 3), round(l, 3)
    )


def dominant_color(img: Image.Image, palette: int = 5) -> Color:
    """Most common colour of the garment, ignoring transparent and near-white background."""
    rgba = img.convert("RGBA")
    rgba.thumbnail((128, 128))
    raw = rgba.tobytes()  # RGBARGBA... (works on every Pillow version)
    pixels = [
        tuple(raw[i : i + 3])
        for i in range(0, len(raw), 4)
        if raw[i + 3] > 128 and not (raw[i] > 235 and raw[i + 1] > 235 and raw[i + 2] > 235)
    ]
    if not pixels:  # a white garment on a white background
        return make_color(245, 245, 245)
    sample = Image.new("RGB", (len(pixels), 1))
    sample.putdata(pixels)
    quant = sample.quantize(colors=palette, method=Image.Quantize.MEDIANCUT)
    pal = quant.getpalette()
    colors = quant.getcolors()
    assert pal is not None and colors is not None  # always set for a "P" image
    _count, index = max(colors, key=lambda c: c[0])
    assert isinstance(index, int)
    r, g, b = pal[index * 3 : index * 3 + 3]
    return make_color(r, g, b)


def harmony(a: Color, b: Color) -> tuple[float, str]:
    """Score 0-1 for wearing two colours together, with a short reason."""
    if a.is_neutral or b.is_neutral:
        return 1.0, "neutral"
    diff = abs(a.hue - b.hue) % 360
    diff = min(diff, 360 - diff)
    if a.name == b.name or diff < 15:
        return 0.75, "tone on tone"
    if diff < 45:
        return 0.8, "analogous"
    if 150 <= diff <= 210:
        return 0.9, "complementary"
    if 105 <= diff <= 135:
        return 0.6, "triadic"
    return 0.3, "clashing"
