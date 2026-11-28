"""Prüfung von Rechnungen: Pflichtangaben (DE/AT/XRechnung), XSD und EN-16931-Schematron."""

from __future__ import annotations

import os
import re
import threading
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path

from lxml import etree

from .calc import Totals, compute
from .codes import (
    EU_COUNTRIES,
    INVOICE_TYPES,
    PAYMENT_MEANS,
    PAYMENT_MEANS_NEED_IBAN,
    PROFILES,
    UNITS,
    VAT_CATEGORIES,
)
from .design import is_valid_color
from .logo import POSITIONS as LOGO_POSITIONS
from .logo import LogoError, logo_png
from .model import Invoice, Party

ERROR = "Fehler"
WARNING = "Warnung"


@dataclass
class Finding:
    level: str          # ERROR oder WARNING
    code: str           # z. B. "BR-CO-26" oder "AF-12"
    message: str
    source: str = "Pflichtangaben"   # Pflichtangaben | XSD | Schematron | PDF
    field: str = ""     # Hinweis für die GUI, z. B. "seller.vat_id"

    def __str__(self) -> str:
        return f"[{self.level}] {self.code}: {self.message}"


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
        return "\n".join(str(f) for f in items) or "Keine Befunde."


# ============================================================ Pflichtangaben

def _blank(value: str | None) -> bool:
    return not (value and value.strip())


