"""Invoice line table and allowances/charges with live totals (German UI)."""

from decimal import Decimal as D

import pytest

from autoferd.model import AllowanceCharge, LineAllowanceCharge, LineItem
from autoferd.samples import sample_de, sample_direct_debit, sample_reverse_charge


@pytest.fixture
def items(qapp):
    from autoferd.gui.items import ItemsWidget

    return ItemsWidget()


def cols():
    from autoferd.gui import items as mod

    return mod


def test_set_and_read_items(items):
    data = sample_de().items
    items.set_items(data)
    assert items.items() == data
    assert items.table.rowCount() == 3


def test_net_amount_column(items):
    items.set_items(sample_de().items)
    m = cols()
    assert items.table.item(0, m.C_NET).text() == "995,00 €"
    assert items.table.item(1, m.C_NET).text() == "332,50 €"


def test_add_row_uses_default_rate(items):
    items.default_rate = "20"
    items.add_row()
    item = items.items()[0]
    assert item.vat_rate == D("20") and item.vat_category == "S" and item.unit == "C62"


def test_german_number_input(items):
    m = cols()
    items.add_row()
    items.table.item(0, m.C_QTY).setText("1.000,5")
    items.table.item(0, m.C_PRICE).setText("2,25")
    item = items.items()[0]
    assert item.quantity == D("1000.5") and item.unit_price == D("2.25")
    assert items.table.item(0, m.C_NET).text() == "2.251,13 €"


def test_invalid_number_marked_and_strict_raises(items):
    m = cols()
    items.add_row()
    items.table.item(0, m.C_QTY).setText("lots")
    assert items.table.item(0, m.C_QTY).toolTip() == "Keine gültige Zahl"
    assert items.table.item(0, m.C_NET).text() == "?"
    with pytest.raises(ValueError, match="Position 1"):
        items.items()
    assert items.items(strict=False)[0].quantity == D("0")


@pytest.mark.parametrize("category,rate_text,editable", [
    ("S", "19", True), ("Z", "0", False), ("E", "0", False), ("AE", "0", False),
    ("K", "0", False), ("G", "0", False), ("O", "–", False),
])
def test_category_rules(items, category, rate_text, editable):
    from PySide6.QtCore import Qt

    from autoferd.gui.widgets import set_combo

    m = cols()
    items.add_row()
    set_combo(items.table.cellWidget(0, m.C_CAT), category)
    rate = items.table.item(0, m.C_RATE)
    assert rate.text() == rate_text
    assert bool(rate.flags() & Qt.ItemFlag.ItemIsEditable) is editable
    read = items.items()[0]
    assert read.vat_category == category
    assert read.vat_rate == (D("19") if category == "S" else D("0"))


def test_back_to_standard_restores_default_rate(items):
    from autoferd.gui.widgets import set_combo

    m = cols()
    items.add_row()
    set_combo(items.table.cellWidget(0, m.C_CAT), "E")
    set_combo(items.table.cellWidget(0, m.C_CAT), "S")
    assert items.table.item(0, m.C_RATE).text() == "19"


def test_reason_fields_follow_used_categories(items):
    items.set_items(sample_reverse_charge().items)
    assert not items.reasons_box.isHidden()
    assert not items.reason_edits["AE"].isHidden()
    assert items.reason_edits["E"].isHidden()
    items.set_items(sample_de().items)
    assert items.reasons_box.isHidden()


def test_reasons_roundtrip(items):
    items.set_reasons({"E": "Steuerfrei § 4 Nr. 14", "AE": ""})
    assert items.reasons() == {"E": "Steuerfrei § 4 Nr. 14"}


def test_remove_duplicate_move(items):
    data = [LineItem("A", quantity=D("1"), unit_price=D("1")),
            LineItem("B", quantity=D("2"), unit_price=D("2"))]
    items.set_items(data)
    items.table.selectRow(0)
    items.duplicate_row()
    assert [i.name for i in items.items()] == ["A", "B", "A"]
    items.table.selectRow(2)
    items.move_row(-1)
    assert [i.name for i in items.items()] == ["A", "A", "B"]
    items.move_row(-5)  # out of range – no change
    items.table.selectRow(0)
    items.remove_row()
    assert [i.name for i in items.items()] == ["A", "B"]


def test_actions_without_selection_are_noops(items):
    items.set_items([LineItem("A")])
    items.table.setCurrentCell(-1, -1)
    items.duplicate_row()
    items.remove_row()
    items.move_row(1)
    assert len(items.items()) == 1


