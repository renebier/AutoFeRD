"""Invoice validation: mandatory fields (DE/AT/XRechnung), XSD and EN 16931 Schematron."""

from __future__ import annotations

import os
import re
import threading
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from lxml import etree

from .calc import Totals, compute, line_base, line_net
from .codes import (
    EU_COUNTRIES,
    INVOICE_TYPES,
    PAYMENT_MEANS,
    PAYMENT_MEANS_DIRECT_DEBIT,
    PAYMENT_MEANS_NEED_IBAN,
    PROFILES,
    UNITS,
    VAT_CATEGORIES,
)
from .design import is_valid_color
from .i18n import tr
from .legal import (
    footer_names_directors,
    footer_names_register,
    is_capital_company,
    is_registered_company,
    legal_info_parts,
)
from .logo import POSITIONS as LOGO_POSITIONS
from .logo import LogoError, logo_png
from .model import INVOICE_LANGUAGES, Invoice, Party

ERROR = "error"
WARNING = "warning"
INFO = "info"

# Finding sources
FIELDS = "fields"          # AutoFERD's own checks of the input data
XSD = "XSD"
SCHEMATRON = "Schematron"
PDF = "PDF"

LEVEL_LABELS = {ERROR: "Error", WARNING: "Warning", INFO: "Note"}
SOURCE_LABELS = {FIELDS: "Mandatory fields", XSD: "XSD", SCHEMATRON: "Schematron", PDF: "PDF"}

# Parser for untrusted XML: no entity expansion, no DTD loading, no network access (XXE)
SAFE_PARSER = etree.XMLParser(resolve_entities=False, load_dtd=False, no_network=True,
                              huge_tree=False)


def parse_xml(data: bytes) -> etree._Element:
    """Parse XML from an untrusted source with :data:`SAFE_PARSER`."""
    return etree.fromstring(data, parser=SAFE_PARSER)


@dataclass
class Finding:
    level: str          # ERROR, WARNING or INFO
    code: str           # e.g. "BR-CO-26" or "AF-12"
    message: str        # already translated into the UI language
    source: str = FIELDS
    field: str = ""     # hint for the GUI, e.g. "seller.vat_id"

    @property
    def level_label(self) -> str:
        return tr(LEVEL_LABELS.get(self.level, self.level))

    @property
    def source_label(self) -> str:
        return tr(SOURCE_LABELS.get(self.source, self.source))

    def __str__(self) -> str:
        return f"[{self.level_label}] {self.code}: {self.message}"


@dataclass
class ValidationReport:
    findings: list[Finding] = field(default_factory=list)
    schematron_checked: bool = False

    @property
    def errors(self) -> list[Finding]:
        return [f for f in self.findings if f.level == ERROR]

    @property
    def warnings(self) -> list[Finding]:
        return [f for f in self.findings if f.level == WARNING]

    @property
    def has_errors(self) -> bool:
        return bool(self.errors)

    def extend(self, items) -> None:
        self.findings.extend(items)

    def as_text(self, errors_only: bool = False) -> str:
        items = self.errors if errors_only else self.findings
        return "\n".join(str(f) for f in items) or tr("No findings.")


# ============================================================ mandatory fields

def _blank(value: str | None) -> bool:
    return not (value and value.strip())


def iban_valid(iban: str) -> bool:
    s = iban.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    digits = "".join(str(int(c, 36)) for c in s[4:] + s[:4])
    return int(digits) % 97 == 1


def creditor_id_valid(value: str) -> bool:
    """SEPA creditor identifier: country, check digits, business code, national ID (ISO 7064)."""
    s = value.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{3}[A-Z0-9]{1,28}", s):
        return False
    # the creditor business code (positions 5–7) is not part of the check digit calculation
    digits = "".join(str(int(c, 36)) for c in s[7:] + s[:4])
    return int(digits) % 97 == 1


VAT_PATTERNS = {
    "DE": r"DE\d{9}",
    "AT": r"ATU\d{8}",
}


