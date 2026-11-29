"""Table of prepayment invoices that are deducted in a final invoice (BG-3, BT-113)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..calc import prepayment_amounts
from ..codes import VAT_CATEGORIES
from ..i18n import get_language, tr
from ..model import Prepayment, to_decimal
from ..pdf_render import fmt_money
from .compat import emit
from .widgets import OptionalDate, edit_number, make_combo, set_combo

LABELS = ["Invoice no. *", "Invoice date", "Payment date", "Net amount", "VAT category",
          "VAT %", "Gross"]
P_NUMBER, P_DATE, P_PAID, P_NET, P_CAT, P_RATE, P_GROSS = range(len(LABELS))


class PrepaymentTable(QGroupBox):
    """Prepayment invoices (German: Anzahlungen / Abschlagsrechnungen) of a final invoice."""

    changed = Signal()

    def __init__(self, default_rate: str = "19", parent=None):
        super().__init__(tr("Prepayments deducted (final invoice)"), parent)
        self.default_rate = default_rate
        self._updating = False
        lay = QVBoxLayout(self)
        hint = QLabel(tr("List the prepayment invoices of this order. Their net amount and VAT "
                         "are deducted and listed on the invoice; the XML references them."))
        hint.setWordWrap(True)
        hint.setObjectName("Hint")
        lay.addWidget(hint)
        self.table = QTableWidget(0, len(LABELS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in LABELS])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setMinimumHeight(140)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(P_NUMBER, QHeaderView.ResizeMode.Stretch)
        for col, width in ((P_DATE, 150), (P_PAID, 150), (P_NET, 110), (P_CAT, 230),
                           (P_RATE, 55), (P_GROSS, 115)):
            self.table.setColumnWidth(col, width)
        self.table.itemChanged.connect(self._on_item_changed)
        lay.addWidget(self.table)
        buttons = QHBoxLayout()
        add = QPushButton(tr("＋ Prepayment"))
        add.clicked.connect(lambda: self.add_row(Prepayment(
            issue_date=date.today(), vat_rate=Decimal(self.default_rate))))
        remove = QPushButton(tr("Remove"))
        remove.clicked.connect(self.remove_row)
        buttons.addWidget(add)
        buttons.addWidget(remove)
        buttons.addStretch(1)
        lay.addLayout(buttons)

    # ------------------------------------------------------------------ rows
    def add_row(self, pre: Prepayment) -> None:
        self._updating = True
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, P_NUMBER, QTableWidgetItem(pre.number))
        issued = OptionalDate("")  # optional (BT-26): an empty date stays empty
        issued.check.setToolTip(tr("Invoice date"))
        issued.set_value(pre.issue_date)
        issued.changed.connect(self._changed)
        self.table.setCellWidget(row, P_DATE, issued)
        paid = OptionalDate("")
        paid.check.setToolTip(tr("Paid on"))
        paid.set_value(pre.payment_date)
        paid.changed.connect(self._changed)
        self.table.setCellWidget(row, P_PAID, paid)
        net = QTableWidgetItem(edit_number(pre.net_amount, 2) if pre.net_amount else "")
        net.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.table.setItem(row, P_NET, net)
        self.table.setItem(row, P_RATE, QTableWidgetItem(edit_number(pre.vat_rate)))
        gross = QTableWidgetItem()
        gross.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
        gross.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.table.setItem(row, P_GROSS, gross)
        category = make_combo({k: v["label"].split(" – ", 1)[1].split(" (")[0]
                               for k, v in VAT_CATEGORIES.items()})
        set_combo(category, pre.vat_category)
        category.currentIndexChanged.connect(self._changed)
        self.table.setCellWidget(row, P_CAT, category)
        self._updating = False
        self._changed()

    def remove_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            self._changed()

    def apply_rate(self, rate: Decimal) -> None:
        """Set the VAT rate of all prepayments whose category takes a rate (S)."""
        self._updating = True
        for row in range(self.table.rowCount()):
            if _rate_editable(self.table.cellWidget(row, P_CAT).currentData()):
                self.table.item(row, P_RATE).setText(edit_number(rate))
        self._updating = False
        self._changed()

    def set_values(self, values: list[Prepayment]) -> None:
        self.table.setRowCount(0)
        for pre in values:
            self.add_row(pre)
        self._changed()

    def values(self, strict: bool = True) -> list[Prepayment]:
        """Read the table. With ``strict``, invalid numbers raise ValueError."""
        out = []
        lang = get_language()
        for row in range(self.table.rowCount()):
            numbers = {}
            for col, key in ((P_NET, "net_amount"), (P_RATE, "vat_rate")):
                text = self.table.item(row, col).text().strip()
                try:
                    numbers[key] = to_decimal(text, lang=lang)
                except ValueError as exc:
                    if strict:
                        raise ValueError(tr("Prepayment {n}: “{text}” is not a valid "
                                            "number ({column}).", n=row + 1, text=text,
                                            column=tr(LABELS[col]))) from exc
                    numbers[key] = Decimal("0")
            out.append(Prepayment(
                number=self.table.item(row, P_NUMBER).text().strip(),
                issue_date=self.table.cellWidget(row, P_DATE).value(),
                payment_date=self.table.cellWidget(row, P_PAID).value(),
                vat_category=self.table.cellWidget(row, P_CAT).currentData(), **numbers))
        return out

    # ------------------------------------------------------------------ internal
    def _on_item_changed(self, _item) -> None:
        if not self._updating:
            self._changed()

    def _changed(self, *_args) -> None:
        """Update the gross column and notify listeners."""
        if self._updating:
            return
        self._updating = True
        lang = get_language()
        for row in range(self.table.rowCount()):
            self._lock_rate(row)
        for row, pre in enumerate(self.values(strict=False)):
            self.table.item(row, P_GROSS).setText(
                fmt_money(prepayment_amounts(pre).gross, lang=lang) if pre.net_amount else "")
        self._updating = False
        emit(self.changed)

    def _lock_rate(self, row: int) -> None:
        """Categories with a fixed rate (Z, E, AE, K, G) or none (O) show 0 / nothing."""
        category = self.table.cellWidget(row, P_CAT).currentData()
        item = self.table.item(row, P_RATE)
        editable = _rate_editable(category)
        flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled
        item.setFlags(flags | Qt.ItemFlag.ItemIsEditable if editable else flags)
        if not editable:
            fixed = VAT_CATEGORIES.get(category, {}).get("rate_fixed")
            item.setText(edit_number(fixed) if fixed is not None else "")


def _rate_editable(category: str) -> bool:
    return VAT_CATEGORIES.get(category, {}).get("rate_fixed") is None and category != "O"
