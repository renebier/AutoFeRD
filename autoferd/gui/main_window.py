"""Hauptfenster von AutoFERD."""

from __future__ import annotations

import re
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from PySide6.QtCore import QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QFont, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__
from ..builder import InvoiceInvalidError, build, build_to_file
from ..calc import compute
from ..cii import build_xml
from ..codes import COMMON_VAT_RATES, INVOICE_TYPES, PAYMENT_MEANS, PROFILES
from ..model import Invoice, to_decimal
from ..pdf_render import fmt_money
from ..samples import SAMPLES
from ..templates import (
    DEFAULT_PARTS,
    PARTS,
    InvoiceTemplate,
    TemplateError,
    TemplateStore,
    apply_template,
    blank_invoice,
    migrate_legacy,
)
from ..validate import ERROR, Finding, ValidationReport, validate_invoice, validate_pdf
from .items import ItemsWidget
from .style import app_icon, primary_icon, set_state, std_icon
from .templates_dialog import SaveTemplateDialog, TemplateManagerDialog
from .widgets import (
    BankForm,
    DesignForm,
    LogoForm,
    OptionalDate,
    PartyForm,
    from_qdate,
    make_combo,
    make_date_edit,
    set_combo,
    to_qdate,
)

TAB_SELLER, TAB_BUYER, TAB_INVOICE, TAB_ITEMS, TAB_DESIGN, TAB_CHECK = range(6)
ALL_BUT_SETTINGS = tuple(p for p in PARTS if p != "einstellungen")