def check_fields(inv: Invoice, totals: Totals | None = None) -> list[Finding]:
    totals = totals or compute(inv)
    out: list[Finding] = []

    def err(code, msg, fld=""):
        out.append(Finding(ERROR, code, msg, field=fld))

    def warn(code, msg, fld=""):
        out.append(Finding(WARNING, code, msg, field=fld))

    xr = inv.profile == "XRECHNUNG"
    categories = {i.vat_category for i in inv.items}
    categories |= {ac.vat_category for ac in inv.allowances_charges}
    s, b = inv.seller, inv.buyer

    if inv.profile not in PROFILES:
        err("AF-01", tr("Unknown profile “{value}”.", value=inv.profile), "profile")
    if inv.language not in INVOICE_LANGUAGES:
        warn("AF-02", tr("Unknown invoice language “{value}” – the PDF is created in English.",
                         value=inv.language), "language")
    if _blank(inv.number):
        err("BT-1", tr("Invoice number is missing."), "number")
    if inv.type_code not in INVOICE_TYPES:
        err("BT-3", tr("Unknown invoice type “{value}”.", value=inv.type_code),
            "type_code")
    if inv.currency != "EUR":
        warn("BT-5", tr("Currencies other than EUR are not fully supported yet "
                        "(VAT amount in accounting currency BT-111 is missing)."), "currency")

    # Parties
    _check_party(s, "seller", err, warn)
    _check_party(b, "buyer", err, warn)

    if _blank(s.vat_id) and _blank(s.legal_id) and _blank(s.party_id):
        err("BR-CO-26", tr("The seller needs a VAT ID, a register number (e.g. HRB) or a "
                           "seller identifier (e.g. supplier number at the customer)."),
            "seller.vat_id")
    if categories - {"O"} and _blank(s.vat_id) and _blank(s.tax_number):
        err("BR-S-02", tr("VAT ID or tax number of the seller is missing (mandatory under "
                          "section 14(4) no. 2 UStG)."), "seller.vat_id")

    for party, prefix in ((s, "seller"), (b, "buyer")):
        vat = party.vat_id.replace(" ", "").upper()
        if vat:
            country = vat[:2]
            pattern = VAT_PATTERNS.get(country)
            if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{2,13}", vat):
                err("BR-CO-09", tr("VAT ID {of_party} has an invalid format.",
                                   of_party=_of_party(prefix)), f"{prefix}.vat_id")
            elif pattern and not re.fullmatch(pattern, vat):
                warn("AF-20", tr("VAT ID {vat_id} does not match the usual format for "
                                 "{country}.", vat_id=vat, country=country), f"{prefix}.vat_id")

    # Invoice lines
    if not inv.items:
        err("BG-25", tr("At least one invoice line is required."), "items")
    for n, item in enumerate(inv.items, start=1):
        where = tr("Line {n}", n=n)
        fld = f"items.{n - 1}"
        if _blank(item.name):
            err("BT-153", tr("{where}: name is missing.", where=where), fld)
        if item.unit not in UNITS:
            warn("BT-130", tr("{where}: unit “{unit}” is not in the selection list.",
                              where=where, unit=item.unit), fld)
        if item.unit_price < 0:
            err("BR-27", tr("{where}: the unit price must not be negative (use a negative "
                            "quantity for reductions).", where=where), fld)
        if item.quantity == 0:
            warn("BT-129", tr("{where}: quantity is 0.", where=where), fld)
        if item.base_quantity <= 0:
            err("BT-149", tr("{where}: the base quantity of the price must be greater than 0.",
                             where=where), fld)
        if item.vat_category not in VAT_CATEGORIES:
            err("BT-151", tr("{where}: unknown VAT category “{category}”.",
                             where=where, category=item.vat_category), fld)
        elif item.vat_category == "S" and item.vat_rate <= 0:
            err("BR-S-05", tr("{where}: category S requires a VAT rate greater than 0.",
                              where=where), fld)
        for ac in item.allowances_charges:   # BG-27 / BG-28
            kind = tr("charge") if ac.is_charge else tr("allowance")
            if ac.percent < 0 or ac.percent > 100 or (not ac.percent and ac.amount <= 0):
                err("BR-41" if not ac.is_charge else "BR-43",
                    tr("{where}: the {kind} needs a percentage between 0 and 100 or an amount "
                       "greater than 0.", where=where, kind=kind), fld)
            if _blank(ac.reason):
                err("BR-42" if not ac.is_charge else "BR-44",
                    tr("{where}: the {kind} needs a reason.", where=where, kind=kind), fld)
        if item.allowances_charges and line_net(item) < 0 <= line_base(item):
            warn("AF-72", tr("{where}: the allowances exceed the line amount.", where=where),
                 fld)

    # Document-level allowances and charges (BG-20 / BG-21)
    line_categories = {i.vat_category for i in inv.items}
    for n, ac in enumerate(inv.allowances_charges, start=1):
        where = tr("Charge {n}", n=n) if ac.is_charge else tr("Allowance {n}", n=n)
        fld = f"allowances_charges.{n - 1}"
        if ac.amount <= 0:
            err("BR-31" if not ac.is_charge else "BR-36",
                tr("{where}: the amount must be greater than 0.", where=where), fld)
        if _blank(ac.reason):
            err("BR-33" if not ac.is_charge else "BR-38",
                tr("{where}: a reason is required.", where=where), fld)
        if ac.vat_category not in VAT_CATEGORIES:
            err("BR-32" if not ac.is_charge else "BR-37",
                tr("{where}: unknown VAT category “{category}”.",
                   where=where, category=ac.vat_category), fld)
        elif ac.vat_category == "S" and ac.vat_rate <= 0:
            err("BR-S-06" if not ac.is_charge else "BR-S-07",
                tr("{where}: category S requires a VAT rate greater than 0.", where=where), fld)
        elif ac.vat_category not in line_categories:
            warn("AF-70", tr("{where}: VAT category {category} does not occur in any invoice "
                             "line.", where=where, category=ac.vat_category), fld)
    if totals.tax_basis_total < 0 and inv.type_code == "380":
        warn("AF-71", tr("The net total is negative – consider issuing a credit note instead."),
             "allowances_charges")

    # Prepayment invoices deducted in a final invoice (BG-3, BT-113)
    for n, pre in enumerate(inv.prepayments, start=1):
        where = tr("Prepayment {n}", n=n)
        fld = f"prepayments.{n - 1}"
        if _blank(pre.number):
            err("BT-25", tr("{where}: the invoice number is missing.", where=where), fld)
        if pre.net_amount <= 0:
            err("AF-90", tr("{where}: the net amount must be greater than 0.", where=where),
                fld)
        if pre.vat_category not in VAT_CATEGORIES:
            err("AF-91", tr("{where}: unknown VAT category \u201c{category}\u201d.",
                            where=where, category=pre.vat_category), fld)
        elif pre.vat_category == "S" and pre.vat_rate <= 0:
            err("AF-92", tr("{where}: category S requires a VAT rate greater than 0.",
                            where=where), fld)
        if pre.issue_date and pre.issue_date > inv.issue_date:
            warn("AF-93", tr("{where}: the prepayment invoice is dated after this invoice.",
                             where=where), fld)
    if inv.prepayments and inv.type_code in ("381", "386"):
        warn("AF-94", tr("Prepayments are usually deducted in a final invoice (type "
                         "\u201cInvoice\u201d)."), "type_code")

    # Category-specific rules
    if "AE" in categories:
        if _blank(s.vat_id):
            err("BR-AE-02", tr("Reverse charge: VAT ID of the seller is missing."),
                "seller.vat_id")
        if _blank(b.vat_id):
            err("BR-AE-02", tr("Reverse charge: VAT ID of the buyer is missing."),
                "buyer.vat_id")
        if s.address.country == b.address.country:
            warn("AF-30", tr("Domestic reverse charge applies only in special cases "
                             "(e.g. section 13b UStG). Please check."), "items")
    if "K" in categories:
        if _blank(s.vat_id) or _blank(b.vat_id):
            err("BR-IC-02", tr("Intra-community supply: VAT IDs of both parties are "
                               "required."), "buyer.vat_id")
        if not inv.delivery_date and not (inv.period_start and inv.period_end):
            err("BR-IC-11", tr("Intra-community supply: delivery date or billing period is "
                               "required."), "delivery_date")
        if b.address.country == s.address.country or b.address.country not in EU_COUNTRIES:
            warn("AF-31", tr("An intra-community supply requires a buyer in another EU "
                             "member state."), "buyer.address.country")
    if "G" in categories and _blank(s.vat_id):
        err("BR-G-02", tr("Export: VAT ID of the seller is missing."), "seller.vat_id")
    if "O" in categories:
        if categories != {"O"}:
            err("BR-O-11", tr("Category O (not subject to VAT) must not be combined with "
                              "other VAT categories in one invoice."), "items")
        if not _blank(s.vat_id) or not _blank(b.vat_id):
            warn("BR-O-02", tr("With category O the VAT IDs are not written to the XML "
                               "(rule BR-O-02)."), "items")

    # Date of supply (section 14(4) no. 6 UStG)
    if inv.period_start or inv.period_end:
        if not (inv.period_start and inv.period_end):
            err("BG-14", tr("The billing period needs a start and an end."), "period_start")
        elif inv.period_start > inv.period_end:
            err("BR-29", tr("Billing period: the start is after the end."), "period_start")
    if not inv.delivery_date and not (inv.period_start and inv.period_end):
        warn("BT-72", tr("Neither a delivery date nor a billing period is given (mandatory "
                         "under section 14(4) no. 6 UStG and section 11 UStG 1994)."),
             "delivery_date")

    # Deliver-to party (BG-13)
    if not inv.ship_to.is_empty:
        a = inv.ship_to.address
        if _blank(a.country) or len(a.country) != 2:
            err("BR-57", tr("Delivery address: country is missing."), "ship_to.address.country")
        if _blank(a.city) or _blank(a.postcode):
            warn("AF-80", tr("Delivery address: postcode or city is missing."),
                 "ship_to.address.city")

    # Payment
    if totals.due_payable > 0 and not inv.due_date and _blank(inv.payment_terms):
        err("BR-CO-25", tr("Specify a due date or payment terms."), "due_date")
    if inv.due_date and inv.due_date < inv.issue_date:
        warn("AF-40", tr("The due date is before the invoice date."), "due_date")
    if inv.payment_means not in PAYMENT_MEANS:
        err("BT-81", tr("Unknown payment means “{value}”.", value=inv.payment_means),
            "payment_means")
    if inv.payment_means in PAYMENT_MEANS_NEED_IBAN:
        if _blank(inv.bank.iban):
            err("BR-50", tr("An IBAN is required for credit transfers."), "bank.iban")
        elif not iban_valid(inv.bank.iban):
            err("BT-84", tr("The IBAN is invalid (check digits)."), "bank.iban")
    if inv.payment_means in PAYMENT_MEANS_DIRECT_DEBIT:
        if _blank(inv.mandate_reference):
            err("BT-89", tr("SEPA direct debit: mandate reference is missing."),
                "mandate_reference")
        if _blank(inv.creditor_id):
            err("BT-90", tr("SEPA direct debit: creditor identifier is missing."),
                "creditor_id")
        elif not creditor_id_valid(inv.creditor_id):
            warn("BT-90", tr("SEPA direct debit: the creditor identifier looks invalid."),
                 "creditor_id")
        if _blank(inv.debtor_iban):
            err("BT-91", tr("SEPA direct debit: IBAN of the account to be debited is missing."),
                "debtor_iban")
        elif not iban_valid(inv.debtor_iban):
            err("BT-91", tr("SEPA direct debit: the IBAN of the account to be debited is "
                            "invalid (check digits)."), "debtor_iban")
    if totals.prepaid > totals.grand_total:
        warn("AF-41", tr("The amount already paid is higher than the invoice total."),
             "prepaid_amount")
    if inv.cash_discount_percent or inv.cash_discount_days:
        if not (Decimal("0") < inv.cash_discount_percent < Decimal("100")):
            err("AF-42", tr("Early payment discount: the percentage must be between 0 and 100."),
                "cash_discount_percent")
        if inv.cash_discount_days <= 0:
            err("AF-43", tr("Early payment discount: the number of days must be greater "
                            "than 0."), "cash_discount_days")

    # Invoice types
    if inv.type_code in ("381", "384") and _blank(inv.preceding_invoice):
        warn("BT-25", tr("Credit notes and corrections should reference the original invoice "
                         "number."), "preceding_invoice")

    # Austria (section 11 UStG 1994)
    if s.address.country == "AT":
        if totals.grand_total > Decimal("400") and _blank(s.vat_id):
            # The law requires the UID "issued to the entrepreneur"; small businesses
            # (category E only) usually have none, so this is only a warning for them.
            report = warn if categories == {"E"} else err
            report("AT-11-i", tr("Austria: the seller's VAT ID (UID) is mandatory for invoices "
                                 "above EUR 400 (section 11(1) no. 3 lit. i UStG 1994)."),
                   "seller.vat_id")
        if totals.grand_total > Decimal("10000") and _blank(b.vat_id):
            err("AT-11-j", tr("Austria: invoices above EUR 10,000 (gross) must state the "
                              "buyer's VAT ID (section 11(1) no. 3 lit. j UStG 1994)."),
                "buyer.vat_id")

    # Company law details on business letters (not part of section 14 UStG: warnings only).
    # Older invoices and templates may still carry them in the free footer line.
    footer = inv.design.footer_note
    old_directors, old_register = footer_names_directors(footer), footer_names_register(footer)
    if s.address.country == "DE" and is_capital_company(s.name) \
            and _blank(s.managing_directors):
        if old_directors:
            text = tr("The additional footer line seems to name the managing directors. Enter "
                      "them in the Seller tab instead: then they are also written to the XML "
                      "(BT-33).")
        else:
            text = tr("The managing directors (for an AG: the board members) are missing. "
                      "Company law requires them on invoices (section 35a GmbHG, "
                      "section 80 AktG).")
        warn("AF-95", text, "seller.managing_directors")
    if s.address.country in ("DE", "AT") and is_registered_company(s.name) \
            and (_blank(s.register_court) or _blank(s.legal_id)):
        missing = "seller.register_court" if _blank(s.register_court) else "seller.legal_id"
        if old_register:
            text = tr("The additional footer line seems to contain the register details. Enter "
                      "register court and register number in the Seller tab instead: then they "
                      "are also written to the XML (BT-33).")
        elif s.address.country == "AT":
            text = tr("Austria: company register court and company register number (FN) are "
                      "required on invoices (section 14 UGB).")
        else:
            text = tr("Register court and register number (e.g. HRB) are required on invoices "
                      "of registered companies (section 35a GmbHG, section 37a HGB).")
        warn("AF-96", text, missing)
    printed = legal_info_parts(s, inv.language)
    if printed and ((old_directors and not _blank(s.managing_directors))
                    or (old_register and not _blank(s.register_court))):
        warn("AF-97", tr("The additional footer line repeats company details from the Seller "
                         "tab, so they are printed twice. Remove them from the footer line."),
             "design.footer_note")

    # Logo (visual invoice only)
    if inv.logo.present:
        try:
            logo_png(inv.logo)
        except LogoError as exc:
            warn("AF-50", tr("The logo cannot be used and is left out: {error}", error=exc),
                 "logo")
        if inv.logo.position not in LOGO_POSITIONS:
            warn("AF-51", tr("Unknown logo position “{value}” – the logo is placed "
                             "on the right.", value=inv.logo.position), "logo")

    # Design (visual invoice only)
    if not is_valid_color(inv.design.accent_color):
        warn("AF-60", tr("Accent colour “{value}” is not a colour in the format "
                         "#RRGGBB – the default colour is used.",
                         value=inv.design.accent_color), "design.accent_color")

    # XRechnung (BR-DE rules of KoSIT)
    if xr:
        if inv.type_code == "386":
            err("BR-DE-17", tr("XRechnung does not allow the type \u201cPrepayment "
                               "invoice\u201d (386) – use \u201cPartial invoice\u201d (326)."),
                "type_code")
        if _blank(inv.buyer_reference):
            err("BR-DE-15", tr("XRechnung: buyer reference / Leitweg-ID (BT-10) is missing."),
                "buyer_reference")
        if _blank(s.contact_name):
            err("BR-DE-5", tr("XRechnung: contact person of the seller is missing."),
                "seller.contact_name")
        if _blank(s.phone):
            err("BR-DE-6", tr("XRechnung: telephone number of the seller is missing."),
                "seller.phone")
        if _blank(s.email):
            err("BR-DE-7", tr("XRechnung: e-mail address of the seller is missing."),
                "seller.email")
        if _blank(b.email):
            err("BT-49", tr("XRechnung: electronic address (e-mail) of the buyer is missing."),
                "buyer.email")
    return out


