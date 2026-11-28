"""Company logos: import, normalisation for PDF/A-3 and size calculation.

PDF/A requires device-independent colours and does not tolerate unchecked
transparency. Every logo is therefore converted to a plain PNG on import (and
again when rendering):

* 8-bit RGB (CMYK, greyscale, palette and 16-bit images are converted)
* transparency is flattened onto a white background
* EXIF rotation is applied, animations are reduced to the first frame
* longest edge at most 1600 px (print quality at 80 mm ≈ 500 dpi)
* decompression bombs are rejected (see :data:`MAX_SOURCE_PIXELS`)
"""

from __future__ import annotations

import base64
import binascii
import hashlib
import io
from decimal import Decimal
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from .i18n import tr
from .model import Logo

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 1600
POSITIONS = {"left": "left", "right": "right"}   # value: English label, see tr()
# Larger source images are rejected before decoding (decompression bomb protection)
MAX_SOURCE_PIXELS = 40_000_000
MIN_WIDTH_MM = Decimal("15")
MAX_WIDTH_MM = Decimal("80")
# Maximum height per position so that letterhead, address field and info block stay clear
MAX_HEIGHT_MM = {"left": Decimal("26"), "right": Decimal("16")}
FILE_PATTERNS = "*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff"


def file_filter() -> str:
    """File dialog filter in the UI language."""
    return tr("Images ({patterns})", patterns=FILE_PATTERNS)


class LogoError(ValueError):
    """The logo cannot be read or processed."""


def normalize_image(data: bytes) -> bytes:
    """Any raster image → PDF/A-compatible PNG (8-bit RGB, no transparency).

    Results are cached (keyed by a SHA-256 digest, so the cache does not keep
    the source images alive) because preview, validation and PDF creation
    process the same logo several times.
    """
    if not data:
        raise LogoError(tr("The logo file is empty."))
    if len(data) > MAX_FILE_BYTES:
        raise LogoError(tr("The logo file is larger than 10 MB."))
    data = bytes(data)
    digest = hashlib.sha256(data).digest()
    cached = _CACHE.get(digest)
    if cached is None:
        cached = _normalize(data)
        _CACHE[digest] = cached
        while len(_CACHE) > _CACHE_SIZE:
            _CACHE.pop(next(iter(_CACHE)))
    return cached


_CACHE: dict[bytes, bytes] = {}
_CACHE_SIZE = 16


def _normalize(data: bytes) -> bytes:
    try:
        img = Image.open(io.BytesIO(data))
        if img.width * img.height > MAX_SOURCE_PIXELS:
            raise LogoError(tr("The image is too large ({w} × {h} pixels).",
                               w=img.width, h=img.height))
        img.load()
    except (UnidentifiedImageError, OSError, SyntaxError, Image.DecompressionBombError) as exc:
        raise LogoError(tr("Unsupported image format. Allowed are PNG, JPEG, GIF, BMP, WebP "
                           "and TIFF (no SVG/PDF).")) from exc

    if getattr(img, "is_animated", False):
        img.seek(0)
    img = ImageOps.exif_transpose(img) or img

    if img.mode in ("I;16", "I;16B", "I;16L", "I"):
        img = img.convert("I").point(lambda v: v / 256).convert("L")
    elif img.mode == "F":
        img = img.convert("L")

    has_alpha = img.mode in ("RGBA", "LA", "PA") or (
        img.mode == "P" and "transparency" in img.info)
    if has_alpha:
        rgba = img.convert("RGBA")
        img = Image.new("RGB", rgba.size, (255, 255, 255))
        img.paste(rgba, mask=rgba.getchannel("A"))
    else:
        img = img.convert("RGB")

    if img.width < 1 or img.height < 1:
        raise LogoError(tr("The image has no valid size."))
    img.thumbnail((MAX_PIXELS, MAX_PIXELS), Image.Resampling.LANCZOS)

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


def encode(png: bytes) -> str:
    return base64.b64encode(png).decode("ascii")


def decode(text: str) -> bytes:
    """Base64 (optionally as data URI) → bytes."""
    text = text.strip()
    if text.startswith("data:") and "," in text:
        text = text.split(",", 1)[1]
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise LogoError(tr("The logo data is corrupt (not valid Base64).")) from exc


def logo_from_bytes(data: bytes, filename: str = "", **kwargs) -> Logo:
    return Logo(data=encode(normalize_image(data)), filename=filename, **kwargs)


def logo_from_file(path: str | Path, **kwargs) -> Logo:
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise LogoError(tr("The logo file cannot be read: {error}", error=exc)) from exc
    return logo_from_bytes(data, filename=path.name, **kwargs)


def logo_png(logo: Logo) -> bytes:
    """Normalised PNG of a logo (raises LogoError for invalid data)."""
    return normalize_image(decode(logo.data))


def pixel_size(png: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(png)) as img:
        return img.size


def clamp_width(width_mm: Decimal) -> Decimal:
    return min(max(Decimal(width_mm), MIN_WIDTH_MM), MAX_WIDTH_MM)


def box_mm(logo: Logo, png: bytes | None = None) -> tuple[Decimal, Decimal]:
    """Width and height of the logo in the letterhead (mm), keeping the aspect ratio."""
    png = png if png is not None else logo_png(logo)
    px_w, px_h = pixel_size(png)
    width = clamp_width(logo.width_mm)
    height = width * Decimal(px_h) / Decimal(px_w)
    max_h = MAX_HEIGHT_MM.get(logo.position, MAX_HEIGHT_MM["right"])
    if height > max_h:
        width = width * max_h / height
        height = max_h
    return width, height