def iban_valid(iban: str) -> bool:
    s = iban.replace(" ", "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{10,30}", s):
        return False
    digits = "".join(str(int(c, 36)) for c in s[4:] + s[:4])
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
    s, b = inv.seller, inv.buyer

    if inv.profile not in PROFILES:
        err("AF-01", f"Unbekanntes Profil „{inv.profile}“.", "profile")
    if _blank(inv.number):
        err("BT-1", "Rechnungsnummer fehlt.", "number")
    if inv.type_code not in INVOICE_TYPES:
        err("BT-3", f"Unbekannte Rechnungsart „{inv.type_code}“.", "type_code")
    if inv.currency != "EUR":
        warn("BT-5", "Andere Währungen als EUR werden noch nicht vollständig unterstützt "
             "(USt-Betrag in Buchungswährung BT-111 fehlt).", "currency")

    # Parteien
    _check_party(inv, s, "seller", "Rechnungssteller", err, warn)
    _check_party(inv, b, "buyer", "Empfänger", err, warn)

    if _blank(s.vat_id) and _blank(s.legal_id) and _blank(s.party_id):
        err("BR-CO-26", "Rechnungssteller braucht eine USt-IdNr., eine Registernummer "
            "(z. B. HRB) oder eine Verkäufer-ID (z. B. Lieferantennummer beim Kunden).",
            "seller.vat_id")
    if categories - {"O"} and _blank(s.vat_id) and _blank(s.tax_number):
        err("BR-S-02", "USt-IdNr. oder Steuernummer des Rechnungsstellers fehlt "
            "(Pflichtangabe nach § 14 Abs. 4 Nr. 2 UStG).", "seller.vat_id")

    for party, prefix, label in ((s, "seller", "Rechnungssteller"), (b, "buyer", "Empfänger")):
        vat = party.vat_id.replace(" ", "").upper()
        if vat:
            country = vat[:2]
            pattern = VAT_PATTERNS.get(country)
            if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{2,13}", vat):
                err("BR-CO-09", f"USt-IdNr. des {label}s hat kein gültiges Format.",
                    f"{prefix}.vat_id")
            elif pattern and not re.fullmatch(pattern, vat):
                warn("AF-20", f"USt-IdNr. {vat} entspricht nicht dem üblichen Format für "
                     f"{country}.", f"{prefix}.vat_id")

    # Positionen
    if not inv.items:
        err("BG-25", "Mindestens eine Rechnungsposition ist erforderlich.", "items")
    for n, item in enumerate(inv.items, start=1):
        where = f"Position {n}"
        if _blank(item.name):
            err("BT-153", f"{where}: Bezeichnung fehlt.", f"items.{n - 1}")
        if item.unit not in UNITS:
            warn("BT-130", f"{where}: Einheit „{item.unit}“ ist nicht in der Auswahlliste.",
                 f"items.{n - 1}")
        if item.unit_price < 0:
            err("BR-27", f"{where}: Der Einzelpreis darf nicht negativ sein "
                "(für Minderungen eine negative Menge verwenden).", f"items.{n - 1}")
        if item.quantity == 0:
            warn("BT-129", f"{where}: Menge ist 0.", f"items.{n - 1}")
        if item.vat_category not in VAT_CATEGORIES:
            err("BT-151", f"{where}: Unbekannte USt-Kategorie „{item.vat_category}“.",
                f"items.{n - 1}")
        elif item.vat_category == "S" and item.vat_rate <= 0:
            err("BR-S-05", f"{where}: Bei Kategorie S muss der Steuersatz größer als 0 sein.",
                f"items.{n - 1}")

    # Kategorie-spezifische Regeln
    if "AE" in categories:
        if _blank(s.vat_id):
            err("BR-AE-02", "Reverse Charge: USt-IdNr. des Rechnungsstellers fehlt.",
                "seller.vat_id")
        if _blank(b.vat_id):
            err("BR-AE-02", "Reverse Charge: USt-IdNr. des Empfängers fehlt.", "buyer.vat_id")
        if s.address.country == b.address.country:
            warn("AF-30", "Reverse Charge im Inland gilt nur in Sonderfällen "
                 "(z. B. § 13b UStG). Bitte prüfen.", "items")
    if "K" in categories:
        if _blank(s.vat_id) or _blank(b.vat_id):
            err("BR-IC-02", "Innergemeinschaftliche Lieferung: USt-IdNr. beider Parteien "
                "erforderlich.", "buyer.vat_id")
        if not inv.delivery_date and not (inv.period_start and inv.period_end):
            err("BR-IC-11", "Innergemeinschaftliche Lieferung: Lieferdatum oder "
                "Leistungszeitraum erforderlich.", "delivery_date")
        if b.address.country == s.address.country or b.address.country not in EU_COUNTRIES:
            warn("AF-31", "Innergemeinschaftliche Lieferung setzt einen Empfänger in einem "
                 "anderen EU-Mitgliedstaat voraus.", "buyer.address.country")
    if "G" in categories and _blank(s.vat_id):
        err("BR-G-02", "Ausfuhrlieferung: USt-IdNr. des Rechnungsstellers fehlt.",
            "seller.vat_id")
    if "O" in categories:
        if categories != {"O"}:
            err("BR-O-11", "Kategorie O (nicht steuerbar) darf nicht mit anderen "
                "USt-Kategorien in einer Rechnung kombiniert werden.", "items")
        if not _blank(s.vat_id) or not _blank(b.vat_id):
            warn("BR-O-02", "Bei Kategorie O werden die USt-IdNrn. nicht ins XML übernommen "
                 "(Regel BR-O-02).", "items")

    # Leistungszeitpunkt (§ 14 Abs. 4 Nr. 6 UStG)
    if inv.period_start or inv.period_end:
        if not (inv.period_start and inv.period_end):
            err("BG-14", "Leistungszeitraum braucht Beginn und Ende.", "period_start")
        elif inv.period_start > inv.period_end:
            err("BR-29", "Leistungszeitraum: Beginn liegt nach dem Ende.", "period_start")
    if not inv.delivery_date and not (inv.period_start and inv.period_end):
        warn("BT-72", "Weder Leistungsdatum noch Leistungszeitraum angegeben "
             "(Pflichtangabe nach § 14 Abs. 4 Nr. 6 UStG bzw. § 11 UStG 1994).", "delivery_date")

    # Zahlung
    if totals.due_payable > 0 and not inv.due_date and _blank(inv.payment_terms):
        err("BR-CO-25", "Fälligkeitsdatum oder Zahlungsbedingungen angeben.", "due_date")
    if inv.due_date and inv.due_date < inv.issue_date:
        warn("AF-40", "Fälligkeitsdatum liegt vor dem Rechnungsdatum.", "due_date")
    if inv.payment_means not in PAYMENT_MEANS:
        err("BT-81", f"Unbekannte Zahlungsart „{inv.payment_means}“.", "payment_means")
    if inv.payment_means in PAYMENT_MEANS_NEED_IBAN:
        if _blank(inv.bank.iban):
            err("BR-50", "Für Überweisungen ist eine IBAN erforderlich.", "bank.iban")
        elif not iban_valid(inv.bank.iban):
            err("BT-84", "Die IBAN ist ungültig (Prüfziffer).", "bank.iban")
    if totals.prepaid > totals.grand_total:
        warn("AF-41", "Bereits gezahlter Betrag ist höher als der Gesamtbetrag.",
             "prepaid_amount")

    # Rechnungsarten
    if inv.type_code in ("381", "384") and _blank(inv.preceding_invoice):
        warn("BT-25", "Bei Gutschrift/Korrektur sollte die ursprüngliche Rechnungsnummer "
             "angegeben werden.", "preceding_invoice")

    # Österreich (§ 11 UStG 1994)
    if s.address.country == "AT":
        if totals.grand_total > Decimal("400") and _blank(s.vat_id):
            err("AT-11-i", "Österreich: UID des Rechnungsstellers ist bei Rechnungen über "
                "400 € Pflicht (§ 11 Abs. 1 Z 3 lit. i UStG 1994).", "seller.vat_id")
        if totals.grand_total > Decimal("10000") and _blank(b.vat_id):
            err("AT-11-j", "Österreich: Bei Rechnungen über 10.000 € (brutto) ist die UID des "
                "Empfängers anzugeben (§ 11 Abs. 1 Z 3 lit. j UStG 1994).", "buyer.vat_id")

    # Logo (nur Sichtteil)
    if inv.logo.present:
        try:
            logo_png(inv.logo)
        except LogoError as exc:
            warn("AF-50", f"Logo kann nicht verwendet werden und wird weggelassen: {exc}",
                 "logo")
        if inv.logo.position not in LOGO_POSITIONS:
            warn("AF-51", f"Unbekannte Logo-Position „{inv.logo.position}“ – das Logo wird "
                 "rechts platziert.", "logo")

    # Gestaltung (nur Sichtteil)
    if not is_valid_color(inv.design.accent_color):
        warn("AF-60", f"Akzentfarbe „{inv.design.accent_color}“ ist kein Farbwert im Format "
             "#RRGGBB – es wird die Standardfarbe verwendet.", "design.accent_color")

    # XRechnung (BR-DE-Regeln der KoSIT)
    if xr:
        if _blank(inv.buyer_reference):
            err("BR-DE-15", "XRechnung: Käuferreferenz / Leitweg-ID (BT-10) fehlt.",
                "buyer_reference")
        if _blank(s.contact_name):
            err("BR-DE-5", "XRechnung: Ansprechpartner des Rechnungsstellers fehlt.",
                "seller.contact_name")
        if _blank(s.phone):
            err("BR-DE-6", "XRechnung: Telefonnummer des Rechnungsstellers fehlt.",
                "seller.phone")
        if _blank(s.email):
            err("BR-DE-7", "XRechnung: E-Mail des Rechnungsstellers fehlt.", "seller.email")
        if _blank(b.email):
            err("BT-49", "XRechnung: Elektronische Adresse (E-Mail) des Empfängers fehlt.",
                "buyer.email")
    return out


