"""Invoice line table and allowances/charges with live totals (German UI)."""

from decimal import Decimal as D

import pytest

from autoferd.model import AllowanceCharge, LineItem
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
