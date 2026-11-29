"""Editor for the allowances (e.g. discounts) and charges of a single invoice line."""

from __future__ import annotations

from decimal import Decimal

from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from ..calc import line_ac_amount
from ..i18n import get_language, tr
from ..model import LineAllowanceCharge, to_decimal
from ..pdf_render import fmt_money, fmt_number, fmt_rate
from .widgets import ALLOWANCE, CHARGE, set_combo

LABELS = ["Type", "Percent", "Amount", "Reason *"]
L_TYPE, L_PERCENT, L_AMOUNT, L_REASON = range(len(LABELS))


def summary(values: list[LineAllowanceCharge], base: Decimal) -> str:
    """Short text for the lines table, e.g. ``-10 % Rabatt`` or ``2 entries``."""
    if not values:
        return "–"
    if len(values) > 1:
        return tr("{n} entries", n=len(values))
    ac = values[0]
    lang = get_language()
    sign = "+" if ac.is_charge else "-"
    if ac.percent:
        text = f"{sign}{fmt_rate(ac.percent, lang)}"
    else:
        text = f"{sign}{fmt_money(line_ac_amount(ac, base), lang=lang)}"
    return f"{text} {ac.reason.strip()}".strip()


class LineAllowanceDialog(QDialog):
    """Edit the allowances and charges of one line; the result is in :attr:`values`."""

    def __init__(self, parent, values: list[LineAllowanceCharge], base: Decimal,
                 line_name: str = ""):
        super().__init__(parent)
        self.setWindowTitle(tr("Allowances and charges of the line"))
        self.base = base
        self.values: list[LineAllowanceCharge] = list(values)
        lay = QVBoxLayout(self)
        hint = QLabel(tr("{name} – quantity × price: {amount}. Enter a percentage or a fixed "
                         "amount.", name=line_name or tr("Line"),
                         amount=fmt_money(base, lang=get_language())))
        hint.setWordWrap(True)
        hint.setObjectName("Hint")
        lay.addWidget(hint)

        self.table = QTableWidget(0, len(LABELS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in LABELS])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.horizontalHeader().setSectionResizeMode(L_REASON,
                                                           QHeaderView.ResizeMode.Stretch)
        for col, width in ((L_TYPE, 130), (L_PERCENT, 80), (L_AMOUNT, 100)):
            self.table.setColumnWidth(col, width)
        lay.addWidget(self.table)

        buttons = QHBoxLayout()
        add_allowance = QPushButton(tr("＋ Allowance"))
        add_allowance.clicked.connect(
            lambda: self.add_row(LineAllowanceCharge(False, reason=tr("Discount"))))
        add_charge = QPushButton(tr("＋ Charge"))
        add_charge.clicked.connect(lambda: self.add_row(LineAllowanceCharge(True)))
        remove = QPushButton(tr("Remove"))
        remove.clicked.connect(self.remove_row)
        for b in (add_allowance, add_charge, remove):
            buttons.addWidget(b)
        buttons.addStretch(1)
        lay.addLayout(buttons)

        box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok
                               | QDialogButtonBox.StandardButton.Cancel)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        lay.addWidget(box)
        for ac in self.values:
            self.add_row(ac)
        self.resize(620, 300)

    def add_row(self, ac: LineAllowanceCharge) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        kind = QComboBox()
        kind.addItem(tr("Allowance"), ALLOWANCE)
        kind.addItem(tr("Charge"), CHARGE)
        set_combo(kind, CHARGE if ac.is_charge else ALLOWANCE)
        self.table.setCellWidget(row, L_TYPE, kind)
        lang = get_language()
        self.table.setItem(row, L_PERCENT,
                           QTableWidgetItem(fmt_number(ac.percent, lang) if ac.percent else ""))
        self.table.setItem(row, L_AMOUNT,
                           QTableWidgetItem(fmt_number(ac.amount, lang) if ac.amount else ""))
        self.table.setItem(row, L_REASON, QTableWidgetItem(ac.reason))

    def remove_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)

    def read(self) -> list[LineAllowanceCharge]:
        """Read the table (raises ValueError for invalid numbers)."""
        out = []
        for row in range(self.table.rowCount()):
            numbers = {}
            for col, key in ((L_PERCENT, "percent"), (L_AMOUNT, "amount")):
                text = self.table.item(row, col).text().strip()
                try:
                    numbers[key] = to_decimal(text, lang=get_language())
                except ValueError as exc:
                    raise ValueError(tr("Row {n}: “{text}” is not a valid number "
                                        "({column}).", n=row + 1, text=text,
                                        column=tr(LABELS[col]))) from exc
            out.append(LineAllowanceCharge(
                is_charge=self.table.cellWidget(row, L_TYPE).currentData() == CHARGE,
                reason=self.table.item(row, L_REASON).text().strip(), **numbers))
        return out

    def accept(self) -> None:
        try:
            self.values = self.read()
        except ValueError as exc:
            QMessageBox.warning(self, tr("Allowances and charges of the line"), str(exc))
            return
        super().accept()