def _check_party(inv: Invoice, p: Party, prefix: str, label: str, err, warn) -> None:
    if _blank(p.name):
        err("BT-27" if prefix == "seller" else "BT-44", f"Name des {label}s fehlt.",
            f"{prefix}.name")
    a = p.address
    if _blank(a.line1):
        err("AF-10", f"Straße/Anschrift des {label}s fehlt (vollständige Anschrift ist "
            "Pflichtangabe).", f"{prefix}.address.line1")
    if _blank(a.postcode):
        err("BR-DE-4" if prefix == "seller" else "BR-DE-9", f"PLZ des {label}s fehlt.",
            f"{prefix}.address.postcode")
    if _blank(a.city):
        err("BR-DE-3" if prefix == "seller" else "BR-DE-8", f"Ort des {label}s fehlt.",
            f"{prefix}.address.city")
    if _blank(a.country) or len(a.country) != 2:
        err("BT-40" if prefix == "seller" else "BT-55", f"Land des {label}s fehlt.",
            f"{prefix}.address.country")
    if p.email and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", p.email.strip()):
        warn("AF-11", f"E-Mail-Adresse des {label}s sieht ungültig aus.", f"{prefix}.email")


# ============================================================ XSD / Schematron

def _facturx_dir() -> str:
    import facturx

    return os.path.join(os.path.dirname(facturx.__file__), "xsd_and_schematron", "facturx-en16931")


_XSD_CACHE: etree.XMLSchema | None = None


def check_xsd(xml: bytes) -> list[Finding]:
    global _XSD_CACHE
    if _XSD_CACHE is None:
        xsd_path = os.path.join(_facturx_dir(), "Factur-X_EN16931.xsd")
        _XSD_CACHE = etree.XMLSchema(etree.parse(xsd_path))
    try:
        doc = etree.fromstring(xml)
    except etree.XMLSyntaxError as exc:
        return [Finding(ERROR, "XML", f"XML nicht wohlgeformt: {exc}", source="XSD")]
    if _XSD_CACHE.validate(doc):
        return []
    return [Finding(ERROR, "XSD", f"Zeile {e.line}: {e.message}", source="XSD")
            for e in _XSD_CACHE.error_log]


_SAXON_LOCK = threading.Lock()
_SAXON: dict = {}

