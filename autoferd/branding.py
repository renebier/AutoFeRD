"""AutoFERD application icon (drawn with Pillow, without Qt – also used by the EXE build)."""

from __future__ import annotations

import io
import os
from functools import lru_cache
from pathlib import Path

ACCENT_DARK = (29, 63, 110)    # #1D3F6E
ACCENT = (47, 111, 179)        # #2F6FB3
ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)


def _font(size: int):
    import reportlab
    from PIL import ImageFont

    path = os.path.join(os.path.dirname(reportlab.__file__), "fonts", "VeraBd.ttf")
    return ImageFont.truetype(path, size)


@lru_cache(maxsize=16)
def icon_png(size: int = 256) -> bytes:
    """Rounded square with a gradient, a stylised receipt and a euro sign."""
    from PIL import Image, ImageDraw

    scale = 4  # supersample for smooth edges
    s = size * scale
    gradient = Image.new("RGBA", (s, s))
    draw = ImageDraw.Draw(gradient)
    for y in range(s):
        t = y / max(s - 1, 1)
        color = tuple(int(a + (b - a) * t) for a, b in zip(ACCENT, ACCENT_DARK, strict=True))
        draw.line([(0, y), (s, y)], fill=(*color, 255))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, s - 1, s - 1), radius=int(s * 0.22), fill=255)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    img.paste(gradient, mask=mask)

    d = ImageDraw.Draw(img)
    # stylised receipt with a dog-ear
    left, top, right, bottom = s * 0.27, s * 0.17, s * 0.73, s * 0.83
    fold = s * 0.12
    d.polygon([(left, top), (right - fold, top), (right, top + fold), (right, bottom),
               (left, bottom)], fill=(255, 255, 255, 255))
    d.polygon([(right - fold, top), (right - fold, top + fold), (right, top + fold)],
              fill=(200, 214, 232, 255))
    d.text((s * 0.5, s * 0.52), "€", font=_font(int(s * 0.36)), fill=(*ACCENT_DARK, 255),
           anchor="mm")
    for i in range(2):  # text lines at the bottom of the receipt
        y = s * (0.70 + i * 0.055)
        d.rounded_rectangle((s * 0.34, y, s * (0.66 - i * 0.08), y + s * 0.025),
                            radius=int(s * 0.012), fill=(170, 190, 215, 255))

    img = img.resize((size, size), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def write_ico(path: str | Path) -> Path:
    """Write a Windows icon (.ico) with all common sizes."""
    from PIL import Image

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(io.BytesIO(icon_png(256)))
    img.save(path, format="ICO", sizes=[(n, n) for n in ICO_SIZES])
    return path