def test_totals_display(items):
    from autoferd.calc import compute

    inv = sample_de()
    items.show_totals(compute(inv))
    html = items.totals_label.text()
    assert "1.665,12 €" in html and "USt 19 %" in html and "USt 7 %" in html
    items.show_totals(None)
    assert "unvollständig" in items.totals_label.text()


def test_changed_signal(items):
    calls = []
    items.changed.connect(lambda: calls.append(1))
    items.add_row()
    assert calls


def test_english_number_format(items):
    from autoferd.i18n import set_language

    set_language("en")
    m = cols()
    items.add_row()
    items.table.item(0, m.C_QTY).setText("1,000.5")
    items.table.item(0, m.C_PRICE).setText("2.25")
    assert items.items()[0].quantity == D("1000.5")
    assert items.table.item(0, m.C_NET).text() == "€2,251.13"


class TestAllowancesCharges:
    def test_roundtrip(self, items):
        data = sample_direct_debit().allowances_charges
        items.set_allowances_charges(data)
        assert items.allowances_charges() == data
        assert items.allowances.table.rowCount() == 2

    def test_add_buttons(self, items):
        from PySide6.QtWidgets import QPushButton

        buttons = {b.text(): b for b in items.allowances.findChildren(QPushButton)}
        buttons["＋ Nachlass"].click()
        buttons["＋ Zuschlag"].click()
        got = items.allowances_charges(strict=False)
        assert [ac.is_charge for ac in got] == [False, True]
        assert all(ac.vat_rate == D("19") for ac in got)

    def test_invalid_amount(self, items):
        from autoferd.gui.items import A_AMOUNT, INVALID

        items.set_allowances_charges([AllowanceCharge(False, D("5"), "Rabatt")])
        cell = items.allowances.table.item(0, A_AMOUNT)
        cell.setText("abc")
        assert cell.background() == INVALID
        with pytest.raises(ValueError, match="Nachlass/Zuschlag 1"):
            items.allowances_charges()
        assert items.allowances_charges(strict=False)[0].amount == D("0")

    def test_category_rules(self, items):
        from autoferd.gui.items import A_CAT, A_RATE
        from autoferd.gui.widgets import set_combo

        items.set_allowances_charges([AllowanceCharge(True, D("5"), "Pfand")])
        set_combo(items.allowances.table.cellWidget(0, A_CAT), "O")
        assert items.allowances.table.item(0, A_RATE).text() == "–"
        assert items.allowances_charges()[0].vat_rate == D("0")

    def test_category_shows_reason_field(self, items):
        items.set_items(sample_de().items)
        items.set_allowances_charges([AllowanceCharge(True, D("5"), "x", "E")])
        assert not items.reason_edits["E"].isHidden()

    def test_remove(self, items):
        items.set_allowances_charges(sample_direct_debit().allowances_charges)
        items.allowances.table.selectRow(0)
        items.allowances.remove_row()
        assert [ac.is_charge for ac in items.allowances_charges()] == [True]

    def test_totals_show_allowances(self, items):
        from autoferd.calc import compute

        items.show_totals(compute(sample_direct_debit()))
        html = items.totals_label.text()
        assert "Nachlässe" in html and "Zuschläge" in html and "Summe Positionen" in html


def test_reason_placeholder_follows_seller_country(items):
    items.set_seller_country("AT", "de")
    assert "UStG" in items.reason_edits["E"].placeholderText()
    assert "§ 6 Abs. 1 Z 27" in items.reason_edits["E"].placeholderText()
    items.set_seller_country("DE", "en")
    assert items.reason_edits["E"].placeholderText().startswith("VAT exempt small business")


class TestDefaultRate:
    def test_new_lines_use_default_rate(self, items):
        items.rate_combo.setEditText("7")
        items.add_row()
        assert items.items()[0].vat_rate == D("7")
        assert items.allowances.default_rate == "7"

    def test_apply_to_all_lines(self, items):
        items.set_items(sample_de().items)
        items.rate_combo.setEditText("7")
        items.apply_default_rate()
        assert [i.vat_rate for i in items.items()] == [D("7"), D("7"), D("7")]

    def test_apply_skips_categories_without_rate(self, items):
        items.set_items(sample_reverse_charge().items)
        items.rate_combo.setEditText("7")
        items.apply_default_rate()
        assert items.items()[0].vat_rate == D("0")

    def test_invalid_rate_marked_and_ignored(self, items):
        items.rate_combo.setEditText("abc")
        assert "d00" in items.rate_combo.styleSheet()
        assert items.default_vat_rate() is None and items.default_rate == "19"
        items.apply_default_rate()          # no-op
        items.rate_combo.setEditText("150")
        assert items.default_vat_rate() is None

    def test_country_change_keeps_custom_rate(self, items):
        items.set_rate_options("AT")
        assert items.default_rate == "20"           # not customised → follows the country
        assert [items.rate_combo.itemText(i) for i in range(items.rate_combo.count())] == \
            ["20", "13", "10", "0"]
        items.rate_combo.setEditText("13")
        items.set_rate_options("DE")
        assert items.default_rate == "13"           # customised → kept


