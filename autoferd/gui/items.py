"""Invoice line table and document-level allowances/charges with live totals."""

from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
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

from ..calc import Totals, line_base, line_net
from ..codes import (
    COMMON_VAT_RATES,
    UNITS,
    VAT_CATEGORIES,
    VAT_SHOWN,
    default_exemption_reason,
)
from ..i18n import get_language, tr
from ..model import AllowanceCharge, LineItem, to_decimal
from ..pdf_render import fmt_money, fmt_rate
from .compat import emit
from .line_allowances import LineAllowanceDialog, summary
from .widgets import ALLOWANCE, CHARGE, edit_number, make_combo, set_combo

COL_LABELS = ["Name *", "Description", "Item no.", "Qty", "Unit", "Net price", "Per",
              "VAT category", "VAT %", "Allowance/charge", "Net amount"]
(C_NAME, C_DESC, C_ID, C_QTY, C_UNIT, C_PRICE, C_BASE, C_CAT, C_RATE, C_AC,
 C_NET) = range(len(COL_LABELS))
NUMERIC = (C_QTY, C_PRICE, C_BASE, C_RATE)
INVALID = QBrush(QColor(255, 205, 205))
NO_RATE = "–"   # shown instead of a rate for category O

AC_LABELS = ["Type", "Reason *", "Net amount", "VAT category", "VAT %"]
A_TYPE, A_REASON, A_AMOUNT, A_CAT, A_RATE = range(len(AC_LABELS))


def _lang() -> str:
    return get_language()


def _parse(text: str) -> Decimal:
    return to_decimal(text, lang=_lang())


def _number_text(value: Decimal) -> str:
    return edit_number(value)


def _price_text(value: Decimal) -> str:
    """Price with at least two decimals in the UI language, e.g. ``12,50`` / ``12.50``."""
    return edit_number(value, 2)


def _category_combo(code: str) -> QComboBox:
    combo = make_combo({k: v["label"].split(" – ", 1)[1].split(" (")[0]
                        for k, v in VAT_CATEGORIES.items()})
    combo.setToolTip("\n".join(tr(v["label"]) for v in VAT_CATEGORIES.values()))
    set_combo(combo, code)
    return combo


def _right(text: str) -> QTableWidgetItem:
    it = QTableWidgetItem(text)
    it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return it


def _apply_rate_rule(item: QTableWidgetItem, code: str, default_rate: str) -> None:
    """Lock or unlock the rate cell according to the VAT category."""
    fixed = VAT_CATEGORIES[code]["rate_fixed"]
    if code == "O":
        item.setText(NO_RATE)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled)
    elif fixed is not None:
        item.setText(_number_text(fixed))
        item.setFlags(Qt.ItemFlag.ItemIsEnabled)
    else:
        if item.text() in (NO_RATE, "0", ""):
            item.setText(default_rate)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
                      | Qt.ItemFlag.ItemIsEditable)


def _mark(item: QTableWidgetItem) -> bool:
    """Highlight a numeric cell that cannot be parsed; returns ``True`` if valid."""
    if item.text() == NO_RATE:
        return True
    try:
        _parse(item.text())
    except ValueError:
        item.setBackground(INVALID)
        item.setToolTip(tr("Not a valid number"))
        return False
    item.setBackground(QBrush())
    item.setToolTip("")
    return True