def _of_party(prefix: str) -> str:
    return tr("of the seller") if prefix == "seller" else tr("of the buyer")


def _check_party(p: Party, prefix: str, err, warn) -> None:
    of_party = _of_party(prefix)
    seller = prefix == "seller"
    if _blank(p.name):
        err("BT-27" if seller else "BT-44", tr("Name {of_party} is missing.", of_party=of_party),
            f"{prefix}.name")
    a = p.address
    if _blank(a.line1):
        err("AF-10", tr("Street address {of_party} is missing (the full address is "
                        "mandatory).", of_party=of_party), f"{prefix}.address.line1")
    if _blank(a.postcode):
        err("BR-DE-4" if seller else "BR-DE-9",
            tr("Postcode {of_party} is missing.", of_party=of_party),
            f"{prefix}.address.postcode")
    if _blank(a.city):
        err("BR-DE-3" if seller else "BR-DE-8",
            tr("City {of_party} is missing.", of_party=of_party), f"{prefix}.address.city")
    if _blank(a.country) or len(a.country) != 2:
        err("BT-40" if seller else "BT-55",
            tr("Country {of_party} is missing.", of_party=of_party),
            f"{prefix}.address.country")
    if p.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", p.email.strip()):
        warn("AF-11", tr("E-mail address {of_party} looks invalid.", of_party=of_party),
             f"{prefix}.email")


