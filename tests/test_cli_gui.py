from decimal import Decimal as D

import pytest

from autoferd.__main__ import main
from autoferd.samples import SAMPLES, sample_at


def test_cli_roundtrip(tmp_path, capsys):
    js, pdf = tmp_path / "r.json", tmp_path / "r.pdf"
    assert main(["sample", "1", "-o", str(js)]) == 0
    assert main(["build", str(js), "-o", str(pdf), "--xml", str(tmp_path / "r.xml")]) == 0
    assert pdf.exists() and (tmp_path / "r.xml").exists()
    assert main(["validate", str(pdf)]) == 0
    assert main(["validate", str(js)]) == 0


def test_cli_build_invalid(tmp_path):
    inv = sample_at()
    inv.number = ""
    js = tmp_path / "bad.json"
    inv.save(js)
    assert main(["build", str(js), "-o", str(tmp_path / "bad.pdf")]) == 2


# ------------------------------------------------------------------ GUI (headless)
QtWidgets = pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)


@pytest.fixture
def window(tmp_path):
    from PySide6.QtCore import QSettings

    from autoferd.gui.main_window import MainWindow

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    w = MainWindow(settings=QSettings(str(tmp_path / "s.ini"), QSettings.Format.IniFormat))
    w._saved_json = None  # Rückfragen vermeiden
    yield w
    w._saved_json = None
    w.close()
    app.processEvents()


@pytest.mark.parametrize("name", list(SAMPLES))
def test_gui_populate_collect_roundtrip(window, name):
    inv = SAMPLES[name]()
    window.populate(inv)
    got = window.collect()
    if not inv.payment_reference:
        inv.payment_reference = inv.number  # GUI setzt Rechnungsnummer als Verwendungszweck
    assert got == inv


def test_gui_invalid_number_detected(window):
    window.populate(sample_at())
    window.items.table.item(0, 3).setText("abc")
    with pytest.raises(ValueError):
        window.collect()
    assert window.collect(strict=False).items[0].quantity == D("0")


def test_gui_check_and_template(window, tmp_path):
    window.populate(sample_at())
    report = window.run_check()
    assert report is not None and not report.has_errors
    assert "Keine Fehler" in window.check_summary.text()
    window.save_template()
    window.new_invoice(confirm=False)
    assert window.seller_form.value().name == "Alpen Consulting GmbH"
    assert window.items.default_rate == "20"


def test_next_number():
    from autoferd.gui.main_window import next_number

    assert next_number("RE-2026-0007") == "RE-2026-0008"
    assert next_number("2026/99") == "2026/100"
    assert next_number("A") == "A-1"
