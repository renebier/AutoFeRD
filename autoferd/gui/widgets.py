"""Reusable form widgets of the user interface."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from html import escape

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .. import logo as logo_mod
from ..codes import COUNTRIES
from ..design import PLACEHOLDERS, is_valid_color
from ..i18n import get_language, tr
from ..model import DEFAULT_ACCENT, Address, BankAccount, Design, Logo, Party
from .compat import emit

# Item data of the allowance/charge type selectors. Strings instead of Python bools:
# PySide6 mishandles the reference count of True/False stored as item data, which can
# crash the interpreter at exit ("bool_dealloc: deallocating True or False").
ALLOWANCE = "allowance"
CHARGE = "charge"


def edit_number(value: Decimal, min_decimals: int = 0) -> str:
    """Number for an input field in the UI language, **without** thousands separators.

    Thousands separators would be ambiguous when the text is parsed again: German
    ``1.000`` without a comma is read as 1.0 (see :func:`autoferd.model.to_decimal`).
    """
    text = format(Decimal(value).normalize(), "f")
    if "." in text:
        whole, frac = text.split(".")
    else:
        whole, frac = text, ""
    frac = frac.ljust(min_decimals, "0")
    sep = "," if get_language() == "de" else "."
    return f"{whole}{sep}{frac}" if frac else whole


def to_qdate(value: date) -> QDate:
    return QDate(value.year, value.month, value.day)


def from_qdate(value: QDate) -> date:
    return date(value.year(), value.month(), value.day())


def make_date_edit(value: date | None = None) -> QDateEdit:
    edit = QDateEdit()
    edit.setCalendarPopup(True)
    edit.setDisplayFormat("dd.MM.yyyy" if get_language() == "de" else "yyyy-MM-dd")
    edit.setDate(to_qdate(value or date.today()))
    return edit


def make_combo(options: dict[str, str], show_code: bool = True) -> QComboBox:
    """Combo box of code-list entries; labels are translated into the UI language."""
    combo = QComboBox()
    for code, label in options.items():
        text = tr(label)
        combo.addItem(f"{code} – {text}" if show_code else text, code)
    return combo


def set_combo(combo: QComboBox, code: str) -> None:
    idx = combo.findData(code)
    if idx >= 0:
        combo.setCurrentIndex(idx)


class OptionalDate(QWidget):
    """Date field with a "specify" check box (for optional dates)."""

    changed = Signal()

    def __init__(self, label: str | None = None, parent=None):
        super().__init__(parent)
        label = label if label is not None else tr("specify")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.check = QCheckBox(label)
        self.edit = make_date_edit()
        self.edit.setEnabled(False)
        lay.addWidget(self.check)
        lay.addWidget(self.edit, 1)
        self.check.toggled.connect(self.edit.setEnabled)
        self.check.toggled.connect(self.changed)
        self.edit.dateChanged.connect(self.changed)

    def value(self) -> date | None:
        return from_qdate(self.edit.date()) if self.check.isChecked() else None

    def set_value(self, value: date | None) -> None:
        self.check.setChecked(value is not None)
        if value:
            self.edit.setDate(to_qdate(value))


# company law details of the seller (seller form only)
LEGAL_FIELDS = ("register_court", "managing_directors", "supervisory_board_chair")


class PartyForm(QGroupBox):
    """Input of a party (seller or buyer)."""

    changed = Signal()

    def __init__(self, title: str, seller: bool, parent=None):
        super().__init__(title, parent)
        self.seller = seller
        form = QFormLayout(self)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.fields: dict[str, QWidget] = {}

        def line(key: str, label: str, placeholder: str = "", tip: str = "") -> QLineEdit:
            w = QLineEdit()
            w.setPlaceholderText(placeholder)
            if tip:
                w.setToolTip(tip)
            w.textChanged.connect(self.changed)
            self.fields[key] = w
            form.addRow(label, w)
            return w

        line("name", tr("Company / name *"), tr("e.g. Muster GmbH"), "BT-27 / BT-44")
        line("contact_name", tr("Contact person") + (" (XRechnung *)" if seller else ""),
             tr("First and last name"), "BT-41 / BT-56")
        line("address.line1", tr("Street, no. *"), "", "BT-35 / BT-50")
        line("address.line2", tr("Address line 2"), "", "BT-36 / BT-51")

        row = QWidget()
        rlay = QHBoxLayout(row)
        rlay.setContentsMargins(0, 0, 0, 0)
        self.fields["address.postcode"] = QLineEdit()
        self.fields["address.postcode"].setPlaceholderText(tr("Postcode"))
        self.fields["address.postcode"].setMaximumWidth(90)
        self.fields["address.city"] = QLineEdit()
        self.fields["address.city"].setPlaceholderText(tr("City"))
        for key in ("address.postcode", "address.city"):
            self.fields[key].textChanged.connect(self.changed)
        rlay.addWidget(self.fields["address.postcode"])
        rlay.addWidget(self.fields["address.city"], 1)
        form.addRow(tr("Postcode, city *"), row)

        country = make_combo(COUNTRIES)
        country.currentIndexChanged.connect(self.changed)
        self.fields["address.country"] = country
        form.addRow(tr("Country *"), country)

        line("vat_id", tr("VAT ID"), tr("e.g. DE123456789 / ATU12345678"), "BT-31 / BT-48")
        if seller:
            line("tax_number", tr("Tax number"), tr("e.g. 30/123/45678"),
                 tr("BT-32 – alternative to the VAT ID (Germany)"))
        line("legal_id", tr("Register number"), tr("e.g. HRB 12345 B / FN 123456 a"),
             "BT-30 / BT-47")
        if seller:
            legal_tip = tr("Required on invoices of companies (section 35a GmbHG, section 80 "
                           "AktG, section 14 UGB). Printed on the invoice and written to BT-33.")
            line("register_court", tr("Register court"),
                 tr("e.g. Amtsgericht Berlin-Charlottenburg / Handelsgericht Wien"), legal_tip)
            line("managing_directors", tr("Managing directors / board"),
                 tr("e.g. Erika Mustermann, Max Beispiel"), legal_tip)
            line("supervisory_board_chair", tr("Chair of the supervisory board"),
                 tr("only if there is a supervisory board"), legal_tip)
        line("party_id", tr("Supplier no.") if seller else tr("Customer number"), "",
             tr("BT-29 / BT-46 – identifier of the party"))
        line("email", tr("E-mail (XRechnung *)"), tr("invoice@company.example"),
             tr("Electronic address BT-34 / BT-49"))
        if seller:
            line("phone", tr("Phone (XRechnung *)"), "+49 …", "BT-42")

    def value(self) -> Party:
        f = self.fields
        return Party(
            name=f["name"].text(), contact_name=f["contact_name"].text(),
            party_id=f["party_id"].text(),
            address=Address(line1=f["address.line1"].text(), line2=f["address.line2"].text(),
                            postcode=f["address.postcode"].text(), city=f["address.city"].text(),
                            country=f["address.country"].currentData()),
            vat_id=f["vat_id"].text(),
            tax_number=f["tax_number"].text() if "tax_number" in f else "",
            legal_id=f["legal_id"].text(), email=f["email"].text(),
            phone=f["phone"].text() if "phone" in f else "",
            **{key: f[key].text() for key in LEGAL_FIELDS if key in f},
        )

    def set_value(self, p: Party) -> None:
        f = self.fields
        f["name"].setText(p.name)
        f["contact_name"].setText(p.contact_name)
        f["party_id"].setText(p.party_id)
        f["address.line1"].setText(p.address.line1)
        f["address.line2"].setText(p.address.line2)
        f["address.postcode"].setText(p.address.postcode)
        f["address.city"].setText(p.address.city)
        set_combo(f["address.country"], p.address.country or "DE")
        f["vat_id"].setText(p.vat_id)
        if "tax_number" in f:
            f["tax_number"].setText(p.tax_number)
        f["legal_id"].setText(p.legal_id)
        f["email"].setText(p.email)
        if "phone" in f:
            f["phone"].setText(p.phone)
        for key in LEGAL_FIELDS:
            if key in f:
                f[key].setText(getattr(p, key))


class DeliveryAddressForm(QGroupBox):
    """Optional deliver-to address (BG-13) that differs from the buyer's address."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(tr("Different delivery address"), parent)
        self.setCheckable(True)
        self.setChecked(False)
        self.setToolTip(tr("BG-13 – only needed if goods are delivered to another address"))
        form = QFormLayout(self)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.fields: dict[str, QWidget] = {}
        for key, label in (("name", tr("Name")), ("address.line1", tr("Street, no.")),
                           ("address.line2", tr("Address line 2")),
                           ("address.postcode", tr("Postcode")), ("address.city", tr("City"))):
            w = QLineEdit()
            w.textChanged.connect(self.changed)
            self.fields[key] = w
            form.addRow(label, w)
        country = make_combo(COUNTRIES)
        country.currentIndexChanged.connect(self.changed)
        self.fields["address.country"] = country
        form.addRow(tr("Country"), country)
        self.toggled.connect(self.changed)

    def value(self) -> Party:
        if not self.isChecked():
            return Party()
        f = self.fields
        return Party(name=f["name"].text(), address=Address(
            line1=f["address.line1"].text(), line2=f["address.line2"].text(),
            postcode=f["address.postcode"].text(), city=f["address.city"].text(),
            country=f["address.country"].currentData()))

    def set_value(self, p: Party) -> None:
        f = self.fields
        f["name"].setText(p.name)
        f["address.line1"].setText(p.address.line1)
        f["address.line2"].setText(p.address.line2)
        f["address.postcode"].setText(p.address.postcode)
        f["address.city"].setText(p.address.city)
        set_combo(f["address.country"], p.address.country or "DE")
        self.setChecked(not p.is_empty)