class TestLineAllowancesGui:
    def test_summary_column_and_net(self, items):
        from autoferd.gui.items import C_AC, C_NET

        data = sample_de().items
        data[0].allowances_charges = [LineAllowanceCharge(False, D("10"), reason="Rabatt")]
        items.set_items(data)
        assert items.table.cellWidget(0, C_AC).text() == "-10 % Rabatt"
        assert items.table.cellWidget(1, C_AC).text() == "–"
        assert items.table.item(0, C_NET).text() == "895,50 €"
        assert items.items() == data

    def test_dialog_edit(self, items, monkeypatch):
        from autoferd.gui import items as mod
        from autoferd.gui.line_allowances import L_AMOUNT, L_PERCENT, L_REASON

        items.set_items(sample_de().items)

        def fake_exec(dialog):
            assert dialog.base == D("995.00")
            dialog.add_row(LineAllowanceCharge(False))
            dialog.table.item(0, L_PERCENT).setText("12,5")
            dialog.table.item(0, L_REASON).setText("Sonderrabatt")
            dialog.add_row(LineAllowanceCharge(True))
            dialog.table.item(1, L_AMOUNT).setText("10")
            dialog.table.item(1, L_REASON).setText("Verpackung")
            dialog.accept()
            return True

        monkeypatch.setattr(mod.LineAllowanceDialog, "exec", fake_exec)
        items.table.cellWidget(0, mod.C_AC).click()
        got = items.items()[0].allowances_charges
        assert got == [LineAllowanceCharge(False, D("12.5"), D("0"), "Sonderrabatt"),
                       LineAllowanceCharge(True, D("0"), D("10"), "Verpackung")]
        assert items.table.cellWidget(0, mod.C_AC).text() == "2 Einträge"

    def test_dialog_rejects_invalid_number(self, qapp, monkeypatch):
        from PySide6.QtWidgets import QMessageBox

        from autoferd.gui.line_allowances import L_PERCENT, LineAllowanceDialog

        warnings = []
        monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
        dialog = LineAllowanceDialog(None, [LineAllowanceCharge(False, D("5"), reason="x")],
                                     D("100"))
        dialog.table.item(0, L_PERCENT).setText("viel")
        dialog.accept()
        assert warnings and "Zeile 1" in warnings[0] and dialog.result() == 0
        dialog.remove_row()                 # nothing selected – no-op

    def test_duplicate_keeps_line_allowances(self, items):
        data = sample_de().items[:1]
        data[0].allowances_charges = [LineAllowanceCharge(False, D("5"), reason="x")]
        items.set_items(data)
        items.table.selectRow(0)
        items.duplicate_row()
        assert items.items()[1].allowances_charges == data[0].allowances_charges


def test_summary_texts(qapp):
    from autoferd.gui.line_allowances import summary

    assert summary([], D("10")) == "–"
    assert summary([LineAllowanceCharge(True, amount=D("2.5"), reason="Fracht")], D("10")) == \
        "+2,50 € Fracht"


@pytest.mark.parametrize("lang,value", [("de", "1000"), ("de", "1234.5"), ("en", "1000"),
                                        ("en", "1234567.25")])
def test_large_numbers_roundtrip(items, lang, value):
    """Input fields must not use thousands separators: "1.000" would be read as 1 (de)."""
    from autoferd.i18n import set_language

    set_language(lang)
    item = LineItem("x", quantity=D(value), unit_price=D(value), base_quantity=D(value))
    items.set_items([item])
    got = items.items()[0]
    assert (got.quantity, got.unit_price, got.base_quantity) == (D(value),) * 3


def test_edit_number_format():
    from autoferd.gui.widgets import edit_number
    from autoferd.i18n import set_language

    assert edit_number(D("33750")) == "33750" and edit_number(D("33750"), 2) == "33750,00"
    assert edit_number(D("12.5")) == "12,5" and edit_number(D("0.335"), 2) == "0,335"
    set_language("en")
    assert edit_number(D("1234.5"), 2) == "1234.50"