# ============================================================ XSD / Schematron

def _facturx_dir() -> str:
    import facturx

    return os.path.join(os.path.dirname(facturx.__file__), "xsd_and_schematron", "facturx-en16931")


_XSD_LOCK = threading.Lock()
_XSD_CACHE: etree.XMLSchema | None = None


def _xsd() -> etree.XMLSchema:
    global _XSD_CACHE
    with _XSD_LOCK:
        if _XSD_CACHE is None:
            xsd_path = os.path.join(_facturx_dir(), "Factur-X_EN16931.xsd")
            _XSD_CACHE = etree.XMLSchema(etree.parse(xsd_path))
        return _XSD_CACHE


def check_xsd(xml: bytes) -> list[Finding]:
    try:
        doc = parse_xml(xml)
    except etree.XMLSyntaxError as exc:
        return [Finding(ERROR, "XML", tr("XML is not well-formed: {error}", error=exc),
                        source=XSD)]
    schema = _xsd()
    with _XSD_LOCK:  # XMLSchema objects are not thread-safe (shared error log)
        if schema.validate(doc):
            return []
        errors = list(schema.error_log)
    return [Finding(ERROR, "XSD", tr("Line {line}: {message}", line=e.line, message=e.message),
                    source=XSD) for e in errors]


_SAXON_LOCK = threading.Lock()
_SAXON: dict = {}

