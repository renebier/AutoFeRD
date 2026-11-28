"""Hauptfenster: Formular ↔ Modell, Prüfung, Vorlage, Dateien, Export."""

from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

import pytest

from autoferd.model import Invoice
from autoferd.samples import SAMPLES, sample_at, sample_reverse_charge, sample_xrechnung


@pytest.mark.parametrize("name", list(SAMPLES))
def test_populate_collect_roundtrip(window, name):
    inv = SAMPLES[name]()
    window.populate(inv)
    got = window.collect()
    if not inv.payment_reference:
        inv.payment_reference = inv.number  # Standard: Verwendungszweck = Rechnungsnummer
    assert got == inv


def test_service_period_mode(window):
    window.populate(sample_reverse_charge())
    assert window.mode_group.checkedId() == 1
    assert not window.delivery_date.isEnabled() and window.period_start.isEnabled()
    window.mode_group.button(2).setChecked(True)
    inv = window.collect()
    assert inv.delivery_date is None and inv.period_start is None


def test_invalid_prepaid_raises(window):
    window.populate(sample_at())
    window.prepaid.setText("viel")
    with pytest.raises(ValueError, match="Bereits gezahlt"):
        window.collect()
    assert window.collect(strict=False).prepaid_amount == D("0")


def test_live_totals_in_status_bar(window, qapp):
    window.populate(sample_at())
    window._update_live()
    assert "Brutto 13.935,00 €" in window.total_label.text()
    window.items.table.item(0, 3).setText("x")
    window._update_live()
    assert "unvollständig" in window.total_label.text()


def test_profile_label(window):
    from autoferd.gui.widgets import set_combo

    set_combo(window.profile, "XRECHNUNG")
    assert window.buyer_ref_label.text() == "Leitweg-ID *"
    set_combo(window.profile, "EN16931")
    assert "Käuferreferenz" in window.buyer_ref_label.text()


def test_seller_country_sets_default_rate(window):
    from autoferd.gui.widgets import set_combo

    set_combo(window.seller_form.fields["address.country"], "AT")
    assert window.items.default_rate == "20"
    set_combo(window.seller_form.fields["address.country"], "DE")
    assert window.items.default_rate == "19"


def test_due_days(window):
    window.issue_date.setDate(window.issue_date.date().fromString("2026-03-01", "yyyy-MM-dd"))
    window.due_days.setValue(30)
    window._apply_due_days()
    assert window.due_date.value() == date(2026, 3, 31)


def test_new_invoice_defaults(window):
    window.new_invoice(confirm=False)
    inv = window.collect(strict=False)
    assert inv.number == f"RE-{date.today().year}-0001"
    assert inv.issue_date == date.today() and inv.due_date == date.today() + timedelta(days=14)
    assert window.items.table.rowCount() == 1


def test_number_continues_after_export(window):
    window.settings.setValue("last_number", "RE-2026-0041")
    window.new_invoice(confirm=False)
    assert window.number.text() == "RE-2026-0042"


def test_template_save_and_load(window):
    window.populate(sample_at())
    window.save_template()
    window.new_invoice(confirm=False)
    assert window.seller_form.value() == sample_at().seller
    assert window.bank_form.value() == sample_at().bank
    window.seller_form.fields["name"].setText("Überschrieben")
    window.load_template()
    assert window.seller_form.value().name == "Alpen Consulting GmbH"


def test_broken_template_ignored(window):
    window.settings.setValue("template", "{kein json")
    assert window._read_template() is None


def test_run_check_ok(window):
    window.populate(sample_xrechnung())
    report = window.run_check()
    assert report is not None and not report.has_errors
    assert window.check_summary.text().startswith("✔")
    assert "XRECHNUNG" in window.check_summary.text()
    assert window.tabs.currentIndex() == 4


def test_run_check_errors_and_navigation(window):
    from autoferd.gui.main_window import TAB_BUYER

    window.populate(sample_at())
    window.buyer_form.fields["vat_id"].setText("")
    report = window.run_check()
    assert report.has_errors and window.check_summary.text().startswith("✖")
    items = [window.findings.topLevelItem(i) for i in range(window.findings.topLevelItemCount())]
    target = next(i for i in items if i.text(1) == "AT-11-j")
    window._goto_finding(target)
    assert window.tabs.currentIndex() == TAB_BUYER


def test_goto_item_finding_selects_row(window):
    from autoferd.gui.main_window import TAB_ITEMS

    window.populate(sample_at())
    window.items.table.item(1, 0).setText("")
    window.run_check()
    items = [window.findings.topLevelItem(i) for i in range(window.findings.topLevelItemCount())]
    window._goto_finding(next(i for i in items if i.text(1) == "BT-153"))
    assert window.tabs.currentIndex() == TAB_ITEMS
    assert window.items.table.currentRow() == 1


def test_save_and_open_roundtrip(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    target = tmp_path / "meine-rechnung"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    window.populate(sample_at())
    assert window.save_invoice_as()
    saved = target.with_suffix(".json")
    assert saved.exists() and Invoice.load(saved).number == sample_at().number
    assert window.windowTitle().startswith("meine-rechnung.json")

    window.number.setText("GEÄNDERT")
    window._update_live()
    assert " *" in window.windowTitle()  # ungespeicherte Änderung

    window._saved_json = None
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a, **k: (str(saved), ""))
    window.open_invoice()
    assert window.number.text() == sample_at().number and window.path == saved


def test_create_pdf_and_export_xml(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    from autoferd.validate import validate_pdf

    monkeypatch.setattr(QMessageBox, "exec", lambda self: 0)
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        lambda *a, **k: (str(tmp_path / "out"), ""))
    window.populate(sample_at())
    window.create_pdf()
    pdf = tmp_path / "out.pdf"
    assert pdf.exists() and not validate_pdf(pdf).has_errors
    assert window.settings.value("last_number") == sample_at().number

    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        lambda *a, **k: (str(tmp_path / "x.xml"), ""))
    window.export_xml()
    assert (tmp_path / "x.xml").read_bytes().startswith(b"<?xml")


def test_create_pdf_blocked_on_errors(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog, QMessageBox

    warned = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warned.append(a))
    monkeypatch.setattr(QFileDialog, "getSaveFileName",
                        lambda *a, **k: pytest.fail("Speicherdialog darf nicht erscheinen"))
    window.populate(sample_at())
    window.number.setText("")
    window.create_pdf()
    assert warned and not list(Path(tmp_path).glob("*.pdf"))


def test_check_existing_pdf(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    from autoferd.builder import build_to_file

    build_to_file(sample_at(), tmp_path / "a.pdf")
    monkeypatch.setattr(QFileDialog, "getOpenFileName",
                        lambda *a, **k: (str(tmp_path / "a.pdf"), ""))
    window.check_existing_pdf()
    assert window.check_summary.text().startswith("✔")
    assert window.findings.topLevelItem(0).text(1) == "OK"


def test_confirm_discard_cancel_keeps_window(window, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    window.populate(sample_at())
    window._mark_saved()
    window.number.setText("anders")
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a, **k: QMessageBox.StandardButton.Cancel)
    assert window._confirm_discard() is False
    monkeypatch.setattr(QMessageBox, "question",
                        lambda *a, **k: QMessageBox.StandardButton.Discard)
    assert window._confirm_discard() is True


def test_next_number():
    from autoferd.gui.main_window import next_number

    assert next_number("RE-2026-0007") == "RE-2026-0008"
    assert next_number("2026/99") == "2026/100"
    assert next_number("R-0099-X") == "R-0100-X"
    assert next_number("A") == "A-1"
