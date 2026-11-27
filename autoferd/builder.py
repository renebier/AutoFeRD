"""Gesamtablauf: Rechnungsmodell → XML → Sichtteil-PDF → ZUGFeRD-PDF/A-3."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .calc import compute
from .cii import build_xml
from .codes import INVOICE_TYPES, PROFILES
from .model import Invoice
from .pdf_render import render_pdf
from .pdfa import make_zugferd_pdf
from .validate import ValidationReport, validate_invoice


class InvoiceInvalidError(Exception):
    def __init__(self, report: ValidationReport):
        super().__init__("Die Rechnung enthält Fehler:\n" + report.as_text(errors_only=True))
        self.report = report


@dataclass
class BuildResult:
    pdf: bytes
    xml: bytes
    xml_filename: str
    report: ValidationReport


def build(invoice: Invoice, *, strict: bool = True, created: datetime | None = None,
          schematron: bool = True) -> BuildResult:
    """Erzeugt die ZUGFeRD-PDF. Bei ``strict`` wird bei Fehlern abgebrochen."""
    totals = compute(invoice)
    xml = build_xml(invoice, totals)
    report = validate_invoice(invoice, xml=xml, schematron=schematron)
    if strict and report.has_errors:
        raise InvoiceInvalidError(report)
    profile = PROFILES[invoice.profile]
    visual = render_pdf(invoice, totals)
    type_label = INVOICE_TYPES.get(invoice.type_code, "Rechnung").split(" (")[0]
    pdf = make_zugferd_pdf(
        visual, xml, xml_filename=profile["filename"], conformance_level=profile["xmp_level"],
        title=f"{type_label} {invoice.number}", author=invoice.seller.name, created=created,
    )
    return BuildResult(pdf=pdf, xml=xml, xml_filename=profile["filename"], report=report)


def build_to_file(invoice: Invoice, path: str | Path, **kwargs) -> BuildResult:
    result = build(invoice, **kwargs)
    Path(path).write_bytes(result.pdf)
    return result