class AllowanceChargeTable(QGroupBox):
    """Document-level allowances (discounts) and charges (e.g. shipping), BG-20 / BG-21."""

    changed = Signal()

    def __init__(self, default_rate: str = "19", parent=None):
        super().__init__(tr("Allowances and charges on document level"), parent)
        self.default_rate = default_rate
        self._updating = False
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0, len(AC_LABELS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in AC_LABELS])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setMinimumHeight(110)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(A_REASON, QHeaderView.ResizeMode.Stretch)
        for c, w in ((A_TYPE, 130), (A_AMOUNT, 110), (A_CAT, 250), (A_RATE, 60)):
            self.table.setColumnWidth(c, w)
        self.table.itemChanged.connect(self._on_item_changed)
        lay.addWidget(self.table)
        buttons = QHBoxLayout()
        add_allowance = QPushButton(tr("＋ Allowance"))
        add_allowance.setToolTip(tr("e.g. discount or loyalty bonus"))
        add_allowance.clicked.connect(lambda: self.add_row(AllowanceCharge(
            is_charge=False, vat_rate=Decimal(self.default_rate))))
        add_charge = QPushButton(tr("＋ Charge"))
        add_charge.setToolTip(tr("e.g. shipping, packaging or a minimum order surcharge"))
        add_charge.clicked.connect(lambda: self.add_row(AllowanceCharge(
            is_charge=True, vat_rate=Decimal(self.default_rate))))
        remove = QPushButton(tr("Remove"))
        remove.clicked.connect(self.remove_row)
        for b in (add_allowance, add_charge, remove):
            buttons.addWidget(b)
        buttons.addStretch(1)
        lay.addLayout(buttons)

    def add_row(self, ac: AllowanceCharge) -> None:
        self._updating = True
        row = self.table.rowCount()
        self.table.insertRow(row)
        kind = QComboBox()
        kind.addItem(tr("Allowance"), ALLOWANCE)
        kind.addItem(tr("Charge"), CHARGE)
        set_combo(kind, CHARGE if ac.is_charge else ALLOWANCE)
        kind.currentIndexChanged.connect(self.changed)
        self.table.setCellWidget(row, A_TYPE, kind)
        self.table.setItem(row, A_REASON, QTableWidgetItem(ac.reason))
        self.table.setItem(row, A_AMOUNT, _right(_price_text(ac.amount)))
        self.table.setItem(row, A_RATE, _right(_number_text(ac.vat_rate)))
        cat = _category_combo(ac.vat_category)
        cat.currentIndexChanged.connect(lambda _=None, c=cat: self._on_category(c))
        self.table.setCellWidget(row, A_CAT, cat)
        _apply_rate_rule(self.table.item(row, A_RATE), ac.vat_category, self.default_rate)
        self._updating = False
        emit(self.changed)

    def remove_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            emit(self.changed)

    def apply_rate(self, rate: Decimal) -> None:
        """Set the VAT rate of all allowances/charges with category S."""
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, A_CAT).currentData() == "S":
                self.table.item(row, A_RATE).setText(_number_text(rate))
        emit(self.changed)

    def set_values(self, values: list[AllowanceCharge]) -> None:
        self.table.setRowCount(0)
        for ac in values:
            self.add_row(ac)

    def values(self, strict: bool = True) -> list[AllowanceCharge]:
        out = []
        for row in range(self.table.rowCount()):
            numbers = {}
            for col, key in ((A_AMOUNT, "amount"), (A_RATE, "vat_rate")):
                text = self.table.item(row, col).text().strip()
                if col == A_RATE and text == NO_RATE:
                    numbers[key] = Decimal("0")
                    continue
                try:
                    numbers[key] = _parse(text)
                except ValueError as exc:
                    if strict:
                        raise ValueError(tr("Allowance/charge {n}: “{text}” is not a "
                                            "valid number ({column}).", n=row + 1, text=text,
                                            column=tr(AC_LABELS[col]))) from exc
                    numbers[key] = Decimal("0")
            out.append(AllowanceCharge(
                is_charge=self.table.cellWidget(row, A_TYPE).currentData() == CHARGE,
                reason=self.table.item(row, A_REASON).text().strip(),
                vat_category=self.table.cellWidget(row, A_CAT).currentData(), **numbers))
        return out

    def categories(self) -> set[str]:
        return {self.table.cellWidget(r, A_CAT).currentData()
                for r in range(self.table.rowCount()) if self.table.cellWidget(r, A_CAT)}

    def _on_category(self, combo) -> None:
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, A_CAT) is combo:
                self._updating = True
                _apply_rate_rule(self.table.item(row, A_RATE), combo.currentData(),
                                 self.default_rate)
                self._updating = False
        emit(self.changed)

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._updating:
            return
        if item.column() in (A_AMOUNT, A_RATE):
            self._updating = True
            _mark(item)
            self._updating = False
        emit(self.changed)


