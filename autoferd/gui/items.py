"""Positionstabelle mit Live-Berechnung."""

from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..calc import Totals, line_net
from ..codes import UNITS, VAT_CATEGORIES, VAT_SHOWN
from ..model import LineItem, to_decimal
from ..pdf_render import fmt_money, fmt_number, fmt_rate
from .widgets import make_combo, set_combo

COLS = ["Bezeichnung *", "Beschreibung", "Art.-Nr.", "Menge", "Einheit", "Preis netto",
        "USt-Kategorie", "USt %", "Betrag netto"]
C_NAME, C_DESC, C_ID, C_QTY, C_UNIT, C_PRICE, C_CAT, C_RATE, C_NET = range(len(COLS))
NUMERIC = (C_QTY, C_PRICE, C_RATE)
INVALID = QBrush(QColor(255, 205, 205))


def _price_text(value: Decimal) -> str:
    text = fmt_number(value)
    if "," not in text:
        return text + ",00"
    whole, frac = text.split(",")
    return f"{whole},{frac:0<2}"


class ItemsWidget(QWidget):
    changed = Signal()

    def __init__(self, default_rate: str = "19", parent=None):
        super().__init__(parent)
        self.default_rate = default_rate
        self._updating = False
        lay = QVBoxLayout(self)

        self.table = QTableWidget(0, len(COLS))
        self.table.setHorizontalHeaderLabels(COLS)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(34)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(C_NAME, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(C_DESC, QHeaderView.ResizeMode.Stretch)
        for c, w in ((C_ID, 80), (C_QTY, 70), (C_UNIT, 140), (C_PRICE, 110), (C_CAT, 250),
                     (C_RATE, 60), (C_NET, 110)):
            self.table.setColumnWidth(c, w)
        self.table.itemChanged.connect(self._on_item_changed)
        lay.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        for text, slot in (("＋ Position", self.add_row), ("Duplizieren", self.duplicate_row),
                           ("Entfernen", self.remove_row), ("▲", lambda: self.move_row(-1)),
                           ("▼", lambda: self.move_row(1))):
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            buttons.addWidget(btn)
        buttons.addStretch(1)
        lay.addLayout(buttons)

        bottom = QHBoxLayout()
        self.reasons_box = QGroupBox("Befreiungsgründe (erscheinen auf der Rechnung)")
        self.reasons_form = QFormLayout(self.reasons_box)
        self.reason_edits: dict[str, QLineEdit] = {}
        for code, meta in VAT_CATEGORIES.items():
            if not meta["needs_reason"]:
                continue
            edit = QLineEdit()
            edit.setPlaceholderText(meta["default_reason"])
            edit.textChanged.connect(self.changed)
            self.reason_edits[code] = edit
            self.reasons_form.addRow(f"{code}:", edit)
        bottom.addWidget(self.reasons_box, 3)

        self.totals_box = QGroupBox("Summen")
        self.totals_label = QLabel()
        self.totals_label.setTextFormat(Qt.TextFormat.RichText)
        self.totals_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        tl = QVBoxLayout(self.totals_box)
        tl.addWidget(self.totals_label)
        bottom.addWidget(self.totals_box, 2)
        lay.addLayout(bottom)
        self._update_reason_visibility()

    # ---------------------------------------------------------------- Zeilen
    def add_row(self, item: LineItem | None = None) -> None:
        if item is None or isinstance(item, bool):
            item = LineItem(vat_rate=Decimal(self.default_rate))
        self._updating = True
        row = self.table.rowCount()
        self.table.insertRow(row)
        self._set_text(row, C_NAME, item.name)
        self._set_text(row, C_DESC, item.description)
        self._set_text(row, C_ID, item.item_id)
        self._set_text(row, C_QTY, fmt_number(item.quantity), right=True)
        self._set_text(row, C_PRICE, _price_text(item.unit_price), right=True)
        self._set_text(row, C_RATE, fmt_number(item.vat_rate), right=True)
        net = QTableWidgetItem()
        net.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
        net.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.table.setItem(row, C_NET, net)

        unit = make_combo(UNITS)
        set_combo(unit, item.unit)
        unit.currentIndexChanged.connect(self.changed)
        self.table.setCellWidget(row, C_UNIT, unit)
        cat = make_combo({k: v["label"].split(" – ", 1)[1].split(" (")[0]
                          for k, v in VAT_CATEGORIES.items()})
        cat.setToolTip("\n".join(v["label"] for v in VAT_CATEGORIES.values()))
        set_combo(cat, item.vat_category)
        cat.currentIndexChanged.connect(lambda _=None, c=cat: self._on_category(c))
        self.table.setCellWidget(row, C_CAT, cat)
        self._updating = False
        self._apply_category_rules(row)
        self.refresh()

    def duplicate_row(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        items = self.items(strict=False)
        self.add_row(items[row])

    def remove_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            self.refresh()

    def move_row(self, delta: int) -> None:
        row = self.table.currentRow()
        target = row + delta
        if row < 0 or not 0 <= target < self.table.rowCount():
            return
        items = self.items(strict=False)
        items[row], items[target] = items[target], items[row]
        self.set_items(items)
        self.table.selectRow(target)

    def set_items(self, items: list[LineItem]) -> None:
        self.table.setRowCount(0)
        for it in items:
            self.add_row(it)
        self.refresh()

    def set_reasons(self, reasons: dict[str, str]) -> None:
        for code, edit in self.reason_edits.items():
            edit.setText(reasons.get(code, ""))

    def reasons(self) -> dict[str, str]:
        return {c: e.text().strip() for c, e in self.reason_edits.items() if e.text().strip()}

    # ---------------------------------------------------------------- Lesen
    def items(self, strict: bool = True) -> list[LineItem]:
        """Liest alle Zeilen. Bei ``strict`` führen ungültige Zahlen zu ValueError."""
        out = []
        for row in range(self.table.rowCount()):
            values = {}
            for col, key in ((C_QTY, "quantity"), (C_PRICE, "unit_price"), (C_RATE, "vat_rate")):
                if col == C_RATE and self._text(row, col) == "–":  # Kategorie O: kein Satz
                    values[key] = Decimal("0")
                    continue
                try:
                    values[key] = to_decimal(self._text(row, col))
                except ValueError as exc:
                    if strict:
                        raise ValueError(f"Position {row + 1}: „{self._text(row, col)}“ ist "
                                         f"keine gültige Zahl ({COLS[col]}).") from exc
                    values[key] = Decimal("0")
            out.append(LineItem(
                name=self._text(row, C_NAME), description=self._text(row, C_DESC),
                item_id=self._text(row, C_ID),
                unit=self.table.cellWidget(row, C_UNIT).currentData(),
                vat_category=self.table.cellWidget(row, C_CAT).currentData(), **values,
            ))
        return out

    # ---------------------------------------------------------------- intern
    def _text(self, row: int, col: int) -> str:
        it = self.table.item(row, col)
        return it.text().strip() if it else ""

    def _set_text(self, row: int, col: int, text: str, right: bool = False) -> None:
        it = QTableWidgetItem(text)
        if right:
            it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.table.setItem(row, col, it)

    def _on_category(self, combo) -> None:
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, C_CAT) is combo:
                self._apply_category_rules(row)
        self.refresh()

    def _apply_category_rules(self, row: int) -> None:
        code = self.table.cellWidget(row, C_CAT).currentData()
        rate_item = self.table.item(row, C_RATE)
        fixed = VAT_CATEGORIES[code]["rate_fixed"]
        self._updating = True
        if code == "O":
            rate_item.setText("–")
            rate_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        elif fixed is not None:
            rate_item.setText(fmt_number(fixed))
            rate_item.setFlags(Qt.ItemFlag.ItemIsEnabled)
        else:
            if rate_item.text() in ("–", "0", ""):
                rate_item.setText(self.default_rate)
            rate_item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                               | Qt.ItemFlag.ItemIsEditable)
        self._updating = False
        self._update_reason_visibility()

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._updating:
            return
        self.refresh()

    def _update_reason_visibility(self) -> None:
        used = {self.table.cellWidget(r, C_CAT).currentData()
                for r in range(self.table.rowCount()) if self.table.cellWidget(r, C_CAT)}
        any_visible = False
        for code, edit in self.reason_edits.items():
            visible = code in used
            edit.setVisible(visible)
            self.reasons_form.labelForField(edit).setVisible(visible)
            any_visible |= visible
        self.reasons_box.setVisible(any_visible)

    def refresh(self) -> None:
        """Zeilenbeträge neu berechnen und ungültige Zahlen markieren."""
        self._updating = True
        for row in range(self.table.rowCount()):
            ok = True
            for col in NUMERIC:
                it = self.table.item(row, col)
                if col == C_RATE and it.text() == "–":
                    continue
                try:
                    to_decimal(it.text())
                    it.setBackground(QBrush())
                    it.setToolTip("")
                except ValueError:
                    it.setBackground(INVALID)
                    it.setToolTip("Keine gültige Zahl")
                    ok = False
            net_item = self.table.item(row, C_NET)
            if ok:
                item = self.items(strict=False)[row]
                net_item.setText(fmt_money(line_net(item)))
            else:
                net_item.setText("?")
        self._updating = False
        self._update_reason_visibility()
        self.changed.emit()

    def show_totals(self, totals: Totals | None, currency: str = "EUR") -> None:
        if totals is None:
            self.totals_label.setText("<i>Eingaben unvollständig</i>")
            return
        # wie im PDF: Umsatzsteuer nur bei Kategorien mit Steuerausweis (S/Z)
        vat_groups = [b for b in totals.breakdown if b.category in VAT_SHOWN]
        other = [b for b in totals.breakdown if b.category not in VAT_SHOWN]
        rows = []
        if vat_groups:
            rows.append(("Summe netto", fmt_money(totals.line_total, currency)))
            for b in vat_groups:
                rows.append((f"USt {fmt_rate(b.rate)} auf {fmt_money(b.basis, currency)}",
                             fmt_money(b.tax, currency)))
        for b in other:
            short = VAT_CATEGORIES[b.category]["short"]
            rows.append((f"<span style='color:#66788A'>davon {short} (ohne USt)</span>",
                         f"<span style='color:#66788A'>{fmt_money(b.basis, currency)}</span>"))
        rows.append(("<b>Gesamtbetrag</b>", f"<b>{fmt_money(totals.grand_total, currency)}</b>"))
        if totals.prepaid:
            rows.append(("Bereits gezahlt", fmt_money(-totals.prepaid, currency)))
            rows.append(("<b>Zahlbetrag</b>", f"<b>{fmt_money(totals.due_payable, currency)}</b>"))
        html = "<table cellspacing='4' width='100%'>" + "".join(
            f"<tr><td align='right'>{a}</td><td align='right'>&nbsp;&nbsp;{b}</td></tr>"
            for a, b in rows) + "</table>"
        self.totals_label.setText(html)
