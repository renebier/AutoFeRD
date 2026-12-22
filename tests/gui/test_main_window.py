"""Main window: form ↔ model, validation, templates, files, export (German UI)."""

from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path

import pytest

from autoferd.model import Invoice
from autoferd.samples import (
    SAMPLES,
    sample_at,
    sample_de,
    sample_direct_debit,
    sample_reverse_charge,
    sample_xrechnung,
)


@pytest.mark.parametrize("name", list(SAMPLES))
def test_populate_collect_roundtrip(window, name):
    inv = SAMPLES[name]()
    window.populate(inv)
    got = window.collect()
    if not inv.payment_reference:
        inv.payment_reference = inv.number  # default: payment reference = invoice number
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
    window.prepaid.setText("lots")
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


def test_run_check_ok(window):
    window.populate(sample_xrechnung())
    report = window.run_check()
    assert report is not None and not report.has_errors
    assert window.check_summary.text().startswith("✔")
    assert "XRECHNUNG" in window.check_summary.text()
    from autoferd.gui.main_window import TAB_CHECK

    assert window.tabs.currentIndex() == TAB_CHECK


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


def test_company_law_fields_roundtrip_and_goto(window):
    from autoferd.gui.main_window import TAB_SELLER

    inv = sample_de()
    inv.seller.supervisory_board_chair = "Dr. Max Rat"
    window.populate(inv)
    collected = window.collect().seller
    assert (collected.managing_directors, collected.register_court,
            collected.supervisory_board_chair) == (
        "Erika Mustermann, Max Beispiel", "Amtsgericht Berlin-Charlottenburg", "Dr. Max Rat")
    assert "managing_directors" not in window.buyer_form.fields
    window.seller_form.fields["managing_directors"].setText("")
    window.run_check()
    items = [window.findings.topLevelItem(i) for i in range(window.findings.topLevelItemCount())]
    window._goto_finding(next(i for i in items if i.text(1) == "AF-95"))
    assert window.tabs.currentIndex() == TAB_SELLER


def test_save_and_open_roundtrip(window, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QFileDialog

    target = tmp_path / "my-invoice"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    window.populate(sample_at())
    assert window.save_invoice_as()
    saved = target.with_suffix(".json")
    assert saved.exists() and Invoice.load(saved).number == sample_at().number
    assert window.windowTitle().startswith("my-invoice.json")

    window.number.setText("CHANGED")
    window._update_live()
    assert " *" in window.windowTitle()  # unsaved change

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
                        lambda *a, **k: pytest.fail("the save dialog must not appear"))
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
    window.number.setText("other")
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


def test_direct_debit_fields_visible_only_for_direct_debit(window):
    from autoferd.gui.widgets import set_combo

    window.show()
    window.populate(sample_at())
    assert window.direct_debit_box.isHidden() and window.creditor_id.isHidden()
    set_combo(window.payment_means, "59")
    assert not window.direct_debit_box.isHidden() and not window.creditor_id.isHidden()


def test_direct_debit_fields_dropped_for_credit_transfer(window):
    from autoferd.gui.widgets import set_combo

    window.populate(sample_direct_debit())
    set_combo(window.payment_means, "58")
    inv = window.collect()
    assert inv.mandate_reference == inv.creditor_id == inv.debtor_iban == ""


def test_new_fields_roundtrip(window):
    inv = sample_direct_debit()
    inv.language = "en"
    window.populate(inv)
    got = window.collect()
    assert got.allowances_charges == inv.allowances_charges and got.ship_to == inv.ship_to
    assert got.cash_discount_percent == D("2") and got.cash_discount_days == 10
    assert got.language == "en" and got.mandate_reference == inv.mandate_reference


def test_delivery_address_off_gives_empty_party(window):
    window.populate(sample_direct_debit())
    window.ship_to_form.setChecked(False)
    assert window.collect().ship_to.is_empty


def test_invalid_discount_raises(window):
    window.populate(sample_at())
    window.discount_percent.setText("x")
    with pytest.raises(ValueError, match="Skonto"):
        window.collect()


