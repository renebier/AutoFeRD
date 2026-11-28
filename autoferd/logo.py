"""Firmenlogos: Import, Normalisierung für PDF/A-3 und Größenberechnung.

PDF/A verlangt geräteunabhängige Farben und verträgt keine ungeprüfte
Transparenz. Deshalb wird jedes Logo beim Import (und noch einmal beim
Rendern) in ein schlichtes PNG umgewandelt:

* 8-Bit-RGB (CMYK, Graustufen, Palette, 16-Bit werden konvertiert)
* Transparenz wird auf weißen Hintergrund gelegt
* EXIF-Drehung wird angewendet, Animationen auf das erste Bild reduziert
* längste Kante höchstens 1600 px (Druckqualität bei 80 mm ≈ 500 dpi)
"""

from __future__ import annotations

import base64
import binascii
import io
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from .model import Logo

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 1600
POSITIONS = {"left": "links", "right": "rechts"}
MIN_WIDTH_MM = Decimal("15")
MAX_WIDTH_MM = Decimal("80")
# Maximale Höhe je Position, damit Briefkopf, Anschriftenfeld und Infoblock frei bleiben
MAX_HEIGHT_MM = {"left": Decimal("26"), "right": Decimal("16")}
FILE_FILTER = "Bilder (*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff)"


class LogoError(ValueError):
    """Logo kann nicht gelesen oder verarbeitet werden."""


def normalize_image(data: bytes) -> bytes:
    """Beliebiges Rasterbild → PDF/A-taugliches PNG (8-Bit-RGB, ohne Transparenz).

    Ergebnisse werden zwischengespeichert, da Vorschau, Prüfung und PDF-Erzeugung
    dasselbe Logo mehrfach verarbeiten.
    """
    if not data:
        raise LogoError("Die Logo-Datei ist leer.")
    if len(data) > MAX_FILE_BYTES:
        raise LogoError("Die Logo-Datei ist größer als 10 MB.")
    return _normalize_cached(bytes(data))


@lru_cache(maxsize=16)
def _normalize_cached(data: bytes) -> bytes:
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise LogoError("Bildformat wird nicht unterstützt. Erlaubt sind PNG, JPEG, GIF, BMP, "
                        "WebP und TIFF (kein SVG/PDF).") from exc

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
        raise LogoError("Das Bild hat keine gültige Größe.")
    img.thumbnail((MAX_PIXELS, MAX_PIXELS), Image.Resampling.LANCZOS)

    out = io.BytesIO()
    img.save(out, format="PNG", optimize=True)
    return out.getvalue()


def encode(png: bytes) -> str:
    return base64.b64encode(png).decode("ascii")


def decode(text: str) -> bytes:
    """Base64 (optional als data-URI) → Bytes."""
    text = text.strip()
    if text.startswith("data:") and "," in text:
        text = text.split(",", 1)[1]
    try:
        return base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise LogoError("Die Logo-Daten sind beschädigt (kein gültiges Base64).") from exc


def logo_from_bytes(data: bytes, filename: str = "", **kwargs) -> Logo:
    return Logo(data=encode(normalize_image(data)), filename=filename, **kwargs)


def logo_from_file(path: str | Path, **kwargs) -> Logo:
    path = Path(path)
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise LogoError(f"Logo-Datei kann nicht gelesen werden: {exc}") from exc
    return logo_from_bytes(data, filename=path.name, **kwargs)


def logo_png(logo: Logo) -> bytes:
    """Normalisiertes PNG eines Logos (wirft LogoError bei ungültigen Daten)."""
    return normalize_image(decode(logo.data))


def pixel_size(png: bytes) -> tuple[int, int]:
    with Image.open(io.BytesIO(png)) as img:
        return img.size


def clamp_width(width_mm: Decimal) -> Decimal:
    return min(max(Decimal(width_mm), MIN_WIDTH_MM), MAX_WIDTH_MM)


def box_mm(logo: Logo, png: bytes | None = None) -> tuple[Decimal, Decimal]:
    """Breite und Höhe des Logos im Briefkopf (mm), Seitenverhältnis bleibt erhalten."""
    png = png if png is not None else logo_png(logo)
    px_w, px_h = pixel_size(png)
    width = clamp_width(logo.width_mm)
    height = width * Decimal(px_h) / Decimal(px_w)
    max_h = MAX_HEIGHT_MM.get(logo.position, MAX_HEIGHT_MM["right"])
    if height > max_h:
        width = width * max_h / height
        height = max_h
    return width, height