# Regeln, die bei bestimmten Profilen nicht anwendbar sind bzw. durch das XSD erzwungen werden
_IGNORED = {
    # Guideline-ID der XRechnung ist im Factur-X-Schematron unbekannt
    "XRECHNUNG": {"FX-SCH-A-000556"},
}


def schematron_available() -> bool:
    try:
        import saxonche  # noqa: F401
    except ImportError:
        return False
    return True


def check_schematron(xml: bytes, profile: str = "EN16931") -> list[Finding] | None:
    """EN-16931-/Factur-X-Schematron. Gibt None zurück, wenn saxonche fehlt."""
    if not schematron_available():
        return None
    from saxonche import PySaxonProcessor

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
    for fa in etree.fromstring(svrl.encode("utf-8")).findall(".//svrl:failed-assert", ns):
        rule = fa.get("id") or "?"
        location = fa.get("location") or ""
        if rule in ignored:
            continue
        last_step = location.split("/")[-1]
        if rule == "PEPPOL-EN16931-R008" and "ApplicableHeaderTradeDelivery" in last_step:
            continue  # Pflichtelement laut XSD, darf leer sein
        text = " ".join((fa.findtext("svrl:text", namespaces=ns) or "").split())
        level = WARNING if (fa.get("flag") or "").lower() in ("warning", "information") else ERROR
        findings.append(Finding(level, rule, text, source="Schematron"))
    return findings


# ============================================================ Gesamtprüfung

def validate_invoice(inv: Invoice, *, xml: bytes | None = None,
                     schematron: bool = True) -> ValidationReport:
    from .cii import build_xml

    totals = compute(inv)
    report = ValidationReport()
    own = check_fields(inv, totals)
    report.extend(own)
    if inv.items:
        xml = xml or build_xml(inv, totals)
        report.extend(check_xsd(xml))
        if schematron:
            sch = check_schematron(xml, inv.profile)
            if sch is None:
                report.findings.append(Finding(
                    WARNING, "SCH", "Schematron-Prüfung übersprungen (Paket „saxonche“ nicht "
                    "installiert).", source="Schematron"))
            else:
                report.schematron_checked = True
                # Regeln, die bereits mit deutscher Meldung erkannt wurden, nicht doppelt zeigen
                own_codes = {f.code for f in own}
                report.extend(f for f in sch if f.code not in own_codes)
    return report


def validate_pdf(path: str | Path) -> ValidationReport:
    """Prüft eine vorhandene ZUGFeRD-PDF: eingebettetes XML, XMP, XSD, Schematron."""
    import facturx
    import pikepdf

    report = ValidationReport()
    data = Path(path).read_bytes()
    try:
        filename, xml = facturx.get_xml_from_pdf(data, check_xsd=False)
    except Exception as exc:  # noqa: BLE001 – Bibliothek wirft unterschiedliche Typen
        report.findings.append(Finding(ERROR, "PDF", f"Kein ZUGFeRD-XML gefunden: {exc}",
                                       source="PDF"))
        return report
    if not xml:
        report.findings.append(Finding(ERROR, "PDF", "Kein ZUGFeRD-XML eingebettet.", source="PDF"))
        return report

    with pikepdf.open(path) as pdf:
        meta = pdf.open_metadata()
        part = meta.get("pdfaid:part")
        level = meta.get("{urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#}ConformanceLevel")
        if part != "3":
            report.findings.append(Finding(ERROR, "PDF/A", f"PDF ist nicht als PDF/A-3 "
                                           f"gekennzeichnet (pdfaid:part={part}).", source="PDF"))
        if not level:
            report.findings.append(Finding(ERROR, "XMP", "Factur-X-Metadaten (fx:ConformanceLevel) "
                                           "fehlen.", source="PDF"))

    guideline = etree.fromstring(xml).findtext(
        ".//{*}GuidelineSpecifiedDocumentContextParameter/{*}ID") or ""
    profile = next((k for k, v in PROFILES.items() if v["guideline"] == guideline), None)
    if profile is None:
        report.findings.append(Finding(WARNING, "BT-24", f"Profil „{guideline}“ wird von AutoFERD "
                                       "nur eingeschränkt geprüft.", source="PDF"))
        profile = "EN16931"
    expected = PROFILES[profile]["filename"]
    if filename != expected:
        report.findings.append(Finding(WARNING, "PDF", f"Eingebettete Datei heißt „{filename}“, "
                                       f"erwartet „{expected}“.", source="PDF"))
    report.extend(check_xsd(xml))
    sch = check_schematron(xml, profile)
    if sch is not None:
        report.schematron_checked = True
        report.extend(sch)
    return report