def test_discount_days_ignored_without_percent(window):
    window.populate(sample_at())
    window.discount_days.setValue(10)
    assert window.collect().cash_discount_days == 0


def test_goto_allowance_finding(window):
    from autoferd.gui.items import A_REASON
    from autoferd.gui.main_window import TAB_ITEMS

    window.populate(sample_direct_debit())
    window.items.allowances.table.item(1, A_REASON).setText("")
    window.run_check()
    items = [window.findings.topLevelItem(i) for i in range(window.findings.topLevelItemCount())]
    window._goto_finding(next(i for i in items if i.text(1) == "BR-38"))
    assert window.tabs.currentIndex() == TAB_ITEMS
    assert window.items.allowances.table.currentRow() == 1


def test_ui_language_setting(window, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    shown = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: shown.append(a[2]))
    window.set_ui_language("en")
    assert window.settings.value("ui_language") == "en"
    assert shown == ["The user interface language will change the next time AutoFERD is "
                     "started."]
    window.set_ui_language("de")
    assert len(shown) == 1  # already the active language: no message


def test_german_labels(window):
    assert window.tabs.tabText(0) == "1 · Rechnungssteller"
    assert window.menuBar().actions()[0].text() == "&Datei"


def test_english_window(english_window):
    win = english_window
    assert win.tabs.tabText(0) == "1 · Seller"
    assert win.menuBar().actions()[0].text() == "&File"
    win.populate(sample_at())
    win._update_live()
    assert "Gross €13,935.00" in win.total_label.text()
    from autoferd.gui.items import C_NET

    assert win.items.table.item(0, C_NET).text() == "€11,200.00"
    assert win.prepaid.text() == ""
    win.prepaid.setText("1,000.50")
    assert win.collect().prepaid_amount == D("1000.50")


def test_english_check_summary(english_window):
    english_window.populate(sample_xrechnung())
    english_window.run_check()
    assert english_window.check_summary.text().startswith("✔ No errors")


def test_safe_file_name():
    from autoferd.gui.main_window import _safe_name

    assert _safe_name("RE/2026:01") == "RE_2026_01"
    assert _safe_name("  ") in ("invoice", "rechnung")


def test_default_vat_rate_roundtrip(window):
    from decimal import Decimal

    inv = sample_at()
    window.populate(inv)
    assert window.items.default_rate == "20" and window.collect().default_vat_rate is None
    window.items.rate_combo.setEditText("10")
    assert window.collect().default_vat_rate == Decimal("10")
    inv.default_vat_rate = Decimal("13")
    window.populate(inv)
    assert window.items.default_rate == "13"
    window.populate(sample_at())                  # back to the country standard
    assert window.items.default_rate == "20"


def test_default_vat_rate_from_template(window):
    from decimal import Decimal

    from autoferd.samples import sample_de
    from autoferd.templates import create_template

    inv = sample_de()
    inv.default_vat_rate = Decimal("7")
    window.template_store.save(create_template(inv, "Buchhandel", ["seller"]))
    window.template_store.set_default("Buchhandel")
    window.new_invoice(confirm=False)
    assert window.items.default_rate == "7"
    assert window.collect(strict=False).items[0].vat_rate == Decimal("7")


