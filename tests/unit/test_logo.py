"""Logo import, normalisation (PDF/A) and size calculation."""

import base64
import io
from decimal import Decimal as D

import pytest
from PIL import Image

from autoferd import logo as L  # noqa: N812 (short alias)
from autoferd.model import Invoice, Logo
from tests import logo_images as imgs


def open_png(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    assert img.format == "PNG"
    return img


class TestNormalize:
    @pytest.mark.parametrize("factory", [
        imgs.rgba_png, imgs.cmyk_jpeg, imgs.gray16_png, imgs.la_png, imgs.bilevel_bmp,
        imgs.palette_gif_animated, imgs.rgb_png, imgs.webp,
    ], ids=lambda f: f.__name__)
    def test_every_format_becomes_rgb_png(self, factory):
        img = open_png(L.normalize_image(factory()))
        assert img.mode == "RGB"
        assert "transparency" not in img.info

    def test_transparency_flattened_to_white(self):
        img = open_png(L.normalize_image(imgs.rgba_png()))
        assert img.getpixel((2, 2)) == (255, 255, 255)        # transparent before
        assert img.getpixel((200, 100)) == (200, 30, 30)       # the motif is kept

    def test_large_image_downscaled(self):
        big = imgs.rgb_png(size=(4000, 1000))
        img = open_png(L.normalize_image(big))
        assert img.size == (1600, 400)

    def test_small_image_not_enlarged(self):
        assert open_png(L.normalize_image(imgs.rgb_png(size=(120, 40)))).size == (120, 40)

    def test_exif_rotation_applied(self):
        assert open_png(L.normalize_image(imgs.exif_rotated_jpeg())).size == (100, 200)

    def test_idempotent(self):
        once = L.normalize_image(imgs.rgba_png())
        assert L.normalize_image(once) == once

    @pytest.mark.parametrize("data,message", [
        (b"", "empty"),
        (b"not an image", "Unsupported image format"),
        (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "no SVG"),
        (b"%PDF-1.4 ...", "Unsupported image format"),
    ])
    def test_invalid_input(self, data, message):
        with pytest.raises(L.LogoError, match=message):
            L.normalize_image(data)

    def test_too_large_file(self, monkeypatch):
        monkeypatch.setattr(L, "MAX_FILE_BYTES", 100)
        with pytest.raises(L.LogoError, match="10 MB"):
            L.normalize_image(imgs.rgb_png())

    def test_decompression_bomb_rejected(self, monkeypatch):
        monkeypatch.setattr(L, "MAX_SOURCE_PIXELS", 1000)
        with pytest.raises(L.LogoError, match="too large"):
            L.normalize_image(imgs.rgb_png(size=(100, 100)))

    def test_message_in_german(self, german_ui):
        with pytest.raises(L.LogoError, match="Die Logo-Datei ist leer"):
            L.normalize_image(b"")

    def test_cache_is_bounded_and_keyed_by_digest(self, monkeypatch):
        monkeypatch.setattr(L, "_CACHE", {})
        for i in range(L._CACHE_SIZE + 5):
            L.normalize_image(imgs.rgb_png(size=(10 + i, 10)))
        assert len(L._CACHE) == L._CACHE_SIZE
        assert all(len(key) == 32 for key in L._CACHE)      # SHA-256 digests, not images


class TestEncoding:
    def test_roundtrip(self):
        png = L.normalize_image(imgs.rgb_png())
        assert L.decode(L.encode(png)) == png

    def test_data_uri_accepted(self):
        png = L.normalize_image(imgs.rgb_png())
        uri = "data:image/png;base64," + base64.b64encode(png).decode()
        assert L.decode(uri) == png

    def test_invalid_base64(self):
        with pytest.raises(L.LogoError, match="corrupt"):
            L.decode("this is not base64!")


class TestLoading:
    def test_from_file(self, tmp_path):
        path = tmp_path / "firma.png"
        path.write_bytes(imgs.rgba_png())
        logo = L.logo_from_file(path, position="left", width_mm=D("30"))
        assert logo.present and logo.filename == "firma.png"
        assert logo.position == "left" and logo.width_mm == D("30")
        assert open_png(L.logo_png(logo)).mode == "RGB"

    def test_missing_file(self, tmp_path):
        with pytest.raises(L.LogoError, match="cannot be read"):
            L.logo_from_file(tmp_path / "missing.png")

    def test_logo_png_normalizes_raw_rgba(self):
        # e.g. an RGBA PNG written into the JSON file by hand
        logo = Logo(data=base64.b64encode(imgs.rgba_png()).decode())
        assert open_png(L.logo_png(logo)).mode == "RGB"

    def test_present(self):
        assert not Logo().present and not Logo(data="   ").present


class TestBox:
    def _logo(self, size, **kw) -> Logo:
        return L.logo_from_bytes(imgs.rgb_png(size=size), **kw)

    @pytest.mark.parametrize("requested,expected", [
        (D("5"), D("15")), (D("45"), D("45")), (D("200"), D("80")),
    ])
    def test_width_clamped(self, requested, expected):
        assert L.clamp_width(requested) == expected

    def test_wide_logo_keeps_width(self):
        w, h = L.box_mm(self._logo((1000, 100), position="left", width_mm=D("50")))
        assert w == D("50") and h == D("5")

    @pytest.mark.parametrize("position,max_h", [("left", D("26")), ("right", D("16"))])
    def test_tall_logo_limited_by_height(self, position, max_h):
        w, h = L.box_mm(self._logo((100, 100), position=position, width_mm=D("60")))
        assert h == max_h and w == max_h  # square → the width follows the height

    def test_aspect_ratio_preserved(self):
        w, h = L.box_mm(self._logo((300, 100), position="left", width_mm=D("72")))
        assert w / h == D("3")

    def test_unknown_position_uses_right_limit(self):
        _, h = L.box_mm(self._logo((100, 100), position="middle", width_mm=D("60")))
        assert h == D("16")


def test_invoice_json_with_logo_roundtrip(tmp_path):
    inv = Invoice(logo=L.logo_from_bytes(imgs.rgb_png(), filename="a.png", position="left",
                                         width_mm=D("33")))
    path = tmp_path / "r.json"
    inv.save(path)
    loaded = Invoice.load(path)
    assert loaded.logo == inv.logo and isinstance(loaded.logo.width_mm, D)


def test_old_json_without_logo():
    inv = Invoice.from_dict({"number": "A-1"})
    assert inv.logo == Logo() and not inv.logo.present