# Rules that do not apply to certain profiles
_IGNORED = {
    # the XRechnung guideline ID is unknown to the Factur-X Schematron
    "XRECHNUNG": {"FX-SCH-A-000556"},
}


def schematron_available() -> bool:
    try:
        import saxonche  # noqa: F401
    except ImportError:
        return False
    return True


def check_schematron(xml: bytes, profile: str = "EN16931") -> list[Finding] | None:
    """EN 16931 / Factur-X Schematron. Returns ``None`` if saxonche is not installed."""
    if not schematron_available():
        return None
    from saxonche import PySaxonProcessor

    # Reject DTDs/entities before handing the document to Saxon
    parse_xml(xml)
    with _SAXON_LOCK:
        if "exe" not in _SAXON:
            proc = PySaxonProcessor(license=False)
            xslt = proc.new_xslt30_processor()
            _SAXON["proc"] = proc
            _SAXON["exe"] = xslt.compile_stylesheet(
                stylesheet_file=os.path.join(_facturx_dir(), "FACTUR-X_EN16931.xslt"))
        proc, exe = _SAXON["proc"], _SAXON["exe"]
        node = proc.parse_xml(xml_text=xml.decode("utf-8"))
        svrl = exe.transform_to_string(xdm_node=node)

    ns = {"svrl": "http://purl.oclc.org/dsdl/svrl"}
    findings = []
    ignored = _IGNORED.get(profile, set())
    for fa in parse_xml(svrl.encode("utf-8")).findall(".//svrl:failed-assert", ns):
        rule = fa.get("id") or "?"
        if rule in ignored:
            continue
        text = " ".join((fa.findtext("svrl:text", namespaces=ns) or "").split())
        level = WARNING if (fa.get("flag") or "").lower() in ("warning", "information") else ERROR
        findings.append(Finding(level, rule, text, source=SCHEMATRON))
    return findings