class TestPrepaymentsGui:
    def test_roundtrip_and_gross_column(self, window):
        from autoferd.gui.prepayments import P_GROSS
        from autoferd.samples import sample_final_invoice

        inv = sample_final_invoice()
        window.populate(inv)
        assert window.collect().prepayments == inv.prepayments
        assert window.prepayments.table.item(0, P_GROSS).text() == "24.966,66 €"
        window._update_live()
        assert "912.175,00 €" in window.header_total.text()

    def test_add_remove_and_default_rate(self, window):
        from PySide6.QtWidgets import QPushButton

        window.populate(sample_at())
        window.items.rate_combo.setEditText("10")
        buttons = {b.text(): b for b in window.prepayments.findChildren(QPushButton)}
        buttons["＋ Anzahlung"].click()
        pre = window.collect(strict=False).prepayments
        assert len(pre) == 1 and pre[0].vat_rate == D("10") and pre[0].payment_date is None
        window.prepayments.table.selectRow(0)
        buttons["Entfernen"].click()
        assert window.collect().prepayments == []

    def test_missing_issue_date_stays_empty(self, window):
        from autoferd.samples import sample_final_invoice

        inv = sample_final_invoice()
        inv.prepayments[0].issue_date = None
        window.populate(inv)
        assert window.collect().prepayments[0].issue_date is None

    def test_fixed_rate_category_locks_rate(self, window):
        from PySide6.QtCore import Qt

        from autoferd.gui.prepayments import P_CAT, P_GROSS, P_RATE
        from autoferd.gui.widgets import set_combo
        from autoferd.samples import sample_final_invoice

        window.populate(sample_final_invoice())
        table = window.prepayments.table
        set_combo(table.cellWidget(0, P_CAT), "Z")
        assert table.item(0, P_RATE).text() == "0"
        assert not table.item(0, P_RATE).flags() & Qt.ItemFlag.ItemIsEditable
        pre = window.collect().prepayments[0]
        assert pre.vat_rate == 0 and table.item(0, P_GROSS).text().startswith("23.333,33")
        set_combo(table.cellWidget(0, P_CAT), "S")
        assert table.item(0, P_RATE).flags() & Qt.ItemFlag.ItemIsEditable

    def test_currency_of_loaded_invoice_is_kept(self, window):
        inv = sample_at()
        inv.currency = "CHF"
        window.populate(inv)
        assert window.collect().currency == "CHF"
        window.populate(sample_at())
        assert window.collect().currency == "EUR"

    def test_invalid_net_amount(self, window):
        from autoferd.gui.prepayments import P_NET
        from autoferd.samples import sample_final_invoice

        window.populate(sample_final_invoice())
        window.prepayments.table.item(1, P_NET).setText("viel")
        with pytest.raises(ValueError, match="Anzahlung 2"):
            window.collect()
        assert window.collect(strict=False).prepayments[1].net_amount == D("0")

    def test_goto_prepayment_finding(self, window):
        from autoferd.gui.main_window import TAB_INVOICE
        from autoferd.gui.prepayments import P_NUMBER
        from autoferd.samples import sample_final_invoice

        window.populate(sample_final_invoice())
        window.prepayments.table.item(2, P_NUMBER).setText("")
        window.run_check()
        items = [window.findings.topLevelItem(i)
                 for i in range(window.findings.topLevelItemCount())]
        window._goto_finding(next(i for i in items if i.text(1) == "BT-25"))
        assert window.tabs.currentIndex() == TAB_INVOICE
        assert window.prepayments.table.currentRow() == 2


def test_apply_default_rate_everywhere(window):
    """The default VAT rate is applied to lines, allowances/charges and prepayments (S)."""
    from autoferd.model import AllowanceCharge, LineItem, Prepayment
    from autoferd.samples import sample_final_invoice

    inv = sample_final_invoice()
    inv.items.append(LineItem("Export", quantity=D("1"), unit_price=D("10"), vat_category="G",
                              vat_rate=D("0")))
    inv.allowances_charges = [AllowanceCharge(True, D("5"), "Versand", "S", D("7"))]
    inv.prepayments.append(Prepayment("AZ-99/26", None, None, D("100"), "E", D("0")))
    window.populate(inv)
    window.items.rate_combo.setEditText("19")
    window.items.apply_rate_button.click()
    got = window.collect()
    assert [i.vat_rate for i in got.items] == [D("19"), D("0")]
    assert [ac.vat_rate for ac in got.allowances_charges] == [D("19")]
    assert {p.vat_rate for p in got.prepayments[:-1]} == {D("19")}
    assert got.prepayments[-1].vat_rate == D("0")          # category E is left alone
