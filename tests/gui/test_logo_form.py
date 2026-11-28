"""Logo handling in the user interface."""

from decimal import Decimal as D

import pytest

from autoferd.model import Logo
from autoferd.samples import sample_at, sample_small_business
from tests import logo_images


@pytest.fixture
def form(qapp):
    from autoferd.gui.widgets import LogoForm

    return LogoForm()


def test_empty_state(form):
    assert form.value().data == "" and form.preview.text() == "Kein Logo"
    assert not form.remove_button.isEnabled() and not form.width.isEnabled()


def test_load_file_shows_preview(form, tmp_path):
    path = tmp_path / "firma.png"
    path.write_bytes(logo_images.rgba_png())
    changed = []
    form.changed.connect(lambda: changed.append(1))
    form.load_file(str(path))
    assert changed and form.value().present and form.value().filename == "firma.png"
    assert not form.preview.pixmap().isNull()
    assert "400 × 200 px" in form.info.text()
    assert form.remove_button.isEnabled()


def test_set_value_roundtrip(form):
    logo = sample_at().logo
    form.set_value(logo)
    assert form.value() == logo


def test_width_clamped_and_unknown_position(form):
    logo = sample_at().logo
    logo.width_mm, logo.position = D("500"), "mitte"
    form.set_value(logo)
    value = form.value()
    assert value.width_mm == D("80") and value.position == "right"


def test_clear(form):
    form.set_value(sample_at().logo)
    form.clear()
    assert not form.value().present and form.preview.text() == "Kein Logo"


def test_invalid_data_shown(form):
    form.set_value(Logo(data="kaputt!!"))
    assert form.preview.text() == "Logo ungültig" and "beschädigt" in form.info.text()


def test_choose_file_invalid_warns(form, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    bad = tmp_path / "logo.png"
    bad.write_text("kein bild")
    warnings = []
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(bad), ""))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    form.choose_file()
    assert warnings and "nicht unterstützt" in warnings[0]
    assert not form.value().present


def test_window_collects_logo_and_template(window):
    from autoferd.templates import create_template

    window.populate(sample_at())
    assert window.collect().logo == sample_at().logo
    store = window.template_store
    store.save(create_template(window.collect(), "Alpen", ["absender"]))
    store.set_default("Alpen")
    window.populate(sample_small_business())
    assert not window.collect().logo.present
    window.new_invoice(confirm=False)
    assert window.collect(strict=False).logo == sample_at().logo


def test_preview_pdf(window, monkeypatch):
    from autoferd.validate import validate_pdf

    window.populate(sample_at())
    window.number.setText("Vorschau/Test 1")
    path = window.preview_pdf(open_file=False)
    assert path is not None and path.exists() and "Vorschau_Test_1" in path.name
    assert not validate_pdf(path).has_errors
    path.unlink()