def _has_doctype(xml: bytes) -> bool:
    return b"<!DOCTYPE" in xml[:4096].upper()


# ============================================================ full validation

def validate_invoice(inv: Invoice, *, xml: bytes | None = None,
                     schematron: bool = True) -> ValidationReport:
    from .cii import build_xml

    totals = compute(inv)
    report = ValidationReport()
    own = check_fields(inv, totals)
    report.extend(own)
    if inv.items and inv.profile in PROFILES:  # unknown profile: AF-01 is reported above
        xml = xml or build_xml(inv, totals)
        report.extend(check_xsd(xml))
        if schematron:
            sch = check_schematron(xml, inv.profile)
            if sch is None:
                report.findings.append(Finding(
                    WARNING, "SCH", tr("Schematron validation skipped (package “saxonche” "
                                       "is not installed)."), source=SCHEMATRON))
            else:
                report.schematron_checked = True
                # do not repeat rules that AutoFERD already reported with its own message
                own_codes = {f.code for f in own}
                report.extend(f for f in sch if f.code not in own_codes)
    return report


def validate_pdf(path: str | Path) -> ValidationReport:
    """Validate an existing ZUGFeRD PDF: embedded XML, XMP, XSD, Schematron."""
    import facturx
    import pikepdf

    report = ValidationReport()

    def add(level: str, code: str, message: str) -> None:
        report.findings.append(Finding(level, code, message, source=PDF))

    data = Path(path).read_bytes()
    try:
        filename, xml = facturx.get_xml_from_pdf(data, check_xsd=False)
    except Exception as exc:  # noqa: BLE001 – the library raises various exception types
        add(ERROR, "PDF", tr("No ZUGFeRD XML found: {error}", error=exc))
        return report
    if not xml:
        add(ERROR, "PDF", tr("No ZUGFeRD XML is embedded."))
        return report
    if _has_doctype(xml):
        add(ERROR, "XML", tr("The embedded XML contains a DOCTYPE declaration, which is not "
                             "allowed."))
        return report

    with pikepdf.open(path) as pdf:
        meta = pdf.open_metadata()
        part = meta.get("pdfaid:part")
        level = meta.get("{urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#}ConformanceLevel")
        if part != "3":
            add(ERROR, "PDF/A", tr("The PDF is not marked as PDF/A-3 (pdfaid:part={part}).",
                                   part=part))
        if not level:
            add(ERROR, "XMP", tr("Factur-X metadata (fx:ConformanceLevel) is missing."))

    try:
        tree = parse_xml(xml)
    except etree.XMLSyntaxError as exc:
        add(ERROR, "XML", tr("XML is not well-formed: {error}", error=exc))
        return report
    guideline = tree.findtext(".//{*}GuidelineSpecifiedDocumentContextParameter/{*}ID") or ""
    profile = next((k for k, v in PROFILES.items() if v["guideline"] == guideline), None)
    if profile is None:
        add(WARNING, "BT-24", tr("Profile “{value}” is only partially checked by "
                                 "AutoFERD.", value=guideline))
        profile = "EN16931"
    expected = PROFILES[profile]["filename"]
    if filename != expected:
        add(WARNING, "PDF", tr("The embedded file is called “{name}”, expected "
                               "“{expected}”.", name=filename, expected=expected))
    report.extend(check_xsd(xml))
    sch = check_schematron(xml, profile)
    if sch is not None:
        report.schematron_checked = True
        report.extend(sch)
    return report