class BankForm(QGroupBox):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(tr("Bank account"), parent)
        form = QFormLayout(self)
        self.fields: dict[str, QLineEdit] = {}
        for key, label, ph in (("iban", "IBAN", "DE.. / AT.."), ("bic", "BIC", ""),
                               ("account_name", tr("Account holder"), ""),
                               ("bank_name", tr("Bank"), "")):
            w = QLineEdit()
            w.setPlaceholderText(ph)
            w.textChanged.connect(self.changed)
            self.fields[key] = w
            form.addRow(label, w)

    def value(self) -> BankAccount:
        return BankAccount(**{k: w.text() for k, w in self.fields.items()})

    def set_value(self, b: BankAccount) -> None:
        for k, w in self.fields.items():
            w.setText(getattr(b, k))


class LogoForm(QGroupBox):
    """Company logo: selection, preview, position and width."""

    changed = Signal()
    PREVIEW_W, PREVIEW_H = 260, 90

    def __init__(self, parent=None):
        super().__init__(tr("Logo on the invoice"), parent)
        self._data = ""
        self._filename = ""
        lay = QVBoxLayout(self)

        self.preview = QLabel()
        self.preview.setFixedSize(self.PREVIEW_W, self.PREVIEW_H)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFrameShape(QFrame.Shape.StyledPanel)
        self.preview.setStyleSheet("background: white; color: gray;")
        lay.addWidget(self.preview, 0, Qt.AlignmentFlag.AlignHCenter)

        self.info = QLabel()
        self.info.setObjectName("Hint")
        self.info.setWordWrap(True)
        lay.addWidget(self.info)

        buttons = QHBoxLayout()
        self.choose_button = QPushButton(tr("Choose logo…"))
        self.choose_button.clicked.connect(self.choose_file)
        self.remove_button = QPushButton(tr("Remove"))
        self.remove_button.clicked.connect(self.clear)
        buttons.addWidget(self.choose_button)
        buttons.addWidget(self.remove_button)
        lay.addLayout(buttons)

        form = QFormLayout()
        self.position = QComboBox()
        for code, label in logo_mod.POSITIONS.items():
            self.position.addItem(tr("top {side}", side=tr(label)), code)
        self.position.currentIndexChanged.connect(self.changed)
        form.addRow(tr("Position"), self.position)
        self.width = QSpinBox()
        self.width.setRange(int(logo_mod.MIN_WIDTH_MM), int(logo_mod.MAX_WIDTH_MM))
        self.width.setSuffix(" mm")
        self.width.setValue(45)
        self.width.setToolTip(tr("Requested width. The height follows from the aspect ratio "
                                 "and is limited (left 26 mm, right 16 mm)."))
        self.width.valueChanged.connect(self.changed)
        form.addRow(tr("Width"), self.width)
        lay.addLayout(form)
        self._refresh()

    # ------------------------------------------------------------ data
    def value(self) -> Logo:
        return Logo(data=self._data, filename=self._filename,
                    position=self.position.currentData(), width_mm=Decimal(self.width.value()))

    def set_value(self, logo: Logo) -> None:
        self._data, self._filename = logo.data, logo.filename
        set_combo(self.position, logo.position if logo.position in logo_mod.POSITIONS else "right")
        self.width.setValue(int(logo_mod.clamp_width(logo.width_mm)))
        self._refresh()

    def load_file(self, path: str) -> None:
        """Load and normalise an image (raises LogoError)."""
        logo = logo_mod.logo_from_file(path)
        self._data, self._filename = logo.data, logo.filename
        self._refresh()
        emit(self.changed)

    def clear(self) -> None:
        self._data, self._filename = "", ""
        self._refresh()
        emit(self.changed)

    def choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("Choose logo"), "",
                                              logo_mod.file_filter())
        if not path:
            return
        try:
            self.load_file(path)
        except logo_mod.LogoError as exc:
            QMessageBox.warning(self, tr("Logo"), str(exc))

    # ------------------------------------------------------------ display
    def _refresh(self) -> None:
        has_logo = bool(self._data)
        self.remove_button.setEnabled(has_logo)
        self.position.setEnabled(has_logo)
        self.width.setEnabled(has_logo)
        if not has_logo:
            self.preview.setPixmap(QPixmap())
            self.preview.setText(tr("No logo"))
            self.info.setText(tr("PNG, JPEG, GIF, BMP, WebP or TIFF. Transparency and colours "
                                 "are converted to PDF/A automatically."))
            return
        try:
            png = logo_mod.logo_png(Logo(data=self._data))
        except logo_mod.LogoError as exc:
            self.preview.setPixmap(QPixmap())
            self.preview.setText(tr("Invalid logo"))
            self.info.setText(str(exc))
            return
        pixmap = QPixmap()
        pixmap.loadFromData(png, "PNG")
        self.preview.setPixmap(pixmap.scaled(
            self.PREVIEW_W - 10, self.PREVIEW_H - 10, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        w, h = logo_mod.pixel_size(png)
        self.info.setText(f"{self._filename or 'Logo'} · {w} × {h} px")


COLOR_PRESETS = {
    "Blue": "#214D87", "Petrol": "#00707A", "Green": "#1B7A2F", "Red": "#B41E2D",
    "Orange": "#C8641E", "Violet": "#5B3A8C", "Anthracite": "#333F48",
}


class DesignForm(QWidget):
    """Design of the visual invoice: accent colour, introduction, closing text, footer."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)

        color_box = QGroupBox(tr("Accent colour (title, table header, lines, company name)"))
        cl = QVBoxLayout(color_box)
        row = QHBoxLayout()
        self.swatch = QPushButton()
        self.swatch.setFixedSize(46, 28)
        self.swatch.setToolTip(tr("Choose colour…"))
        self.swatch.clicked.connect(self.choose_color)
        self.color_edit = QLineEdit(DEFAULT_ACCENT)
        self.color_edit.setMaxLength(7)
        self.color_edit.setFixedWidth(90)
        self.color_edit.setPlaceholderText("#RRGGBB")
        self.color_edit.textChanged.connect(self._on_color_text)
        row.addWidget(self.swatch)
        row.addWidget(self.color_edit)
        row.addStretch(1)
        cl.addLayout(row)
        presets = QHBoxLayout()
        for label, value in COLOR_PRESETS.items():
            b = QPushButton(tr(label))
            b.setStyleSheet(f"color: white; background: {value}; padding: 3px 8px;")
            b.clicked.connect(lambda _=False, v=value: self.color_edit.setText(v))
            presets.addWidget(b)
        presets.addStretch(1)
        cl.addLayout(presets)
        lay.addWidget(color_box)

        text_box = QGroupBox(tr("Texts on the invoice (visual part only, not in the XML)"))
        form = QFormLayout(text_box)
        self.intro = QPlainTextEdit()
        self.intro.setPlaceholderText(tr("e.g. Dear Sir or Madam,\nfor our services we "
                                         "charge you as follows:"))
        self.intro.setMaximumHeight(80)
        form.addRow(tr("Introduction"), self.intro)
        self.closing = QPlainTextEdit()
        self.closing.setPlaceholderText(tr("e.g. Kind regards\n{contact}"))
        self.closing.setMaximumHeight(80)
        form.addRow(tr("Closing text"), self.closing)
        self.footer = QLineEdit()
        self.footer.setPlaceholderText(tr("e.g. Our general terms and conditions apply."))
        form.addRow(tr("Additional footer line"), self.footer)
        entries = [f"<b>{k}</b> {escape(tr(v))}" for k, v in PLACEHOLDERS.items()]
        # fixed lines instead of word wrap: Qt would otherwise overestimate the height
        lines = [" · ".join(entries[i:i + 3]) for i in range(0, len(entries), 3)]
        help_text = QLabel(escape(tr("Placeholders:")) + " " + "<br>".join(lines))
        help_text.setObjectName("Hint")
        form.addRow("", help_text)
        lay.addWidget(text_box)

        self.legal_top = QCheckBox(tr("Print the company details (management, register court) "
                                      "as a block at the top instead of in the footer"))
        self.legal_top.setToolTip(tr("The details are entered in the Seller tab."))
        self.legal_top.toggled.connect(self.changed)
        lay.addWidget(self.legal_top)

        self.payment_qr = QCheckBox(tr("Print GiroCode (QR code for banking apps) on SEPA "
                                       "credit transfer invoices"))
        self.payment_qr.setChecked(True)
        self.payment_qr.toggled.connect(self.changed)
        lay.addWidget(self.payment_qr)

        reset = QPushButton(tr("Reset design"))
        reset.clicked.connect(lambda: self.set_value(Design()))
        row2 = QHBoxLayout()
        row2.addWidget(reset)
        row2.addStretch(1)
        lay.addLayout(row2)

        for w in (self.intro, self.closing):
            w.textChanged.connect(self.changed)
        self.footer.textChanged.connect(self.changed)
        self._on_color_text(self.color_edit.text())

    def value(self) -> Design:
        return Design(accent_color=self.color_edit.text().strip().upper(),
                      intro_text=self.intro.toPlainText(),
                      closing_text=self.closing.toPlainText(),
                      footer_note=self.footer.text(),
                      payment_qr=self.payment_qr.isChecked(),
                      legal_info_top=self.legal_top.isChecked())

    def set_value(self, design: Design) -> None:
        self.color_edit.setText(design.accent_color)
        self.intro.setPlainText(design.intro_text)
        self.closing.setPlainText(design.closing_text)
        self.footer.setText(design.footer_note)
        self.payment_qr.setChecked(design.payment_qr)
        self.legal_top.setChecked(design.legal_info_top)

    def choose_color(self) -> None:
        current = QColor(self.color_edit.text()) if is_valid_color(self.color_edit.text()) \
            else QColor(DEFAULT_ACCENT)
        color = QColorDialog.getColor(current, self, tr("Choose accent colour"))
        if color.isValid():
            self.color_edit.setText(color.name().upper())

    def _on_color_text(self, text: str) -> None:
        valid = is_valid_color(text.strip())
        shown = text.strip() if valid else DEFAULT_ACCENT
        self.swatch.setStyleSheet(f"background: {shown}; border: 1px solid #888;")
        self.color_edit.setStyleSheet("" if valid else "border: 1px solid #d00; color: #d00;")
        self.color_edit.setToolTip(
            "" if valid else tr("Colour in the format #RRGGBB, e.g. #214D87"))
        emit(self.changed)
