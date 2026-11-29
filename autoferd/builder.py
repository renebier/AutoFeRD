"""Complete pipeline: invoice model → XML → visual PDF → ZUGFeRD PDF/A-3."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .calc import compute
from .cii import build_xml
from .codes import PROFILES
from .i18n import tr
from .model import Invoice
from .pdf_render import document_title, render_pdf
from .pdfa import make_zugferd_pdf
from .validate import ValidationReport, validate_invoice


class InvoiceInvalidError(Exception):
    def __init__(self, report: ValidationReport):
        super().__init__(tr("The invoice contains errors:") + "\n"
                         + report.as_text(errors_only=True))
        self.report = report


@dataclass
class BuildResult:
    pdf: bytes
    xml: bytes
    xml_filename: str
    report: ValidationReport


def build(invoice: Invoice, *, strict: bool = True, created: datetime | None = None,
          schematron: bool = True) -> BuildResult:
    """Create the ZUGFeRD PDF. With ``strict``, errors abort the build."""
    totals = compute(invoice)
    if invoice.profile not in PROFILES:  # no XML possible; report AF-01 instead of a KeyError
        raise InvoiceInvalidError(validate_invoice(invoice, schematron=False))
    xml = build_xml(invoice, totals)
    report = validate_invoice(invoice, xml=xml, schematron=schematron)
    if strict and report.has_errors:
        raise InvoiceInvalidError(report)
    profile = PROFILES[invoice.profile]
    visual = render_pdf(invoice, totals)
    type_label = document_title(invoice)
    pdf = make_zugferd_pdf(
        visual, xml, xml_filename=profile["filename"], conformance_level=profile["xmp_level"],
        title=f"{type_label} {invoice.number}", author=invoice.seller.name, created=created,
        lang=invoice.language,
    )
    return BuildResult(pdf=pdf, xml=xml, xml_filename=profile["filename"], report=report)


def build_to_file(invoice: Invoice, path: str | Path, **kwargs) -> BuildResult:
    result = build(invoice, **kwargs)
    Path(path).write_bytes(result.pdf)
    return result