class ItemsWidget(QWidget):
    changed = Signal()
    rate_applied = Signal(str)   # default rate applied to all lines (as plain number text)

    def __init__(self, default_rate: str = "19", parent=None):
        super().__init__(parent)
        self._updating = False
        self._rate_country = "DE"
        lay = QVBoxLayout(self)

        # default VAT rate for new lines, allowances and charges
        rate_row = QHBoxLayout()
        rate_label = QLabel(tr("Default VAT rate for new lines:"))
        self.rate_combo = QComboBox()
        self.rate_combo.setEditable(True)
        self.rate_combo.setMinimumWidth(90)
        self.rate_combo.setToolTip(tr("Used for new lines, allowances and charges with VAT "
                                      "category S. Saved with the invoice and in templates."))
        self.rate_combo.editTextChanged.connect(self._on_default_rate)
        apply_rate = QPushButton(tr("Apply to all lines and prepayments"))
        apply_rate.setToolTip(tr("Set the VAT rate of all lines, allowances, charges and "
                                 "prepayments with category S to the default rate"))
        apply_rate.clicked.connect(self.apply_default_rate)
        self.apply_rate_button = apply_rate
        rate_row.addWidget(rate_label)
        rate_row.addWidget(self.rate_combo)
        rate_row.addWidget(QLabel("%"))
        rate_row.addWidget(apply_rate)
        rate_row.addStretch(1)
        lay.addLayout(rate_row)

        self.table = QTableWidget(0, len(COL_LABELS))
        self.table.setHorizontalHeaderLabels([tr(c) for c in COL_LABELS])
        self.table.horizontalHeaderItem(C_BASE).setToolTip(
            tr("Base quantity (BT-149): the net price applies to this quantity, e.g. 100 for "
               "a price per 100 percent"))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setDefaultSectionSize(34)
        hdr = self.table.horizontalHeader()
        hdr.setSectionResizeMode(C_NAME, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(C_DESC, QHeaderView.ResizeMode.Stretch)
        for c, w in ((C_ID, 75), (C_QTY, 60), (C_UNIT, 130), (C_PRICE, 95), (C_BASE, 45),
                     (C_CAT, 225), (C_RATE, 55), (C_AC, 185), (C_NET, 105)):
            self.table.setColumnWidth(c, w)
        self.table.itemChanged.connect(self._on_item_changed)
        self.table.setMinimumHeight(180)
        lay.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        for text, slot in ((tr("＋ Line"), self.add_row), (tr("Duplicate"), self.duplicate_row),
                           (tr("Remove"), self.remove_row), ("▲", lambda: self.move_row(-1)),
                           ("▼", lambda: self.move_row(1))):
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            buttons.addWidget(btn)
        buttons.addStretch(1)
        lay.addLayout(buttons)

        self.allowances = AllowanceChargeTable(default_rate)
        self.set_rate_options("DE")
        self.default_rate = default_rate
        self.allowances.changed.connect(self._on_allowances_changed)
        lay.addWidget(self.allowances)

        bottom = QHBoxLayout()
        self.reasons_box = QGroupBox(tr("Exemption reasons (shown on the invoice)"))
        self.reasons_form = QFormLayout(self.reasons_box)
        self.reason_edits: dict[str, QLineEdit] = {}
        for code, meta in VAT_CATEGORIES.items():
            if not meta["needs_reason"]:
                continue
            edit = QLineEdit()
            edit.textChanged.connect(self.changed)
            self.reason_edits[code] = edit
            self.reasons_form.addRow(f"{code}:", edit)
        self.set_seller_country("DE")
        bottom.addWidget(self.reasons_box, 3)

        self.totals_box = QGroupBox(tr("Totals"))
        self.totals_label = QLabel()
        self.totals_label.setTextFormat(Qt.TextFormat.RichText)
        self.totals_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        self.totals_label.setMinimumHeight(self.totals_label.fontMetrics().height() * 9)
        tl = QVBoxLayout(self.totals_box)
        tl.addWidget(self.totals_label)
        bottom.addWidget(self.totals_box, 2)
        lay.addLayout(bottom)
        self._update_reason_visibility()

    # ---------------------------------------------------------------- default VAT rate
    @property
    def default_rate(self) -> str:
        """Default VAT rate as text (falls back to the first suggested rate if invalid)."""
        value = self.default_vat_rate()
        if value is None:
            return self.rate_combo.itemText(0) or "19"
        return format(value.normalize(), "f")

    @default_rate.setter
    def default_rate(self, value: str | Decimal) -> None:
        text = _number_text(Decimal(str(value))) if str(value).strip() else ""
        self.rate_combo.setEditText(text)

    def default_vat_rate(self) -> Decimal | None:
        """The entered default rate, or ``None`` if the input is not a valid rate."""
        try:
            value = _parse(self.rate_combo.currentText())
        except ValueError:
            return None
        return value if Decimal("0") <= value < Decimal("100") else None

    def set_rate_options(self, country: str) -> None:
        """Offer the usual rates of the seller's country; keep a custom default rate."""
        old_standard = COMMON_VAT_RATES.get(self._rate_country, ["19"])[0]
        current = self.rate_combo.currentText()
        self._rate_country = country
        rates = COMMON_VAT_RATES.get(country, ["19", "7", "0"])
        self.rate_combo.blockSignals(True)
        self.rate_combo.clear()
        for rate in rates:
            self.rate_combo.addItem(_number_text(Decimal(rate)))
        uncustomised = not current or current == _number_text(Decimal(old_standard))
        self.rate_combo.setEditText(_number_text(Decimal(rates[0])) if uncustomised
                                    else current)
        self.rate_combo.blockSignals(False)
        self._on_default_rate()

    def apply_default_rate(self) -> None:
        """Set the rate of every line and document-level allowance/charge with category S
        to the default rate; :attr:`rate_applied` tells others (e.g. the prepayments)."""
        rate = self.default_vat_rate()
        if rate is None:
            return
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, C_CAT).currentData() == "S":
                self.table.item(row, C_RATE).setText(_number_text(rate))
        self.allowances.apply_rate(rate)
        self.refresh()
        emit(self.rate_applied, str(rate))

    def _on_default_rate(self, *_args) -> None:
        valid = self.default_vat_rate() is not None
        self.rate_combo.setStyleSheet("" if valid else "color: #d00;")
        self.allowances.default_rate = self.default_rate
        emit(self.changed)

    def set_seller_country(self, country: str, invoice_language: str | None = None) -> None:
        """Show the default exemption reasons that apply to the seller's country."""
        for code, edit in self.reason_edits.items():
            edit.setPlaceholderText(tr(default_exemption_reason(code, country),
                                       invoice_language))

    # ---------------------------------------------------------------- rows
    def add_row(self, item: LineItem | None = None) -> None:
        if item is None or isinstance(item, bool):
            item = LineItem(vat_rate=Decimal(self.default_rate))
        self._updating = True
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, C_NAME, QTableWidgetItem(item.name))
        self.table.setItem(row, C_DESC, QTableWidgetItem(item.description))
        self.table.setItem(row, C_ID, QTableWidgetItem(item.item_id))
        self.table.setItem(row, C_QTY, _right(_number_text(item.quantity)))
        self.table.setItem(row, C_PRICE, _right(_price_text(item.unit_price)))
        self.table.setItem(row, C_BASE, _right(_number_text(item.base_quantity)))
        self.table.setItem(row, C_RATE, _right(_number_text(item.vat_rate)))
        net = QTableWidgetItem()
        net.setFlags(Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled)
        net.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.table.setItem(row, C_NET, net)
        ac_button = QPushButton()
        ac_button.setFlat(True)
        ac_button.setToolTip(tr("Allowances (e.g. discount) and charges of this line"))
        ac_button.values = list(item.allowances_charges)
        ac_button.clicked.connect(lambda _=False, b=ac_button: self._edit_line_allowances(b))
        self.table.setCellWidget(row, C_AC, ac_button)

        unit = make_combo(UNITS)
        set_combo(unit, item.unit)
        unit.currentIndexChanged.connect(self.changed)
        self.table.setCellWidget(row, C_UNIT, unit)
        cat = _category_combo(item.vat_category)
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

    def set_allowances_charges(self, values: list[AllowanceCharge]) -> None:
        self.allowances.set_values(values)

    def allowances_charges(self, strict: bool = True) -> list[AllowanceCharge]:
        return self.allowances.values(strict=strict)

    def set_reasons(self, reasons: dict[str, str]) -> None:
        for code, edit in self.reason_edits.items():
            edit.setText(reasons.get(code, ""))

    def reasons(self) -> dict[str, str]:
        return {c: e.text().strip() for c, e in self.reason_edits.items() if e.text().strip()}

    # ---------------------------------------------------------------- reading
    def items(self, strict: bool = True) -> list[LineItem]:
        """Read all rows. With ``strict``, invalid numbers raise ValueError."""
        out = []
        for row in range(self.table.rowCount()):
            values = {}
            for col, key in ((C_QTY, "quantity"), (C_PRICE, "unit_price"),
                             (C_BASE, "base_quantity"), (C_RATE, "vat_rate")):
                if col == C_RATE and self._text(row, col) == NO_RATE:  # category O: no rate
                    values[key] = Decimal("0")
                    continue
                try:
                    values[key] = _parse(self._text(row, col))
                except ValueError as exc:
                    if strict:
                        raise ValueError(tr("Line {n}: “{text}” is not a valid number "
                                            "({column}).", n=row + 1, text=self._text(row, col),
                                            column=tr(COL_LABELS[col]))) from exc
                    values[key] = Decimal("0")
            out.append(LineItem(
                name=self._text(row, C_NAME), description=self._text(row, C_DESC),
                item_id=self._text(row, C_ID),
                unit=self.table.cellWidget(row, C_UNIT).currentData(),
                vat_category=self.table.cellWidget(row, C_CAT).currentData(),
                allowances_charges=list(self.table.cellWidget(row, C_AC).values), **values,
            ))
        return out

    def _edit_line_allowances(self, button: QPushButton) -> None:
        row = next(r for r in range(self.table.rowCount())
                   if self.table.cellWidget(r, C_AC) is button)
        item = self.items(strict=False)[row]
        dialog = LineAllowanceDialog(self, button.values, line_base(item), item.name)
        if dialog.exec():
            button.values = dialog.values
            self.refresh()

    # ---------------------------------------------------------------- internal
    def _text(self, row: int, col: int) -> str:
        it = self.table.item(row, col)
        return it.text().strip() if it else ""

    def _on_category(self, combo) -> None:
        for row in range(self.table.rowCount()):
            if self.table.cellWidget(row, C_CAT) is combo:
                self._apply_category_rules(row)
        self.refresh()

    def _apply_category_rules(self, row: int) -> None:
        code = self.table.cellWidget(row, C_CAT).currentData()
        self._updating = True
        _apply_rate_rule(self.table.item(row, C_RATE), code, self.default_rate)
        self._updating = False
        self._update_reason_visibility()

    def _on_item_changed(self, item: QTableWidgetItem) -> None:
        if self._updating:
            return
        self.refresh()

    def _on_allowances_changed(self) -> None:
        self._update_reason_visibility()
        emit(self.changed)

    def _update_reason_visibility(self) -> None:
        used = {self.table.cellWidget(r, C_CAT).currentData()
                for r in range(self.table.rowCount()) if self.table.cellWidget(r, C_CAT)}
        used |= self.allowances.categories()
        any_visible = False
        for code, edit in self.reason_edits.items():
            visible = code in used
            edit.setVisible(visible)
            self.reasons_form.labelForField(edit).setVisible(visible)
            any_visible |= visible
        self.reasons_box.setVisible(any_visible)

    def refresh(self) -> None:
        """Recalculate line amounts and highlight invalid numbers."""
        self._updating = True
        items = self.items(strict=False)
        for row, item in enumerate(items):
            ok = all([_mark(self.table.item(row, col)) for col in NUMERIC])
            net_item = self.table.item(row, C_NET)
            net_item.setText(fmt_money(line_net(item), lang=_lang()) if ok else "?")
            button = self.table.cellWidget(row, C_AC)
            button.setText(summary(button.values, line_base(item)))
        self._updating = False
        self._update_reason_visibility()
        emit(self.changed)

    def show_totals(self, totals: Totals | None, currency: str = "EUR") -> None:
        if totals is None:
            self.totals_label.setText(f"<i>{tr('Input incomplete')}</i>")
            return
        lang = _lang()

        def money(value: Decimal) -> str:
            return fmt_money(value, currency, lang)

        # as in the PDF: VAT only for categories that state VAT (S/Z)
        vat_groups = [b for b in totals.breakdown if b.category in VAT_SHOWN]
        other = [b for b in totals.breakdown if b.category not in VAT_SHOWN]
        muted = "<span style='color:#66788A'>{}</span>"
        rows = []
        if totals.allowance_total or totals.charge_total:
            rows.append((tr("Total of lines"), money(totals.line_total)))
            if totals.allowance_total:
                rows.append((tr("Allowances"), money(-totals.allowance_total)))
            if totals.charge_total:
                rows.append((tr("Charges"), money(totals.charge_total)))
        if vat_groups:
            rows.append((tr("Net total"), money(totals.tax_basis_total)))
            for b in vat_groups:
                rows.append((tr("{label} on {amount}",
                                label=f"{tr('VAT')} {fmt_rate(b.rate, lang)}",
                                amount=money(b.basis)), money(b.tax)))
        for b in other:
            short = tr(VAT_CATEGORIES[b.category]["short"])
            rows.append((muted.format(tr("of which {category} (no VAT)", category=short)),
                         muted.format(money(b.basis))))
        rows.append((f"<b>{tr('Total amount')}</b>", f"<b>{money(totals.grand_total)}</b>"))
        if totals.prepaid:
            rows.append((tr("Already paid"), money(-totals.prepaid)))
            rows.append((f"<b>{tr('Amount due')}</b>", f"<b>{money(totals.due_payable)}</b>"))
        html = "<table cellspacing='4' width='100%'>" + "".join(
            f"<tr><td align='right'>{a}</td><td align='right'>&nbsp;&nbsp;{b}</td></tr>"
            for a, b in rows) + "</table>"
        self.totals_label.setText(html)
