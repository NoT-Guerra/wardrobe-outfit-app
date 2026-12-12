"""Background removal.

Uses `rembg` (U^2-Net) when installed; otherwise a simple fallback that makes
the near-white background of product-style photos transparent by flood fill
from the borders. The fallback is fast and dependency-free, and good enough for
clothes photographed on a plain light background.
"""

from __future__ import annotations

from collections import deque
from typing import cast

from PIL import Image

try:  # pragma: no cover - optional heavy dependency
    from rembg import remove as _rembg_remove
except ImportError:  # pragma: no cover
    _rembg_remove = None


def _is_background(px: tuple[int, int, int, int], threshold: int) -> bool:
    return px[3] == 0 or (px[0] >= threshold and px[1] >= threshold and px[2] >= threshold)


def flood_fill_background(img: Image.Image, threshold: int = 225) -> Image.Image:
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    assert px is not None
    seen = bytearray(w * h)
    queue: deque[tuple[int, int]] = deque()
    for x in range(w):
        queue.extend(((x, 0), (x, h - 1)))
    for y in range(h):
        queue.extend(((0, y), (w - 1, y)))
    while queue:
        x, y = queue.popleft()
        i = y * w + x
        pixel = cast(tuple[int, int, int, int], px[x, y])  # RGBA image: 4 ints
        if seen[i] or not _is_background(pixel, threshold):
            continue
        seen[i] = 1
        r, g, b, _ = pixel
        px[x, y] = (r, g, b, 0)
        if x > 0:
            queue.append((x - 1, y))
        if x < w - 1:
            queue.append((x + 1, y))
        if y > 0:
            queue.append((x, y - 1))
        if y < h - 1:
            queue.append((x, y + 1))
    return rgba


def remove_background(img: Image.Image) -> tuple[Image.Image, str]:
    """Return (image with transparent background, method used)."""
    if _rembg_remove is not None:  # pragma: no cover
        return _rembg_remove(img), "rembg"
    return flood_fill_background(img), "flood-fill"


def crop_to_content(img: Image.Image, margin: int = 4) -> Image.Image:
    bbox = img.getbbox()  # bounding box of non-transparent pixels
    if not bbox:
        return img
    left, top, right, bottom = bbox
    return img.crop(
        (
            max(left - margin, 0),
            max(top - margin, 0),
            min(right + margin, img.width),
            min(bottom + margin, img.height),
        )
    )
