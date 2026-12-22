"""Main window of AutoFERD."""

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
from ..calc import compute, default_rate
from ..cii import build_xml
from ..codes import (
    COMMON_VAT_RATES,
    INVOICE_TYPES,
    PAYMENT_MEANS,
    PAYMENT_MEANS_DIRECT_DEBIT,
    PROFILES,
)
from ..i18n import SUPPORTED_LANGUAGES, get_language, tr
from ..model import INVOICE_LANGUAGES, Invoice, to_decimal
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
from ..validate import ERROR, INFO, Finding, ValidationReport, validate_invoice, validate_pdf
from .items import ItemsWidget
from .prepayments import PrepaymentTable
from .style import app_icon, primary_icon, set_state, std_icon
from .templates_dialog import SaveTemplateDialog, TemplateManagerDialog
from .widgets import (
    BankForm,
    DeliveryAddressForm,
    DesignForm,
    LogoForm,
    OptionalDate,
    PartyForm,
    edit_number,
    from_qdate,
    make_combo,
    make_date_edit,
    set_combo,
    to_qdate,
)

TAB_SELLER, TAB_BUYER, TAB_INVOICE, TAB_ITEMS, TAB_DESIGN, TAB_CHECK = range(6)
ALL_BUT_SETTINGS = tuple(p for p in PARTS if p != "settings")
UI_LANGUAGE_KEY = "ui_language"


