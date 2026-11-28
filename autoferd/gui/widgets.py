"""Wiederverwendbare Formular-Bausteine der Oberfläche."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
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
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .. import logo as logo_mod
from ..codes import COUNTRIES
from ..model import Address, BankAccount, Logo, Party


def to_qdate(value: date) -> QDate:
    return QDate(value.year, value.month, value.day)


def from_qdate(value: QDate) -> date:
    return date(value.year(), value.month(), value.day())


def make_date_edit(value: date | None = None) -> QDateEdit:
    edit = QDateEdit()
    edit.setCalendarPopup(True)
    edit.setDisplayFormat("dd.MM.yyyy")
    edit.setDate(to_qdate(value or date.today()))
    return edit


def make_combo(options: dict[str, str], show_code: bool = True) -> QComboBox:
    combo = QComboBox()
    for code, label in options.items():
        combo.addItem(f"{code} – {label}" if show_code else label, code)
    return combo


def set_combo(combo: QComboBox, code: str) -> None:
    idx = combo.findData(code)
    if idx >= 0:
        combo.setCurrentIndex(idx)


class OptionalDate(QWidget):
    """Datumsfeld mit Häkchen „angeben“ (für optionale Datumsangaben)."""

    changed = Signal()

    def __init__(self, label: str = "angeben", parent=None):
        super().__init__(parent)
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


class PartyForm(QGroupBox):
    """Eingabe einer Partei (Rechnungssteller oder Empfänger)."""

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

        line("name", "Firma / Name *", "z. B. Muster GmbH", "BT-27 / BT-44")
        line("contact_name", "Ansprechpartner" + (" (XRechnung *)" if seller else ""),
             "Vor- und Nachname", "BT-41 / BT-56")
        line("address.line1", "Straße, Nr. *", "", "BT-35 / BT-50")
        line("address.line2", "Adresszusatz", "", "BT-36 / BT-51")

        row = QWidget()
        rlay = QHBoxLayout(row)
        rlay.setContentsMargins(0, 0, 0, 0)
        self.fields["address.postcode"] = QLineEdit()
        self.fields["address.postcode"].setPlaceholderText("PLZ")
        self.fields["address.postcode"].setMaximumWidth(90)
        self.fields["address.city"] = QLineEdit()
        self.fields["address.city"].setPlaceholderText("Ort")
        for key in ("address.postcode", "address.city"):
            self.fields[key].textChanged.connect(self.changed)
        rlay.addWidget(self.fields["address.postcode"])
        rlay.addWidget(self.fields["address.city"], 1)
        form.addRow("PLZ, Ort *", row)

        country = make_combo(COUNTRIES)
        country.currentIndexChanged.connect(self.changed)
        self.fields["address.country"] = country
        form.addRow("Land *", country)

        line("vat_id", "USt-IdNr. / UID", "z. B. DE123456789 / ATU12345678", "BT-31 / BT-48")
        if seller:
            line("tax_number", "Steuernummer", "z. B. 30/123/45678",
                 "BT-32 – alternativ zur USt-IdNr. (Deutschland)")
        line("legal_id", "Registernummer", "z. B. HRB 12345 B / FN 123456 a", "BT-30 / BT-47")
        line("party_id", "Lieferantennr." if seller else "Kundennummer", "",
             "BT-29 / BT-46 – Kennung der Partei")
        line("email", "E-Mail (XRechnung *)", "rechnung@firma.de",
             "Elektronische Adresse BT-34 / BT-49")
        if seller:
            line("phone", "Telefon (XRechnung *)", "+49 …", "BT-42")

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


class BankForm(QGroupBox):
    changed = Signal()

    def __init__(self, parent=None):
        super().__init__("Bankverbindung", parent)
        form = QFormLayout(self)
        self.fields: dict[str, QLineEdit] = {}
        for key, label, ph in (("iban", "IBAN", "DE.. / AT.."), ("bic", "BIC", ""),
                               ("account_name", "Kontoinhaber", ""),
                               ("bank_name", "Bank", "")):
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
    """Firmenlogo: Auswahl, Vorschau, Position und Breite."""

    changed = Signal()
    PREVIEW_W, PREVIEW_H = 260, 90

    def __init__(self, parent=None):
        super().__init__("Logo auf der Rechnung", parent)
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
        self.info.setStyleSheet("color: gray")
        self.info.setWordWrap(True)
        lay.addWidget(self.info)

        buttons = QHBoxLayout()
        self.choose_button = QPushButton("Logo wählen…")
        self.choose_button.clicked.connect(self.choose_file)
        self.remove_button = QPushButton("Entfernen")
        self.remove_button.clicked.connect(self.clear)
        buttons.addWidget(self.choose_button)
        buttons.addWidget(self.remove_button)
        lay.addLayout(buttons)

        form = QFormLayout()
        self.position = QComboBox()
        for code, label in logo_mod.POSITIONS.items():
            self.position.addItem(f"oben {label}", code)
        self.position.currentIndexChanged.connect(self.changed)
        form.addRow("Position", self.position)
        self.width = QSpinBox()
        self.width.setRange(int(logo_mod.MIN_WIDTH_MM), int(logo_mod.MAX_WIDTH_MM))
        self.width.setSuffix(" mm")
        self.width.setValue(45)
        self.width.setToolTip("Gewünschte Breite. Die Höhe ergibt sich aus dem Seitenverhältnis "
                              "und ist begrenzt (links 26 mm, rechts 16 mm).")
        self.width.valueChanged.connect(self.changed)
        form.addRow("Breite", self.width)
        lay.addLayout(form)
        self._refresh()

    # ------------------------------------------------------------ Daten
    def value(self) -> Logo:
        return Logo(data=self._data, filename=self._filename,
                    position=self.position.currentData(), width_mm=Decimal(self.width.value()))

    def set_value(self, logo: Logo) -> None:
        self._data, self._filename = logo.data, logo.filename
        set_combo(self.position, logo.position if logo.position in logo_mod.POSITIONS else "right")
        self.width.setValue(int(logo_mod.clamp_width(logo.width_mm)))
        self._refresh()

    def load_file(self, path: str) -> None:
        """Lädt und normalisiert ein Bild (wirft LogoError)."""
        logo = logo_mod.logo_from_file(path)
        self._data, self._filename = logo.data, logo.filename
        self._refresh()
        self.changed.emit()

    def clear(self) -> None:
        self._data, self._filename = "", ""
        self._refresh()
        self.changed.emit()

    def choose_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Logo wählen", "", logo_mod.FILE_FILTER)
        if not path:
            return
        try:
            self.load_file(path)
        except logo_mod.LogoError as exc:
            QMessageBox.warning(self, "Logo", str(exc))

    # ------------------------------------------------------------ Anzeige
    def _refresh(self) -> None:
        has_logo = bool(self._data)
        self.remove_button.setEnabled(has_logo)
        self.position.setEnabled(has_logo)
        self.width.setEnabled(has_logo)
        if not has_logo:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Kein Logo")
            self.info.setText("PNG, JPEG, GIF, BMP, WebP oder TIFF. Transparenz und Farben "
                              "werden automatisch PDF/A-tauglich umgewandelt.")
            return
        try:
            png = logo_mod.logo_png(Logo(data=self._data))
        except logo_mod.LogoError as exc:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Logo ungültig")
            self.info.setText(str(exc))
            return
        pixmap = QPixmap()
        pixmap.loadFromData(png, "PNG")
        self.preview.setPixmap(pixmap.scaled(
            self.PREVIEW_W - 10, self.PREVIEW_H - 10, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation))
        w, h = logo_mod.pixel_size(png)
        self.info.setText(f"{self._filename or 'Logo'} · {w} × {h} px")
