"""Positionstabelle mit Live-Berechnung."""

from decimal import Decimal as D

import pytest

from autoferd.model import LineItem
from autoferd.samples import sample_de, sample_reverse_charge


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
    items.table.item(0, m.C_QTY).setText("viel")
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
    items.move_row(-5)  # außerhalb – keine Änderung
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
