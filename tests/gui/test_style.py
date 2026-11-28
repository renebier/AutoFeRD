"""Erscheinungsbild: Stylesheet, Symbole, Kopfbanner, Prüfbanner."""

import io

from PIL import Image

from autoferd.branding import ICO_SIZES, icon_png, write_ico
from autoferd.samples import sample_at, sample_de


def test_icon_png_sizes():
    for size in (16, 64, 256):
        img = Image.open(io.BytesIO(icon_png(size)))
        assert img.size == (size, size) and img.mode == "RGBA"
        assert img.getpixel((0, 0))[3] == 0  # abgerundete, transparente Ecke


def test_write_ico(tmp_path):
    path = write_ico(tmp_path / "sub" / "app.ico")
    assert path.read_bytes()[:4] == b"\x00\x00\x01\x00"  # ICO-Kennung
    with Image.open(path) as ico:
        assert set(ico.info["sizes"]) >= {(n, n) for n in ICO_SIZES}


def test_apply_style(qapp):
    from autoferd.gui.style import ACCENT, app_icon, apply_style, primary_icon

    apply_style(qapp)
    assert "#Header" in qapp.styleSheet() and "down-arrow" in qapp.styleSheet()
    assert qapp.palette().highlight().color().name().upper() == ACCENT
    assert not qapp.windowIcon().isNull()
    assert not app_icon().isNull() and len(app_icon().availableSizes()) >= 5
    assert not primary_icon().isNull()


def test_arrow_assets_created(qapp):
    from autoferd.gui.style import _arrow_rules, _asset_dir

    rules = _arrow_rules()
    for name in ("down.png", "up.png", "down-disabled.png"):
        assert (_asset_dir() / name).is_file() and name in rules


def test_header_shows_live_totals(window):
    window.populate(sample_at())
    window._update_live()
    assert window.header_total.text() == "13.935,00 €"
    assert window.header_profile.text() == "Profil EN 16931"
    assert "2026-AT-0042" in window.header_number.text()
    assert "Tiroler Bau KG" in window.header_number.toolTip()
    window.items.table.item(0, 3).setText("viel")
    window._update_live()
    assert window.header_total.text() == "–"


def test_header_shows_due_amount_with_prepayment(window):
    inv = sample_de()
    inv.prepaid_amount = inv.prepaid_amount + 100
    window.populate(inv)
    window._update_live()
    assert window.header_total.text() == "1.565,12 €"


def test_check_banner_state(window):
    window.populate(sample_de())
    window.run_check()
    assert window.check_summary.property("state") == "ok"
    window.number.setText("")
    window.run_check()
    assert window.check_summary.property("state") == "error"


def test_primary_actions_marked(window):
    assert window.create_button.objectName() == "Primary"
    from PySide6.QtWidgets import QToolBar, QToolButton

    toolbar = window.findChild(QToolBar)
    names = [b.objectName() for b in toolbar.findChildren(QToolButton)]
    assert "PrimaryTool" in names