def _scroll(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidget(widget)
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    return area


def next_number(last: str) -> str:
    """Increment the last group of digits of an invoice number (RE-2026-0007 → RE-2026-0008)."""
    match = re.search(r"(\d+)(?!.*\d)", last)
    if not match:
        return last + "-1"
    digits = match.group(1)
    return last[:match.start()] + str(int(digits) + 1).zfill(len(digits)) + last[match.end():]


def _safe_name(number: str) -> str:
    """File name suggestion for an invoice number (without path separators)."""
    return re.sub(r"[^\w.-]+", "_", number.strip()).strip("._") or tr("invoice")


class MainWindow(QMainWindow):
    def __init__(self, settings: QSettings | None = None,
                 template_store: TemplateStore | None = None):
        super().__init__()
        self._currency = "EUR"
        self.settings = settings or QSettings(APP_NAME, APP_NAME)
        self.template_store = template_store or TemplateStore()
        legacy = self.settings.value("template", "", str)
        if legacy:  # take over the seller template of the pre-release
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

    # =========================================================== layout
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
        subtitle = QLabel(tr("E-invoices according to ZUGFeRD 2.5 · Factur-X 1.09 · XRechnung 3.0"))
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
        caption = QLabel(tr("Amount due"))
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
        self.seller_form = PartyForm(tr("Seller (your company)"), seller=True)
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
        tpl = QGroupBox(tr("Templates"))
        tl = QVBoxLayout(tpl)
        info = QLabel(tr("Save seller, logo, payment terms and design as a template – the "
                         "default template pre-fills every new invoice."))
        info.setWordWrap(True)
        tl.addWidget(info)
        b1 = QPushButton(tr("Save as template…"))
        b1.clicked.connect(lambda: self.save_as_template(DEFAULT_PARTS))
        b2 = QPushButton(tr("Manage templates…"))
        b2.clicked.connect(self.manage_templates)
        tl.addWidget(b1)
        tl.addWidget(b2)
        right.addWidget(tpl)
        right.addStretch(1)
        lay.addWidget(self.seller_form, 3, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(right, 2)
        self.tabs.addTab(_scroll(page), tr("1 · Seller"))
        for key, w in self.seller_form.fields.items():
            self._field_map[f"seller.{key}"] = (TAB_SELLER, w)
        for key, w in self.bank_form.fields.items():
            self._field_map[f"bank.{key}"] = (TAB_SELLER, w)
        self._field_map["logo"] = (TAB_SELLER, self.logo_form.choose_button)

    def _build_buyer_tab(self) -> None:
        page = QWidget()
        lay = QHBoxLayout(page)
        self.buyer_form = PartyForm(tr("Buyer"), seller=False)
        self.buyer_form.changed.connect(self._on_changed)
        refs = QGroupBox(tr("References"))
        form = QFormLayout(refs)
        self.buyer_reference = QLineEdit()
        self.buyer_reference.setPlaceholderText(tr("e.g. 04011000-12345-34"))
        self.buyer_reference.setToolTip(tr("BT-10 – the Leitweg-ID for German public authorities"))
        self.buyer_ref_label = QLabel(tr("Buyer reference / Leitweg-ID"))
        form.addRow(self.buyer_ref_label, self.buyer_reference)
        self.order_reference = QLineEdit()
        self.order_reference.setToolTip("BT-13")
        form.addRow(tr("Purchase order no."), self.order_reference)
        self.contract_reference = QLineEdit()
        self.contract_reference.setToolTip("BT-12")
        form.addRow(tr("Contract no."), self.contract_reference)
        self.ship_to_form = DeliveryAddressForm()
        self.ship_to_form.changed.connect(self._on_changed)
        dd = QGroupBox(tr("SEPA direct debit mandate"))
        dform = QFormLayout(dd)
        self.mandate_reference = QLineEdit()
        self.mandate_reference.setToolTip(tr("BT-89 – unique mandate reference"))
        dform.addRow(tr("Mandate reference"), self.mandate_reference)
        self.debtor_iban = QLineEdit()
        self.debtor_iban.setPlaceholderText(tr("IBAN of the buyer"))
        self.debtor_iban.setToolTip(tr("BT-91 – account to be debited"))
        dform.addRow(tr("Buyer's IBAN"), self.debtor_iban)
        self.direct_debit_box = dd
        for w in (self.buyer_reference, self.order_reference, self.contract_reference,
                  self.mandate_reference, self.debtor_iban):
            w.textChanged.connect(self._on_changed)
        right = QVBoxLayout()
        right.addWidget(refs)
        right.addWidget(dd)
        right.addWidget(self.ship_to_form)
        right.addStretch(1)
        lay.addWidget(self.buyer_form, 3, Qt.AlignmentFlag.AlignTop)
        lay.addLayout(right, 2)
        self.tabs.addTab(_scroll(page), tr("2 · Buyer"))
        for key, w in self.buyer_form.fields.items():
            self._field_map[f"buyer.{key}"] = (TAB_BUYER, w)
        self._field_map["buyer_reference"] = (TAB_BUYER, self.buyer_reference)
        self._field_map["order_reference"] = (TAB_BUYER, self.order_reference)
        self._field_map["mandate_reference"] = (TAB_BUYER, self.mandate_reference)
        self._field_map["debtor_iban"] = (TAB_BUYER, self.debtor_iban)
        for key, w in self.ship_to_form.fields.items():
            self._field_map[f"ship_to.{key}"] = (TAB_BUYER, w)

    def _build_invoice_tab(self) -> None:
        page = QWidget()
        outer = QVBoxLayout(page)
        lay = QHBoxLayout()
        outer.addLayout(lay)

        left = QGroupBox(tr("Invoice"))
        form = QFormLayout(left)
        self.profile = QComboBox()
        for key, meta in PROFILES.items():
            self.profile.addItem(tr(meta["label"]), key)
        self.profile.currentIndexChanged.connect(self._on_profile)
        form.addRow(tr("ZUGFeRD profile"), self.profile)
        self.type_code = make_combo(INVOICE_TYPES)
        form.addRow(tr("Invoice type"), self.type_code)
        self.language = QComboBox()
        for code in INVOICE_LANGUAGES:
            self.language.addItem(SUPPORTED_LANGUAGES[code], code)
        self.language.setToolTip(tr("Language of the PDF and of the default texts"))
        self.language.currentIndexChanged.connect(self._on_language)
        form.addRow(tr("Invoice language"), self.language)
        self.number = QLineEdit()
        self.number.setPlaceholderText(tr("sequential number, e.g. RE-2026-0001"))
        form.addRow(tr("Invoice number *"), self.number)
        self.issue_date = make_date_edit()
        form.addRow(tr("Invoice date *"), self.issue_date)

        self.mode_group = QButtonGroup(self)
        mode_row = QWidget()
        ml = QHBoxLayout(mode_row)
        ml.setContentsMargins(0, 0, 0, 0)
        for i, text in enumerate((tr("Delivery date"), tr("Service period"), tr("not specified"))):
            rb = QRadioButton(text)
            self.mode_group.addButton(rb, i)
            ml.addWidget(rb)
        self.mode_group.idToggled.connect(self._on_mode)
        form.addRow(tr("Supply"), mode_row)
        self.delivery_date = make_date_edit()
        form.addRow(tr("Delivery date"), self.delivery_date)
        per = QWidget()
        pl = QHBoxLayout(per)
        pl.setContentsMargins(0, 0, 0, 0)
        self.period_start = make_date_edit()
        self.period_end = make_date_edit()
        pl.addWidget(self.period_start)
        pl.addWidget(QLabel(tr("to")))
        pl.addWidget(self.period_end)
        form.addRow(tr("Service period"), per)
        self.preceding_invoice = QLineEdit()
        self.preceding_invoice.setToolTip(tr("BT-25 – for credit notes and corrections"))
        form.addRow(tr("Refers to invoice no."), self.preceding_invoice)
        self.preceding_date = OptionalDate(tr("dated"))
        form.addRow(tr("Date of that invoice"), self.preceding_date)
        self.note = QPlainTextEdit()
        self.note.setPlaceholderText(tr("Free text, e.g. thanks or project reference (BT-22)"))
        self.note.setMaximumHeight(90)
        form.addRow(tr("Remark"), self.note)

        right = QGroupBox(tr("Payment"))
        pform = QFormLayout(right)
        self.due_date = OptionalDate(tr("due on"))
        pform.addRow(tr("Due date"), self.due_date)
        due_row = QWidget()
        dl = QHBoxLayout(due_row)
        dl.setContentsMargins(0, 0, 0, 0)
        self.due_days = QSpinBox()
        self.due_days.setRange(0, 365)
        self.due_days.setSuffix(tr(" days"))
        self.due_days.setValue(14)
        self.due_days.setMinimumWidth(100)
        btn = QPushButton(tr("Set due date"))
        btn.setToolTip(tr("Due date = invoice date + payment period"))
        btn.clicked.connect(self._apply_due_days)
        dl.addWidget(self.due_days)
        dl.addWidget(btn)
        dl.addStretch(1)
        pform.addRow(tr("Payment period"), due_row)
        self.payment_terms = QLineEdit()
        self.payment_terms.setPlaceholderText(tr("e.g. Payable within 14 days without deduction."))
        pform.addRow(tr("Payment terms"), self.payment_terms)
        discount_row = QWidget()
        disc = QHBoxLayout(discount_row)
        disc.setContentsMargins(0, 0, 0, 0)
        self.discount_percent = QLineEdit()
        self.discount_percent.setPlaceholderText("0")
        self.discount_percent.setMaximumWidth(70)
        self.discount_days = QSpinBox()
        self.discount_days.setRange(0, 365)
        self.discount_days.setSuffix(tr(" days"))
        self.discount_days.setMinimumWidth(100)
        disc.addWidget(self.discount_percent)
        disc.addWidget(QLabel(tr("% within")))
        disc.addWidget(self.discount_days)
        disc.addStretch(1)
        discount_row.setToolTip(tr("Early payment discount (Skonto); written to BT-20 in the "
                                   "structured XRechnung syntax #SKONTO#"))
        pform.addRow(tr("Early payment discount"), discount_row)
        self.payment_means = make_combo(PAYMENT_MEANS)
        self.payment_means.currentIndexChanged.connect(self._on_payment_means)
        pform.addRow(tr("Payment means"), self.payment_means)
        self.creditor_id = QLineEdit()
        self.creditor_id.setPlaceholderText(tr("e.g. DE98ZZZ09999999999"))
        self.creditor_id.setToolTip(tr("BT-90 – SEPA creditor identifier of the seller"))
        self.creditor_id_label = QLabel(tr("Creditor ID"))
        pform.addRow(self.creditor_id_label, self.creditor_id)
        self.payment_reference = QLineEdit()
        self.payment_reference.setPlaceholderText(
            tr("Remittance information (empty = invoice number)"))
        pform.addRow(tr("Payment reference"), self.payment_reference)
        self.prepaid = QLineEdit()
        self.prepaid.setPlaceholderText("0")
        self.prepaid.setToolTip(tr("BT-113 – amounts already paid (advance payments)"))
        pform.addRow(tr("Already paid"), self.prepaid)
        pform.addRow(tr("Currency"), QLabel("EUR"))

        for w in (self.number, self.payment_terms, self.payment_reference, self.prepaid,
                  self.preceding_invoice, self.discount_percent, self.creditor_id):
            w.textChanged.connect(self._on_changed)
        for w in (self.issue_date, self.delivery_date, self.period_start, self.period_end):
            w.dateChanged.connect(self._on_changed)
        for w in (self.type_code, self.payment_means):
            w.currentIndexChanged.connect(self._on_changed)
        self.note.textChanged.connect(self._on_changed)
        self.discount_days.valueChanged.connect(self._on_changed)
        self.due_date.changed.connect(self._on_changed)
        self.preceding_date.changed.connect(self._on_changed)

        lay.addWidget(left, 1, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(right, 1, Qt.AlignmentFlag.AlignTop)
        self.prepayments = PrepaymentTable()
        self.prepayments.changed.connect(self._on_changed)
        outer.addWidget(self.prepayments)
        outer.addStretch(1)
        self.tabs.addTab(_scroll(page), tr("3 · Invoice"))
        self._field_map["prepayments"] = (TAB_INVOICE, self.prepayments.table)
        for key, w in (("number", self.number), ("type_code", self.type_code),
                       ("profile", self.profile), ("delivery_date", self.delivery_date),
                       ("period_start", self.period_start), ("due_date", self.due_date),
                       ("payment_means", self.payment_means), ("prepaid_amount", self.prepaid),
                       ("preceding_invoice", self.preceding_invoice),
                       ("language", self.language), ("creditor_id", self.creditor_id),
                       ("cash_discount_percent", self.discount_percent),
                       ("cash_discount_days", self.discount_days)):
            self._field_map[key] = (TAB_INVOICE, w)

    def _build_items_tab(self) -> None:
        self.items = ItemsWidget()
        self.items.changed.connect(self._on_changed)
        self.tabs.addTab(_scroll(self.items), tr("4 · Lines"))
        self._field_map["items"] = (TAB_ITEMS, self.items.table)
        # new prepayments use the default VAT rate of the lines
        self.items.rate_combo.editTextChanged.connect(self._sync_prepayment_rate)
        self.items.rate_applied.connect(
            lambda rate: self.prepayments.apply_rate(Decimal(rate)))
        self._field_map["allowances_charges"] = (TAB_ITEMS, self.items.allowances.table)

    def _build_design_tab(self) -> None:
        page = QWidget()
        lay = QVBoxLayout(page)
        self.design_form = DesignForm()
        self.design_form.changed.connect(self._on_changed)
        lay.addWidget(self.design_form, 0, Qt.AlignmentFlag.AlignTop)
        lay.addStretch(1)
        row = QHBoxLayout()
        preview = QPushButton(tr("PDF preview"))
        preview.clicked.connect(lambda: self.preview_pdf())
        save = QPushButton(tr("Save design as template…"))
        save.clicked.connect(lambda: self.save_as_template(("design",)))
        row.addWidget(preview)
        row.addWidget(save)
        row.addStretch(1)
        lay.addLayout(row)
        self.tabs.addTab(_scroll(page), tr("5 · Design"))
        self._field_map["design.accent_color"] = (TAB_DESIGN, self.design_form.color_edit)
        self._field_map["design.footer_note"] = (TAB_DESIGN, self.design_form.footer)

    def _build_check_tab(self) -> None:
        page = QWidget()
        lay = QVBoxLayout(page)
        self.check_summary = QLabel(tr("Not checked yet – \u201cCheck\u201d (F5) validates the "
                                       "invoice against EN 16931 and ZUGFeRD."))
        self.check_summary.setObjectName("CheckSummary")
        self.check_summary.setWordWrap(True)
        lay.addWidget(self.check_summary)
        self.findings = QTreeWidget()
        self.findings.setHeaderLabels([tr("Level"), tr("Rule"), tr("Message"), tr("Source")])
        self.findings.setRootIsDecorated(False)
        self.findings.setWordWrap(True)
        self.findings.setColumnWidth(0, 90)
        self.findings.setColumnWidth(1, 180)
        self.findings.setColumnWidth(2, 700)
        self.findings.itemDoubleClicked.connect(self._goto_finding)
        lay.addWidget(self.findings, 1)
        hint = QLabel(tr("Double-click a message to jump to the affected field."))
        hint.setObjectName("Hint")
        lay.addWidget(hint)
        row = QHBoxLayout()
        for text, slot in ((tr("Check"), self.run_check), (tr("PDF preview"), self.preview_pdf),
                           (tr("Show XML…"), self.show_xml),
                           (tr("Export XML…"), self.export_xml),
                           (tr("Check existing ZUGFeRD PDF…"), self.check_existing_pdf)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch(1)
        self.create_button = QPushButton(tr("Create ZUGFeRD PDF…"))
        self.create_button.setObjectName("Primary")
        self.create_button.setIcon(primary_icon())
        self.create_button.clicked.connect(self.create_pdf)
        row.addWidget(self.create_button)
        lay.addLayout(row)
        self.tabs.addTab(page, tr("6 · Check && export"))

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

        m = mb.addMenu(tr("&File"))
        a_new = act(m, tr("New invoice"), lambda: self.new_invoice(), QKeySequence.StandardKey.New,
                    "SP_FileIcon")
        act(m, tr("New invoice from template…"), self.manage_templates, "Ctrl+Shift+N",
            "SP_FileDialogDetailedView")
        a_open = act(m, tr("Open…"), self.open_invoice, QKeySequence.StandardKey.Open,
                     "SP_DialogOpenButton")
        a_save = act(m, tr("Save"), self.save_invoice, QKeySequence.StandardKey.Save,
                     "SP_DialogSaveButton")
        act(m, tr("Save as…"), self.save_invoice_as, QKeySequence.StandardKey.SaveAs)
        m.addSeparator()
        samples = m.addMenu(tr("Load sample invoice"))
        for name in SAMPLES:
            act(samples, tr(name), lambda _=False, n=name: self.load_sample(n))
        m.addSeparator()
        a_check = act(m, tr("Check"), self.run_check, "F5", "SP_DialogApplyButton")
        a_preview = act(m, tr("PDF preview"), self.preview_pdf, "Ctrl+P",
                        "SP_FileDialogContentsView")
        a_create = act(m, tr("Create ZUGFeRD PDF…"), self.create_pdf, "Ctrl+E")
        a_create.setIcon(primary_icon())
        act(m, tr("Export XML…"), self.export_xml)
        act(m, tr("Check existing ZUGFeRD PDF…"), self.check_existing_pdf)
        m.addSeparator()
        act(m, tr("Quit"), self.close, QKeySequence.StandardKey.Quit)

        m = mb.addMenu(tr("&Templates"))
        act(m, tr("New invoice from template…"), self.manage_templates,
            icon="SP_FileDialogDetailedView")
        act(m, tr("Save current invoice as template…"),
            lambda: self.save_as_template(ALL_BUT_SETTINGS), "Ctrl+Shift+S")
        act(m, tr("Save seller && design as template…"),
            lambda: self.save_as_template(DEFAULT_PARTS))
        act(m, tr("Manage templates…"), self.manage_templates)

        m = mb.addMenu(tr("&Settings"))
        lang_menu = m.addMenu(tr("User interface language"))
        current = get_language()
        for code, label in SUPPORTED_LANGUAGES.items():
            a = act(lang_menu, label, lambda _=False, c=code: self.set_ui_language(c))
            a.setCheckable(True)
            a.setChecked(code == current)

        m = mb.addMenu(tr("&Help"))
        act(m, tr("About AutoFERD"), self.about)

        # toolbar: frequent actions with icons, main action highlighted on the right
        tb = self.addToolBar(tr("Actions"))
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        a_tpl = act(None, tr("From template"), self.manage_templates,
                    icon="SP_FileDialogDetailedView")
        a_tpl.setToolTip(tr("New invoice from template (Ctrl+Shift+N)"))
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

    # =========================================================== model <-> form
    def collect(self, strict: bool = True) -> Invoice:
        mode = self.mode_group.checkedId()
        number = self.number.text().strip()
        prepaid = self._number(self.prepaid, tr("Already paid"), strict)
        discount = self._number(self.discount_percent, tr("Early payment discount"), strict)
        direct_debit = self.payment_means.currentData() in PAYMENT_MEANS_DIRECT_DEBIT
        return Invoice(
            profile=self.profile.currentData(),
            language=self.language.currentData(),
            number=number,
            type_code=self.type_code.currentData(),
            issue_date=from_qdate(self.issue_date.date()),
            currency=self._currency,
            delivery_date=from_qdate(self.delivery_date.date()) if mode == 0 else None,
            period_start=from_qdate(self.period_start.date()) if mode == 1 else None,
            period_end=from_qdate(self.period_end.date()) if mode == 1 else None,
            due_date=self.due_date.value(),
            payment_terms=self.payment_terms.text(),
            payment_means=self.payment_means.currentData(),
            payment_reference=self.payment_reference.text().strip() or number,
            cash_discount_percent=discount,
            cash_discount_days=self.discount_days.value() if discount else 0,
            mandate_reference=self.mandate_reference.text().strip() if direct_debit else "",
            creditor_id=self.creditor_id.text().strip() if direct_debit else "",
            debtor_iban=self.debtor_iban.text().strip() if direct_debit else "",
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
            ship_to=self.ship_to_form.value(),
            bank=self.bank_form.value(),
            logo=self.logo_form.value(),
            design=self.design_form.value(),
            items=self.items.items(strict=strict),
            allowances_charges=self.items.allowances_charges(strict=strict),
            prepayments=self.prepayments.values(strict=strict),
            default_vat_rate=self._default_vat_rate(
                self.seller_form.fields["address.country"].currentData()),
        )

    @staticmethod
    def _number(edit: QLineEdit, label: str, strict: bool) -> Decimal:
        try:
            return to_decimal(edit.text(), lang=get_language())
        except ValueError as exc:
            if strict:
                raise ValueError(tr("\u201c{field}\u201d is not a valid number.",
                                    field=label)) from exc
            return Decimal("0")

    @staticmethod
    def _number_text(value: Decimal) -> str:
        return "" if not value else edit_number(value)

    def populate(self, inv: Invoice) -> None:
        self._loading = True
        # the form has no currency field: keep the loaded currency instead of forcing EUR
        self._currency = inv.currency or "EUR"
        try:
            set_combo(self.profile, inv.profile)
            set_combo(self.type_code, inv.type_code)
            set_combo(self.language, inv.language if inv.language in INVOICE_LANGUAGES else "de")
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
            self.prepaid.setText(self._number_text(inv.prepaid_amount))
            self.discount_percent.setText(self._number_text(inv.cash_discount_percent))
            self.discount_days.setValue(inv.cash_discount_days)
            self.mandate_reference.setText(inv.mandate_reference)
            self.creditor_id.setText(inv.creditor_id)
            self.debtor_iban.setText(inv.debtor_iban)
            self.ship_to_form.set_value(inv.ship_to)
            self.seller_form.set_value(inv.seller)
            self.buyer_form.set_value(inv.buyer)
            self.bank_form.set_value(inv.bank)
            self.logo_form.set_value(inv.logo)
            self.design_form.set_value(inv.design)
            self._on_seller_country()
            self.items.default_rate = default_rate(inv)
            self.items.set_items(inv.items)
            self.items.set_allowances_charges(inv.allowances_charges)
            self.prepayments.set_values(inv.prepayments)
            self.items.set_reasons(inv.exemption_reasons)
        finally:
            self._loading = False
        self._on_payment_means()
        self._on_profile()
        self._update_live()

    # =========================================================== events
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
        self.buyer_ref_label.setText(tr("Leitweg-ID *") if xr
                                     else tr("Buyer reference / Leitweg-ID"))
        self._on_changed()

    def _on_seller_country(self, *_args) -> None:
        country = self.seller_form.fields["address.country"].currentData()
        self.items.set_rate_options(country)   # keeps a default rate chosen by the user
        self.items.set_seller_country(country, self.language.currentData())

    def _sync_prepayment_rate(self, *_args) -> None:
        self.prepayments.default_rate = self.items.default_rate

    def _on_language(self, *_args) -> None:
        country = self.seller_form.fields["address.country"].currentData()
        self.items.set_seller_country(country, self.language.currentData())
        self._on_changed()

    def _default_vat_rate(self, country: str) -> Decimal | None:
        """The default rate to store: ``None`` if it is the usual rate of the country."""
        rate = self.items.default_vat_rate()
        standard = Decimal(COMMON_VAT_RATES.get(country, ["19"])[0])
        return None if rate is None or rate == standard else rate

    def _on_payment_means(self, *_args) -> None:
        direct_debit = self.payment_means.currentData() in PAYMENT_MEANS_DIRECT_DEBIT
        self.direct_debit_box.setVisible(direct_debit)
        self.creditor_id.setVisible(direct_debit)
        self.creditor_id_label.setVisible(direct_debit)
        self._on_changed()

    def _apply_due_days(self) -> None:
        self.due_date.set_value(from_qdate(self.issue_date.date())
                                + timedelta(days=self.due_days.value()))

    def _update_live(self) -> None:
        try:
            inv = self.collect(strict=True)
            totals = compute(inv)
        except Exception:  # noqa: BLE001 – the live display must never crash
            self.items.show_totals(None)
            self.total_label.setText(
                tr("Input incomplete (check the numbers marked in red)") + "   ")
            self.header_total.setText("–")
            return
        self.items.show_totals(totals, inv.currency)
        type_label = tr(INVOICE_TYPES.get(inv.type_code, "Invoice"))
        text = (f"{type_label} {inv.number or tr('(no number)')}"
                + (f" · {inv.buyer.name}" if inv.buyer.name else ""))
        metrics = self.header_number.fontMetrics()
        self.header_number.setText(metrics.elidedText(text, Qt.TextElideMode.ElideRight, 400))
        self.header_number.setToolTip(text)
        self.header_profile.setText(tr("Profile {profile}",
                                        profile=PROFILES[inv.profile]["xmp_level"]))
        lang = get_language()
        self.header_total.setText(fmt_money(totals.due_payable, inv.currency, lang))
        self.total_label.setText(tr(
            "Net {net}   ·   VAT {vat}   ·   Gross {gross}",
            net=fmt_money(totals.tax_basis_total, inv.currency, lang),
            vat=fmt_money(totals.tax_total, inv.currency, lang),
            gross=fmt_money(totals.grand_total, inv.currency, lang)) + "   ")
        self._update_title(inv)

    def _update_title(self, inv: Invoice | None = None) -> None:
        name = self.path.name if self.path else tr("New invoice")
        dirty = ""
        if inv is not None and self._saved_json is not None and inv.to_json() != self._saved_json:
            dirty = " *"
        self.setWindowTitle(f"{name}{dirty} – {APP_NAME}")

    # =========================================================== file actions
    def _confirm_discard(self) -> bool:
        try:
            current = self.collect(strict=False).to_json()
        except Exception:  # noqa: BLE001
            current = None
        if self._saved_json is None or current == self._saved_json:
            return True
        answer = QMessageBox.question(
            self, APP_NAME, tr("The current invoice has been changed. Save the changes?"),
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
        """Show a new (unsaved) invoice with the next invoice number."""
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
        self.statusBar().showMessage(
            tr("Sample \u201c{name}\u201d loaded (fictitious data).", name=tr(name)), 5000)

    def open_invoice(self) -> None:
        if not self._confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("Open invoice"), self._last_dir(),
                                              tr("AutoFERD invoice (*.json)"))
        if not path:
            return
        try:
            inv = Invoice.load(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, APP_NAME,
                                 tr("The file could not be read:") + f"\n{exc}")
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
        self.statusBar().showMessage(tr("Saved: {path}", path=self.path), 4000)
        return True

    def save_invoice_as(self) -> bool:
        name = self.number.text().strip() or tr("invoice")
        suggestion = str(Path(self._last_dir()) / f"{name}.json")
        path, _ = QFileDialog.getSaveFileName(self, tr("Save invoice"), suggestion,
                                              tr("AutoFERD invoice (*.json)"))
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

    # =========================================================== templates
    def save_as_template(self, parts=DEFAULT_PARTS) -> InvoiceTemplate | None:
        inv = self._collect_or_warn()
        if inv is None:
            return None
        dlg = SaveTemplateDialog(self, self.template_store, inv, parts=parts)
        dlg.exec()
        if dlg.saved is not None:
            self.statusBar().showMessage(
                tr("Template \u201c{name}\u201d saved.", name=dlg.saved.name), 5000)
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
        self.tabs.setCurrentIndex(TAB_BUYER if "buyer" not in template.parts else TAB_ITEMS)
        self.statusBar().showMessage(
            tr("New invoice from template \u201c{name}\u201d.", name=template.name), 5000)
        return True

    def apply_template_to_current(self, name: str) -> bool:
        template = self._load_template_or_warn(name)
        if template is None:
            return False
        self.populate(apply_template(template, self.collect(strict=False)))
        self.statusBar().showMessage(
            tr("Template \u201c{name}\u201d applied: {parts}.", name=template.name,
               parts=template.summary()), 6000)
        return True

    # =========================================================== validation & export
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
            item = QTreeWidgetItem([f.level_label, f.code, f.message, f.source_label])
            icon = {ERROR: QStyle.StandardPixmap.SP_MessageBoxCritical,
                    INFO: QStyle.StandardPixmap.SP_MessageBoxInformation}.get(
                f.level, QStyle.StandardPixmap.SP_MessageBoxWarning)
            item.setIcon(0, style.standardIcon(icon))
            item.setData(0, Qt.ItemDataRole.UserRole, f.field)
            item.setToolTip(2, f.message)
            self.findings.addTopLevelItem(item)
        n_err, n_warn = len(report.errors), len(report.warnings)
        if n_err:
            text = tr("✖ {errors} error(s), {warnings} warning(s) – please correct.",
                      errors=n_err, warnings=n_warn)
            state = "error"
        else:
            text = tr("✔ No errors – ZUGFeRD compliant")
            if not report.schematron_checked:
                text += " " + tr("(without Schematron)")
            if profile_label:
                text += ", " + tr("profile {profile}", profile=profile_label)
            if n_warn:
                text += " · " + tr("{n} note(s)", n=n_warn)
            state = "ok"
        self.check_summary.setText(text)
        set_state(self.check_summary, state)
        self.tabs.setCurrentIndex(TAB_CHECK)

    def _goto_finding(self, item: QTreeWidgetItem, _col: int = 0) -> None:
        key = item.data(0, Qt.ItemDataRole.UserRole) or ""
        target = self._field_map.get(key)
        for prefix, table in (("items", self.items.table),
                              ("allowances_charges", self.items.allowances.table),
                              ("prepayments", self.prepayments.table)):
            if target is None and key.startswith(prefix):
                target = self._field_map[prefix]
                row = int(key.split(".")[1]) if "." in key else 0
                table.selectRow(row)
        if target is None:
            return
        tab, widget = target
        self.tabs.setCurrentIndex(tab)
        widget.setFocus()

    def preview_path(self) -> Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", self.number.text().strip() or "invoice")
        return Path(tempfile.gettempdir()) / f"AutoFERD-preview-{safe}.pdf"

    def preview_pdf(self, open_file: bool = True) -> Path | None:
        """Create and open the visual invoice without validation (e.g. to place the logo)."""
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
            QMessageBox.critical(self, APP_NAME,
                                 tr("The preview could not be created:") + f"\n{exc}")
            return None
        QApplication.restoreOverrideCursor()
        self.statusBar().showMessage(tr("Preview (not validated for sending): {path}", path=path),
                                     6000)
        if open_file:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        return path

    def create_pdf(self) -> None:
        report = self.run_check()
        if report is None:
            return
        if report.has_errors:
            QMessageBox.warning(self, APP_NAME, tr("The invoice still contains errors. Please "
                                                   "correct the marked items and try again."))
            return
        inv = self.collect()
        suggestion = str(Path(self._last_dir()) / f"{_safe_name(inv.number)}.pdf")
        path, _ = QFileDialog.getSaveFileName(self, tr("Save ZUGFeRD PDF"), suggestion,
                                              tr("PDF files (*.pdf)"))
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
            QMessageBox.critical(self, APP_NAME,
                                 tr("The PDF could not be created:") + f"\n{exc}")
            return
        QApplication.restoreOverrideCursor()
        self._remember_dir(path)
        self.settings.setValue("last_number", inv.number)
        box = QMessageBox(self)
        box.setWindowTitle(APP_NAME)
        box.setIcon(QMessageBox.Icon.Information)
        box.setText(tr("ZUGFeRD PDF created:\n{path}\n\nProfile: {profile} · embedded: {xml}",
                       path=path, profile=PROFILES[inv.profile]["xmp_level"],
                       xml=PROFILES[inv.profile]["filename"]))
        open_btn = box.addButton(tr("Open PDF"), QMessageBox.ButtonRole.AcceptRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() is open_btn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _xml_or_warn(self) -> tuple[Invoice, bytes] | None:
        inv = self._collect_or_warn()
        if inv is None:
            return None
        if not inv.items:
            QMessageBox.information(self, APP_NAME, tr("Please enter invoice lines first."))
            return None
        return inv, build_xml(inv)

    def show_xml(self) -> None:
        res = self._xml_or_warn()
        if res is None:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle(tr("{name} – preview", name=PROFILES[res[0].profile]["filename"]))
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
        suggestion = str(Path(self._last_dir()) / f"{_safe_name(inv.number)}.xml")
        path, _ = QFileDialog.getSaveFileName(self, tr("Export XML"), suggestion,
                                              tr("XML files (*.xml)"))
        if path:
            Path(path).write_bytes(xml)
            self.statusBar().showMessage(tr("XML saved: {path}", path=path), 4000)

    def check_existing_pdf(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, tr("Check ZUGFeRD PDF"), self._last_dir(),
                                              tr("PDF files (*.pdf)"))
        if not path:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            report = validate_pdf(path)
        finally:
            QApplication.restoreOverrideCursor()
        if not report.findings:
            report.findings.append(Finding(INFO, "OK", tr("{name}: XML, XMP, XSD and Schematron "
                                                          "without findings.",
                                                          name=Path(path).name), source="PDF"))
        self.show_report(report)

    # =========================================================== misc
    def _last_dir(self) -> str:
        return self.settings.value("last_dir", str(Path.home()), str)

    def _remember_dir(self, path: str) -> None:
        self.settings.setValue("last_dir", str(Path(path).parent))

    def set_ui_language(self, code: str) -> None:
        """Store the UI language; it takes effect after a restart."""
        self.settings.setValue(UI_LANGUAGE_KEY, code)
        for action in self.findChildren(QAction):
            if action.isCheckable() and action.text() in SUPPORTED_LANGUAGES.values():
                action.setChecked(action.text() == SUPPORTED_LANGUAGES[code])
        if code != get_language():
            QMessageBox.information(self, APP_NAME, tr(
                "The user interface language will change the next time AutoFERD is started.",
                code))

    def about(self) -> None:
        QMessageBox.about(
            self, tr("About {app}", app=APP_NAME),
            f"<b>{APP_NAME} {__version__}</b><br><br>"
            + tr("Creates e-invoices according to ZUGFeRD 2.5 / Factur-X 1.09 (PDF/A-3 with "
                 "embedded XML, UN/CEFACT CII).<br>Profiles: EN 16931 and XRECHNUNG 3.0."
                 "<br><br>Validation: mandatory fields (DE/AT), XSD and EN 16931 Schematron."
                 "<br><br>Open source under the MIT licence – {url}<br><br>"
                 "Note: no tax or legal advice.",
                 url="<a href='https://github.com/renebier/AutoFeRD'>"
                     "github.com/renebier/AutoFeRD</a>"))

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt API)
        if self._confirm_discard():
            event.accept()
        else:
            event.ignore()