def _scroll(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidget(widget)
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    return area


def next_number(last: str) -> str:
    """Erhöht die letzte Zahlengruppe einer Rechnungsnummer (RE-2026-0007 → RE-2026-0008)."""
    match = re.search(r"(\d+)(?!.*\d)", last)
    if not match:
        return last + "-1"
    digits = match.group(1)
    return last[:match.start()] + str(int(digits) + 1).zfill(len(digits)) + last[match.end():]


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None,
                 template_store: TemplateStore | None = None):
        super().__init__()
        self.settings = settings or QSettings(APP_NAME, APP_NAME)
        self.template_store = template_store or TemplateStore()
        legacy = self.settings.value("template", "", str)
        if legacy:  # Absender-Vorlage aus Version 0.1 übernehmen
            migrate_legacy(legacy, self.template_store)
            self.settings.remove("template")
        self.path: Path | None = None
        self._saved_json: str | None = None
        self._field_map: dict[str, tuple[int, QWidget]] = {}
        self._loading = False
        self._update_timer = QTimer(self, singleShot=True, interval=120)
        self._update_timer.timeout.connect(self._update_live)

        self.resize(1220, 820)
        self.setWindowIcon(app_icon())
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        central = QWidget()
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_header())
        body = QVBoxLayout()
        body.setContentsMargins(14, 6, 14, 10)
        body.addWidget(self.tabs)
        outer.addLayout(body, 1)
        self.setCentralWidget(central)
        self._build_seller_tab()
        self._build_buyer_tab()
        self._build_invoice_tab()
        self._build_items_tab()
        self._build_design_tab()
        self._build_check_tab()
        self._build_menu()

        self.total_label = QLabel()
        self.total_label.setObjectName("StatusTotals")
        self.statusBar().addPermanentWidget(self.total_label)
        self.new_invoice(confirm=False)

    # =========================================================== Aufbau
    def _build_header(self) -> QWidget:
        header = QWidget()
        header.setObjectName("Header")
        header.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        lay = QHBoxLayout(header)
        lay.setContentsMargins(18, 10, 22, 10)
        lay.setSpacing(12)
        icon = QLabel()
        icon.setPixmap(app_icon().pixmap(44, 44))
        lay.addWidget(icon)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel(APP_NAME)
        title.setObjectName("HeaderTitle")
        subtitle = QLabel("E-Rechnungen nach ZUGFeRD 2.5 · Factur-X 1.09 · XRechnung 3.0")
        subtitle.setObjectName("HeaderSub")
        titles.addWidget(title)
        titles.addWidget(subtitle)
        lay.addLayout(titles)
        lay.addStretch(1)

        info = QVBoxLayout()
        info.setSpacing(4)
        self.header_number = QLabel()
        self.header_number.setObjectName("HeaderSub")
        self.header_number.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.header_number.setMinimumWidth(410)
        self.header_profile = QLabel()
        self.header_profile.setObjectName("Badge")
        badge_row = QHBoxLayout()
        badge_row.addStretch(1)
        badge_row.addWidget(self.header_profile)
        info.addWidget(self.header_number)
        info.addLayout(badge_row)
        lay.addLayout(info)
        lay.addSpacing(18)

        total = QVBoxLayout()
        total.setSpacing(0)
        caption = QLabel("Gesamtbetrag")
        caption.setObjectName("HeaderCaption")
        caption.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.header_total = QLabel("–")
        self.header_total.setObjectName("HeaderTotal")
        self.header_total.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.header_total.setMinimumWidth(150)
        total.addWidget(caption)
        total.addWidget(self.header_total)
        lay.addLayout(total)
        return header

    def _build_seller_tab(self) -> None:
        page = QWidget()
        lay = QHBoxLayout(page)
        self.seller_form = PartyForm("Rechnungssteller (Ihre Firma)", seller=True)
        self.seller_form.changed.connect(self._on_changed)
        self.seller_form.fields["address.country"].currentIndexChanged.connect(
            self._on_seller_country)
        self.bank_form = BankForm()
        self.bank_form.changed.connect(self._on_changed)
        self.logo_form = LogoForm()
        self.logo_form.changed.connect(self._on_changed)
        right = QVBoxLayout()
        right.addWidget(self.bank_form)
        right.addWidget(self.logo_form)
        tpl = QGroupBox("Vorlagen")
        tl = QVBoxLayout(tpl)
        info = QLabel("Absender, Logo, Zahlungsbedingungen und Gestaltung als Vorlage "
                      "speichern – die Standardvorlage füllt jede neue Rechnung vor.")
        info.setWordWrap(True)
        tl.addWidget(info)
        b1 = QPushButton("Als Vorlage speichern…")
        b1.clicked.connect(lambda: self.save_as_template(DEFAULT_PARTS))
        b2 = QPushButton("Vorlagen verwalten…")
        b2.clicked.connect(self.manage_templates)
        tl.addWidget(b1)
        tl.addWidget(b2)
        right.addWidget(tpl)
        right.addStretch(1)
        lay.addWidget(self.seller_form, 3, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(right, 2)
        self.tabs.addTab(_scroll(page), "1 · Rechnungssteller")
        for key, w in self.seller_form.fields.items():
            self._field_map[f"seller.{key}"] = (TAB_SELLER, w)
        for key, w in self.bank_form.fields.items():
            self._field_map[f"bank.{key}"] = (TAB_SELLER, w)
        self._field_map["logo"] = (TAB_SELLER, self.logo_form.choose_button)

    def _build_buyer_tab(self) -> None:
        page = QWidget()
        lay = QHBoxLayout(page)
        self.buyer_form = PartyForm("Rechnungsempfänger", seller=False)
        self.buyer_form.changed.connect(self._on_changed)
        refs = QGroupBox("Referenzen")
        form = QFormLayout(refs)
        self.buyer_reference = QLineEdit()
        self.buyer_reference.setPlaceholderText("z. B. 04011000-12345-34")
        self.buyer_reference.setToolTip("BT-10 – bei Behörden in Deutschland die Leitweg-ID")
        self.buyer_ref_label = QLabel("Käuferreferenz / Leitweg-ID")
        form.addRow(self.buyer_ref_label, self.buyer_reference)
        self.order_reference = QLineEdit()
        self.order_reference.setToolTip("BT-13")
        form.addRow("Bestellnummer", self.order_reference)
        self.contract_reference = QLineEdit()
        self.contract_reference.setToolTip("BT-12")
        form.addRow("Vertragsnummer", self.contract_reference)
        for w in (self.buyer_reference, self.order_reference, self.contract_reference):
            w.textChanged.connect(self._on_changed)
        right = QVBoxLayout()
        right.addWidget(refs)
        right.addStretch(1)
        lay.addWidget(self.buyer_form, 3, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(right, 2)
        self.tabs.addTab(_scroll(page), "2 · Empfänger")
        for key, w in self.buyer_form.fields.items():
            self._field_map[f"buyer.{key}"] = (TAB_BUYER, w)
        self._field_map["buyer_reference"] = (TAB_BUYER, self.buyer_reference)
        self._field_map["order_reference"] = (TAB_BUYER, self.order_reference)

    def _build_invoice_tab(self) -> None:
        page = QWidget()
        lay = QHBoxLayout(page)

        left = QGroupBox("Rechnung")
        form = QFormLayout(left)
        self.profile = QComboBox()
        for key, meta in PROFILES.items():
            self.profile.addItem(meta["label"], key)
        self.profile.currentIndexChanged.connect(self._on_profile)
        form.addRow("ZUGFeRD-Profil", self.profile)
        self.type_code = make_combo(INVOICE_TYPES)
        form.addRow("Rechnungsart", self.type_code)
        self.number = QLineEdit()
        self.number.setPlaceholderText("fortlaufende Nummer, z. B. RE-2026-0001")
        form.addRow("Rechnungsnummer *", self.number)
        self.issue_date = make_date_edit()
        form.addRow("Rechnungsdatum *", self.issue_date)

        self.mode_group = QButtonGroup(self)
        mode_row = QWidget()
        ml = QHBoxLayout(mode_row)
        ml.setContentsMargins(0, 0, 0, 0)
        for i, text in enumerate(("Leistungsdatum", "Leistungszeitraum", "keine Angabe")):
            rb = QRadioButton(text)
            self.mode_group.addButton(rb, i)
            ml.addWidget(rb)
        self.mode_group.idToggled.connect(self._on_mode)
        form.addRow("Leistung", mode_row)
        self.delivery_date = make_date_edit()
        form.addRow("Leistungsdatum", self.delivery_date)
        per = QWidget()
        pl = QHBoxLayout(per)
        pl.setContentsMargins(0, 0, 0, 0)
        self.period_start = make_date_edit()
        self.period_end = make_date_edit()
        pl.addWidget(self.period_start)
        pl.addWidget(QLabel("bis"))
        pl.addWidget(self.period_end)
        form.addRow("Leistungszeitraum", per)
        self.preceding_invoice = QLineEdit()
        self.preceding_invoice.setToolTip("BT-25 – bei Gutschrift/Korrektur")
        form.addRow("Bezug auf Rechnung Nr.", self.preceding_invoice)
        self.preceding_date = OptionalDate("vom")
        form.addRow("Datum der Bezugsrechnung", self.preceding_date)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText("Freitext, z. B. Dank oder Projektbezug (BT-22)")
        self.note.setMaximumHeight(90)
        form.addRow("Bemerkung", self.note)

        right = QGroupBox("Zahlung")
        pform = QFormLayout(right)
        self.due_date = OptionalDate("fällig am")
        pform.addRow("Fälligkeit", self.due_date)
        due_row = QWidget()
        dl = QHBoxLayout(due_row)
        dl.setContentsMargins(0, 0, 0, 0)
        self.due_days = QSpinBox()
        self.due_days.setRange(0, 365)
        self.due_days.setSuffix(" Tage")
        self.due_days.setValue(14)
        self.due_days.setMinimumWidth(100)
        btn = QPushButton("Fälligkeit setzen")
        btn.setToolTip("Fälligkeit = Rechnungsdatum + Zahlungsziel")
        btn.clicked.connect(self._apply_due_days)
        dl.addWidget(self.due_days)
        dl.addWidget(btn)
        dl.addStretch(1)
        pform.addRow("Zahlungsziel", due_row)
        self.payment_terms = QLineEdit()
        self.payment_terms.setPlaceholderText("z. B. Zahlbar innerhalb von 14 Tagen ohne Abzug.")
        pform.addRow("Zahlungsbedingungen", self.payment_terms)
        self.payment_means = make_combo(PAYMENT_MEANS)
        pform.addRow("Zahlungsart", self.payment_means)
        self.payment_reference = QLineEdit()
        self.payment_reference.setPlaceholderText("Verwendungszweck (leer = Rechnungsnummer)")
        pform.addRow("Verwendungszweck", self.payment_reference)
        self.prepaid = QLineEdit("0,00")
        self.prepaid.setToolTip("BT-113 – bereits gezahlte Beträge (Anzahlungen)")
        pform.addRow("Bereits gezahlt", self.prepaid)
        pform.addRow("Währung", QLabel("EUR"))

        for w in (self.number, self.payment_terms, self.payment_reference, self.prepaid,
                  self.preceding_invoice):
            w.textChanged.connect(self._on_changed)
        for w in (self.issue_date, self.delivery_date, self.period_start, self.period_end):
            w.dateChanged.connect(self._on_changed)
        for w in (self.type_code, self.payment_means):
            w.currentIndexChanged.connect(self._on_changed)
        self.note.textChanged.connect(self._on_changed)
        self.due_date.changed.connect(self._on_changed)
        self.preceding_date.changed.connect(self._on_changed)

        lay.addWidget(left, 1, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(right, 1, Qt.AlignmentFlag.AlignTop)
        self.tabs.addTab(_scroll(page), "3 · Rechnung")
        for key, w in (("number", self.number), ("type_code", self.type_code),
                       ("profile", self.profile), ("delivery_date", self.delivery_date),
                       ("period_start", self.period_start), ("due_date", self.due_date),
                       ("payment_means", self.payment_means), ("prepaid_amount", self.prepaid),
                       ("preceding_invoice", self.preceding_invoice)):
            self._field_map[key] = (TAB_INVOICE, w)

    def _build_items_tab(self) -> None:
        self.items = ItemsWidget()
        self.items.changed.connect(self._on_changed)
        self.tabs.addTab(self.items, "4 · Positionen")
        self._field_map["items"] = (TAB_ITEMS, self.items.table)

    def _build_design_tab(self) -> None:
        page = QWidget()
        lay = QVBoxLayout(page)
        self.design_form = DesignForm()
        self.design_form.changed.connect(self._on_changed)
        lay.addWidget(self.design_form, 0, Qt.AlignmentFlag.AlignTop)
        lay.addStretch(1)
        row = QHBoxLayout()
        preview = QPushButton("PDF-Vorschau")
        preview.clicked.connect(lambda: self.preview_pdf())
        save = QPushButton("Gestaltung als Vorlage speichern…")
        save.clicked.connect(lambda: self.save_as_template(("gestaltung",)))
        row.addWidget(preview)
        row.addWidget(save)
        row.addStretch(1)
        lay.addLayout(row)
        self.tabs.addTab(_scroll(page), "5 · Gestaltung")
        self._field_map["design.accent_color"] = (TAB_DESIGN, self.design_form.color_edit)

    def _build_check_tab(self) -> None:
        page = QWidget()
        lay = QVBoxLayout(page)
        self.check_summary = QLabel("Noch nicht geprüft – „Prüfen“ (F5) startet die "
                                    "Prüfung nach EN 16931 und ZUGFeRD.")
        self.check_summary.setObjectName("CheckSummary")
        self.check_summary.setWordWrap(True)
        lay.addWidget(self.check_summary)
        self.findings = QTreeWidget()
        self.findings.setHeaderLabels(["Stufe", "Regel", "Meldung", "Quelle"])
        self.findings.setRootIsDecorated(False)
        self.findings.setWordWrap(True)
        self.findings.setColumnWidth(0, 90)
        self.findings.setColumnWidth(1, 180)
        self.findings.setColumnWidth(2, 700)
        self.findings.itemDoubleClicked.connect(self._goto_finding)
        lay.addWidget(self.findings, 1)
        hint = QLabel("Doppelklick auf eine Meldung springt zum betroffenen Feld.")
        hint.setObjectName("Hint")
        lay.addWidget(hint)
        row = QHBoxLayout()
        for text, slot in (("Prüfen", self.run_check), ("PDF-Vorschau", self.preview_pdf),
                           ("XML anzeigen…", self.show_xml),
                           ("XML exportieren…", self.export_xml),
                           ("Vorhandene ZUGFeRD-PDF prüfen…", self.check_existing_pdf)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch(1)
        self.create_button = QPushButton("ZUGFeRD-PDF erstellen…")
        self.create_button.setObjectName("Primary")
        self.create_button.setIcon(primary_icon())
        self.create_button.clicked.connect(self.create_pdf)
        row.addWidget(self.create_button)
        lay.addLayout(row)
        self.tabs.addTab(page, "6 · Prüfen && Export")

    def _build_menu(self) -> None:
        mb = self.menuBar()

        def act(menu, text, slot, shortcut=None, icon: str | None = None) -> QAction:
            a = QAction(text, self)
            a.triggered.connect(slot)
            if shortcut:
                a.setShortcut(shortcut)
            if icon:
                a.setIcon(std_icon(self, icon))
            if menu is not None:
                menu.addAction(a)
            return a

        m = mb.addMenu("&Datei")
        a_new = act(m, "Neue Rechnung", lambda: self.new_invoice(), QKeySequence.StandardKey.New,
                    "SP_FileIcon")
        act(m, "Neue Rechnung aus Vorlage…", self.manage_templates, "Ctrl+Shift+N",
            "SP_FileDialogDetailedView")
        a_open = act(m, "Öffnen…", self.open_invoice, QKeySequence.StandardKey.Open,
                     "SP_DialogOpenButton")
        a_save = act(m, "Speichern", self.save_invoice, QKeySequence.StandardKey.Save,
                     "SP_DialogSaveButton")
        act(m, "Speichern unter…", self.save_invoice_as, QKeySequence.StandardKey.SaveAs)
        m.addSeparator()
        samples = m.addMenu("Beispielrechnung laden")
        for name in SAMPLES:
            act(samples, name, lambda _=False, n=name: self.load_sample(n))
        m.addSeparator()
        a_check = act(m, "Prüfen", self.run_check, "F5", "SP_DialogApplyButton")
        a_preview = act(m, "PDF-Vorschau", self.preview_pdf, "Ctrl+P",
                        "SP_FileDialogContentsView")
        a_create = act(m, "ZUGFeRD-PDF erstellen…", self.create_pdf, "Ctrl+E")
        a_create.setIcon(primary_icon())
        act(m, "XML exportieren…", self.export_xml)
        act(m, "Vorhandene ZUGFeRD-PDF prüfen…", self.check_existing_pdf)
        m.addSeparator()
        act(m, "Beenden", self.close, QKeySequence.StandardKey.Quit)

        m = mb.addMenu("&Vorlagen")
        act(m, "Neue Rechnung aus Vorlage…", self.manage_templates,
            icon="SP_FileDialogDetailedView")
        act(m, "Aktuelle Rechnung als Vorlage speichern…",
            lambda: self.save_as_template(ALL_BUT_SETTINGS), "Ctrl+Shift+S")
        act(m, "Absender & Gestaltung als Vorlage speichern…",
            lambda: self.save_as_template(DEFAULT_PARTS))
        act(m, "Vorlagen verwalten…", self.manage_templates)

        m = mb.addMenu("&Hilfe")
        act(m, "Über AutoFERD", self.about)

        # Werkzeugleiste: häufige Aktionen mit Symbol, Hauptaktion rechts hervorgehoben
        tb = self.addToolBar("Aktionen")
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        a_tpl = act(None, "Aus Vorlage", self.manage_templates, icon="SP_FileDialogDetailedView")
        a_tpl.setToolTip("Neue Rechnung aus Vorlage (Strg+Umschalt+N)")
        for action in (a_new, a_tpl, a_open, a_save):
            tb.addAction(action)
        tb.addSeparator()
        tb.addAction(a_check)
        tb.addAction(a_preview)
        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        tb.addWidget(spacer)
        tb.addAction(a_create)
        tb.widgetForAction(a_create).setObjectName("PrimaryTool")

    # =========================================================== Modell <-> Formular
    def collect(self, strict: bool = True) -> Invoice:
        mode = self.mode_group.checkedId()
        number = self.number.text().strip()
        try:
            prepaid = to_decimal(self.prepaid.text())
        except ValueError as exc:
            if strict:
                raise ValueError("„Bereits gezahlt“ ist keine gültige Zahl.") from exc
            prepaid = Decimal("0")
        return Invoice(
            profile=self.profile.currentData(),
            number=number,
            type_code=self.type_code.currentData(),
            issue_date=from_qdate(self.issue_date.date()),
            currency="EUR",
            delivery_date=from_qdate(self.delivery_date.date()) if mode == 0 else None,
            period_start=from_qdate(self.period_start.date()) if mode == 1 else None,
            period_end=from_qdate(self.period_end.date()) if mode == 1 else None,
            due_date=self.due_date.value(),
            payment_terms=self.payment_terms.text(),
            payment_means=self.payment_means.currentData(),
            payment_reference=self.payment_reference.text().strip() or number,
            buyer_reference=self.buyer_reference.text(),
            order_reference=self.order_reference.text(),
            contract_reference=self.contract_reference.text(),
            preceding_invoice=self.preceding_invoice.text(),
            preceding_invoice_date=self.preceding_date.value(),
            note=self.note.toPlainText(),
            prepaid_amount=prepaid,
            exemption_reasons=self.items.reasons(),
            seller=self.seller_form.value(),
            buyer=self.buyer_form.value(),
            bank=self.bank_form.value(),
            logo=self.logo_form.value(),
            design=self.design_form.value(),
            items=self.items.items(strict=strict),
        )

    def populate(self, inv: Invoice) -> None:
        self._loading = True
        try:
            set_combo(self.profile, inv.profile)
            set_combo(self.type_code, inv.type_code)
            self.number.setText(inv.number)
            self.issue_date.setDate(to_qdate(inv.issue_date))
            if inv.period_start and inv.period_end:
                self.mode_group.button(1).setChecked(True)
                self.period_start.setDate(to_qdate(inv.period_start))
                self.period_end.setDate(to_qdate(inv.period_end))
            elif inv.delivery_date:
                self.mode_group.button(0).setChecked(True)
                self.delivery_date.setDate(to_qdate(inv.delivery_date))
            else:
                self.mode_group.button(2).setChecked(True)
            self._on_mode()
            self.due_date.set_value(inv.due_date)
            self.payment_terms.setText(inv.payment_terms)
            set_combo(self.payment_means, inv.payment_means)
            self.payment_reference.setText(
                "" if inv.payment_reference == inv.number else inv.payment_reference)
            self.buyer_reference.setText(inv.buyer_reference)
            self.order_reference.setText(inv.order_reference)
            self.contract_reference.setText(inv.contract_reference)
            self.preceding_invoice.setText(inv.preceding_invoice)
            self.preceding_date.set_value(inv.preceding_invoice_date)
            self.note.setPlainText(inv.note)
            self.prepaid.setText(fmt_money(inv.prepaid_amount).replace(" €", ""))
            self.seller_form.set_value(inv.seller)
            self.buyer_form.set_value(inv.buyer)
            self.bank_form.set_value(inv.bank)
            self.logo_form.set_value(inv.logo)
            self.design_form.set_value(inv.design)
            self._on_seller_country()
            self.items.set_items(inv.items)
            self.items.set_reasons(inv.exemption_reasons)
        finally:
            self._loading = False
        self._on_profile()
        self._update_live()

    # =========================================================== Ereignisse
    def _on_changed(self, *_args) -> None:
        if not self._loading:
            self._update_timer.start()

    def _on_mode(self, *_args) -> None:
        mode = self.mode_group.checkedId()
        self.delivery_date.setEnabled(mode == 0)
        self.period_start.setEnabled(mode == 1)
        self.period_end.setEnabled(mode == 1)
        self._on_changed()

    def _on_profile(self, *_args) -> None:
        xr = self.profile.currentData() == "XRECHNUNG"
        self.buyer_ref_label.setText("Leitweg-ID *" if xr else "Käuferreferenz / Leitweg-ID")
        self._on_changed()

    def _on_seller_country(self, *_args) -> None:
        country = self.seller_form.fields["address.country"].currentData()
        self.items.default_rate = COMMON_VAT_RATES.get(country, ["19"])[0]

    def _apply_due_days(self) -> None:
        self.due_date.set_value(from_qdate(self.issue_date.date())
                                + timedelta(days=self.due_days.value()))

    def _update_live(self) -> None:
        try:
            inv = self.collect(strict=True)
            totals = compute(inv)
        except Exception:  # noqa: BLE001 – Live-Anzeige darf nie abstürzen
            self.items.show_totals(None)
            self.total_label.setText("Eingaben unvollständig (rot markierte Zahlen prüfen)   ")
            self.header_total.setText("–")
            return
        self.items.show_totals(totals, inv.currency)
        type_label = INVOICE_TYPES.get(inv.type_code, "Rechnung").split(" (")[0]
        text = (f"{type_label} {inv.number or '(ohne Nummer)'}"
                + (f" · {inv.buyer.name}" if inv.buyer.name else ""))
        metrics = self.header_number.fontMetrics()
        self.header_number.setText(metrics.elidedText(text, Qt.TextElideMode.ElideRight, 400))
        self.header_number.setToolTip(text)
        self.header_profile.setText(f"Profil {PROFILES[inv.profile]['xmp_level']}")
        self.header_total.setText(fmt_money(totals.due_payable, inv.currency))
        self.total_label.setText(
            f"Netto {fmt_money(totals.tax_basis_total)}   ·   USt {fmt_money(totals.tax_total)}"
            f"   ·   Brutto {fmt_money(totals.grand_total)}   ")
        self._update_title(inv)

    def _update_title(self, inv: Invoice | None = None) -> None:
        name = self.path.name if self.path else "Neue Rechnung"
        dirty = ""
        if inv is not None and self._saved_json is not None and inv.to_json() != self._saved_json:
            dirty = " *"
        self.setWindowTitle(f"{name}{dirty} – {APP_NAME}")

    # =========================================================== Dateiaktionen
    def _confirm_discard(self) -> bool:
        try:
            current = self.collect(strict=False).to_json()
        except Exception:  # noqa: BLE001
            current = None
        if self._saved_json is None or current == self._saved_json:
            return True
        answer = QMessageBox.question(
            self, APP_NAME, "Die aktuelle Rechnung wurde geändert. Änderungen speichern?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel)
        if answer == QMessageBox.StandardButton.Save:
            return self.save_invoice()
        return answer == QMessageBox.StandardButton.Discard

    def new_invoice(self, confirm: bool = True) -> None:
        if confirm and not self._confirm_discard():
            return
        template = self.template_store.default_template()
        inv = blank_invoice()
        if template is not None:
            inv = apply_template(template, inv)
        self._start_invoice(inv)
        self.tabs.setCurrentIndex(TAB_SELLER if template is None else TAB_BUYER)

    def _start_invoice(self, inv: Invoice) -> None:
        """Zeigt eine neue (ungespeicherte) Rechnung mit nächster Rechnungsnummer an."""
        last = self.settings.value("last_number", "", str)
        inv.number = next_number(last) if last else f"RE-{inv.issue_date.year}-0001"
        self.path = None
        self.populate(inv)
        if not inv.items:
            self.items.add_row()
        self._mark_saved()

    def load_sample(self, name: str) -> None:
        if not self._confirm_discard():
            return
        self.path = None
        self.populate(SAMPLES[name](date.today()))
        self._mark_saved()
        self.tabs.setCurrentIndex(TAB_ITEMS)
        self.statusBar().showMessage(f"Beispiel „{name}“ geladen (fiktive Daten).", 5000)

    def open_invoice(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Rechnung öffnen", self._last_dir(),
                                              "AutoFERD-Rechnung (*.json)")
        if not path:
            return
        try:
            inv = Invoice.load(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, APP_NAME, f"Datei konnte nicht gelesen werden:\n{exc}")
            return
        self.path = Path(path)
        self._remember_dir(path)
        self.populate(inv)
        self._mark_saved()

    def save_invoice(self) -> bool:
        if self.path is None:
            return self.save_invoice_as()
        try:
            inv = self.collect()
        except ValueError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return False
        inv.save(self.path)
        self._mark_saved(inv)
        self.statusBar().showMessage(f"Gespeichert: {self.path}", 4000)
        return True

    def save_invoice_as(self) -> bool:
        name = self.number.text().strip() or "rechnung"
        suggestion = str(Path(self._last_dir()) / f"{name}.json")
        path, _ = QFileDialog.getSaveFileName(self, "Rechnung speichern", suggestion,
                                              "AutoFERD-Rechnung (*.json)")
        if not path:
            return False
        if not path.lower().endswith(".json"):
            path += ".json"
        self.path = Path(path)
        self._remember_dir(path)
        return self.save_invoice()

    def _mark_saved(self, inv: Invoice | None = None) -> None:
        try:
            self._saved_json = (inv or self.collect(strict=False)).to_json()
        except Exception:  # noqa: BLE001
            self._saved_json = None
        self._update_title(inv)

    # =========================================================== Vorlagen
    def save_as_template(self, parts=DEFAULT_PARTS) -> InvoiceTemplate | None:
        inv = self._collect_or_warn()
        if inv is None:
            return None
        dlg = SaveTemplateDialog(self, self.template_store, inv, parts=parts)
        dlg.exec()
        if dlg.saved is not None:
            self.statusBar().showMessage(f"Vorlage „{dlg.saved.name}“ gespeichert.", 5000)
        return dlg.saved

    def manage_templates(self) -> None:
        dlg = TemplateManagerDialog(self, self.template_store)
        dlg.exec()
        if dlg.result_action is None:
            return
        mode, name = dlg.result_action
        if mode == "new":
            self.new_from_template(name)
        else:
            self.apply_template_to_current(name)

    def _load_template_or_warn(self, name: str) -> InvoiceTemplate | None:
        try:
            return self.template_store.load(name)
        except TemplateError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return None

    def new_from_template(self, name: str) -> bool:
        template = self._load_template_or_warn(name)
        if template is None or not self._confirm_discard():
            return False
        self._start_invoice(apply_template(template, blank_invoice()))
        self.tabs.setCurrentIndex(TAB_BUYER if "empfaenger" not in template.parts
                                  else TAB_ITEMS)
        self.statusBar().showMessage(f"Neue Rechnung aus Vorlage „{template.name}“.", 5000)
        return True

    def apply_template_to_current(self, name: str) -> bool:
        template = self._load_template_or_warn(name)
        if template is None:
            return False
        self.populate(apply_template(template, self.collect(strict=False)))
        self.statusBar().showMessage(
            f"Vorlage „{template.name}“ übernommen: {template.summary()}.", 6000)
        return True

    # =========================================================== Prüfung & Export
    def _collect_or_warn(self) -> Invoice | None:
        try:
            return self.collect()
        except ValueError as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))
            return None

    def run_check(self) -> ValidationReport | None:
        inv = self._collect_or_warn()
        if inv is None:
            return None
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            report = validate_invoice(inv)
        finally:
            QApplication.restoreOverrideCursor()
        self.show_report(report, PROFILES[inv.profile]["xmp_level"])
        return report

    def show_report(self, report: ValidationReport, profile_label: str = "") -> None:
        self.findings.clear()
        style = self.style()
        for f in report.findings:
            item = QTreeWidgetItem([f.level, f.code, f.message, f.source])
            icon = (QStyle.StandardPixmap.SP_MessageBoxCritical if f.level == ERROR
                    else QStyle.StandardPixmap.SP_MessageBoxWarning)
            item.setIcon(0, style.standardIcon(icon))
            item.setData(0, Qt.ItemDataRole.UserRole, f.field)
            item.setToolTip(2, f.message)
            self.findings.addTopLevelItem(item)
        n_err, n_warn = len(report.errors), len(report.warnings)
        if n_err:
            text = f"✖ {n_err} Fehler, {n_warn} Warnung(en) – bitte korrigieren."
            state = "error"
        else:
            extra = "" if report.schematron_checked else " (ohne Schematron)"
            text = (f"✔ Keine Fehler – ZUGFeRD-konform{extra}"
                    + (f", Profil {profile_label}" if profile_label else "")
                    + (f" · {n_warn} Hinweis(e)" if n_warn else ""))
            state = "ok"
        self.check_summary.setText(text)
        set_state(self.check_summary, state)
        self.tabs.setCurrentIndex(TAB_CHECK)

    def _goto_finding(self, item: QTreeWidgetItem, _col: int = 0) -> None:
        key = item.data(0, Qt.ItemDataRole.UserRole) or ""
        target = self._field_map.get(key)
        if target is None and key.startswith("items"):
            target = self._field_map["items"]
            row = int(key.split(".")[1]) if "." in key else 0
            self.items.table.selectRow(row)
        if target is None:
            return
        tab, widget = target
        self.tabs.setCurrentIndex(tab)
        widget.setFocus()

    def preview_path(self) -> Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", self.number.text().strip() or "rechnung")
        return Path(tempfile.gettempdir()) / f"AutoFERD-Vorschau-{safe}.pdf"

    def preview_pdf(self, open_file: bool = True) -> Path | None:
        """Sichtteil ohne Pflichtprüfung erzeugen und öffnen (z. B. für Logo-Platzierung)."""
        inv = self._collect_or_warn()
        if inv is None:
            return None
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            result = build(inv, strict=False, schematron=False)
            path = self.preview_path()
            path.write_bytes(result.pdf)
        except Exception as exc:  # noqa: BLE001
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, APP_NAME, f"Vorschau konnte nicht erstellt werden:\n{exc}")
            return None
        QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(f"Vorschau (nicht zum Versand geprüft): {path}", 6000)
        if open_file:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        return path

    def create_pdf(self) -> None:
        report = self.run_check()
        if report is None:
            return
        if report.has_errors:
            QMessageBox.warning(self, APP_NAME, "Die Rechnung enthält noch Fehler. Bitte die "
                                "markierten Punkte korrigieren und erneut erstellen.")
            return
        inv = self.collect()
        suggestion = str(Path(self._last_dir()) / f"{inv.number or 'rechnung'}.pdf")
        path, _ = QFileDialog.getSaveFileName(self, "ZUGFeRD-PDF speichern", suggestion,
                                              "PDF-Dateien (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            build_to_file(inv, path)
        except InvoiceInvalidError as exc:
            QApplication.restoreOverrideCursor()
            self.show_report(exc.report)
            return
        except Exception as exc:  # noqa: BLE001
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, APP_NAME, f"PDF konnte nicht erstellt werden:\n{exc}")
            return
        QApplication.restoreOverrideCursor()
        self._remember_dir(path)
        self.settings.setValue("last_number", inv.number)
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(f"ZUGFeRD-PDF erstellt:\n{path}\n\nProfil: "
                    f"{PROFILES[inv.profile]['xmp_level']} · eingebettet: "
                    f"{PROFILES[inv.profile]['filename']}")
        open_btn = box.addButton("PDF öffnen", QMessageBox.ButtonRole.AcceptRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _xml_or_warn(self) -> tuple[Invoice, bytes] | None:
        inv = self._collect_or_warn()
        if inv is None:
            return None
        if not inv.items:
            QMessageBox.information(self, APP_NAME, "Bitte zuerst Positionen erfassen.")
            return None
        return inv, build_xml(inv)

    def show_xml(self) -> None:
        res = self._xml_or_warn()
        if res is None:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(f"{PROFILES[res[0].profile]['filename']} – Vorschau")
        dlg.resize(820, 640)
        lay = QVBoxLayout(dlg)
        view = QPlainTextEdit(res[1].decode("utf-8"))
        view.setReadOnly(True)
        view.setFont(QFont("Monospace", 9))
        lay.addWidget(view)
        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        bb.rejected.connect(dlg.reject)
        lay.addWidget(bb)
        dlg.exec()

    def export_xml(self) -> None:
        res = self._xml_or_warn()
        if res is None:
            return
        inv, xml = res
        suggestion = str(Path(self._last_dir()) / f"{inv.number or 'rechnung'}.xml")
        path, _ = QFileDialog.getSaveFileName(self, "XML exportieren", suggestion,
                                              "XML-Dateien (*.xml)")
        if path:
            Path(path).write_bytes(xml)
            self.statusBar().showMessage(f"XML gespeichert: {path}", 4000)

    def check_existing_pdf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "ZUGFeRD-PDF prüfen", self._last_dir(),
                                              "PDF-Dateien (*.pdf)")
        if not path:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            report = validate_pdf(path)
        finally:
            QApplication.restoreOverrideCursor()
        if not report.findings:
            report.findings.append(Finding("Hinweis", "OK", f"{Path(path).name}: XML, XMP, XSD "
                                           "und Schematron ohne Befund.", source="PDF"))
        self.show_report(report)

    # =========================================================== Sonstiges
    def _last_dir(self) -> str:
        return self.settings.value("last_dir", str(Path.home()), str)

    def _remember_dir(self, path: str) -> None:
        self.settings.setValue("last_dir", str(Path(path).parent))

    def about(self) -> None:
        QMessageBox.about(
            self, f"Über {APP_NAME}",
            f"<b>{APP_NAME} {__version__}</b><br><br>"
            "Erstellt E-Rechnungen nach ZUGFeRD 2.5 / Factur-X 1.09 "
            "(PDF/A-3 mit eingebettetem XML, UN/CEFACT CII).<br>"
            "Profile: EN 16931 und XRECHNUNG 3.0.<br><br>"
            "Prüfung: Pflichtangaben (DE/AT), XSD und EN-16931-Schematron.<br><br>"
            "Hinweis: Keine Steuer- oder Rechtsberatung.")

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt-API)
        if self._confirm_discard():
            event.accept()
        else:
            event.ignore()
