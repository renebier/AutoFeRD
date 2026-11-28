"""Testbilder in verschiedenen Formaten und Farbmodellen (für Logo-Tests)."""

from __future__ import annotations

import io

from PIL import Image, ImageDraw


def _save(img: Image.Image, fmt: str, **kw) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format=fmt, **kw)
    return buf.getvalue()


def rgba_png(size=(400, 200)) -> bytes:
    """Rotes Oval auf vollständig transparentem Hintergrund."""
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(img).ellipse((20, 20, size[0] - 20, size[1] - 20), fill=(200, 30, 30, 255))
    return _save(img, "PNG")


def cmyk_jpeg(size=(300, 150)) -> bytes:
    img = Image.new("CMYK", size, (0, 0, 0, 0))
    ImageDraw.Draw(img).rectangle((10, 10, 200, 100), fill=(0, 200, 200, 0))
    return _save(img, "JPEG")


def gray16_png(size=(200, 100)) -> bytes:
    img = Image.new("I;16", size)
    return _save(img, "PNG")


def la_png(size=(200, 100)) -> bytes:
    img = Image.new("LA", size, (0, 0))
    ImageDraw.Draw(img).rectangle((10, 10, 150, 80), fill=(0, 255))
    return _save(img, "PNG")


def bilevel_bmp(size=(120, 60)) -> bytes:
    return _save(Image.new("1", size, 1), "BMP")


def palette_gif_animated(size=(300, 120)) -> bytes:
    frame = Image.new("P", size)
    frame.putpalette([255, 255, 255, 0, 90, 160] + [0] * 762)
    ImageDraw.Draw(frame).rectangle((10, 10, 290, 110), fill=1)
    return _save(frame, "GIF", save_all=True, append_images=[frame.copy()], transparency=0)


def rgb_png(size=(300, 100), color=(10, 120, 60)) -> bytes:
    return _save(Image.new("RGB", size, color), "PNG")


def webp(size=(300, 100)) -> bytes:
    return _save(Image.new("RGB", size, (50, 50, 200)), "WEBP")


def exif_rotated_jpeg() -> bytes:
    """200×100 Pixel, aber EXIF-Orientierung 6 (90° drehen) → 100×200 nach dem Import."""
    img = Image.new("RGB", (200, 100), (0, 0, 0))
    exif = Image.Exif()
    exif[0x0112] = 6
    return _save(img, "JPEG", exif=exif.tobytes())
