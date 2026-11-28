"""Ende-zu-Ende: JSON → CLI → ZUGFeRD-PDF → Extraktion und Prüfung."""

import io

import facturx
import pikepdf
from lxml import etree

from autoferd.__main__ import cli
from autoferd.calc import compute
from autoferd.cii import NS
from autoferd.codes import PROFILES
from autoferd.validate import validate_pdf

FX = "{urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#}"


def test_sample_through_cli(any_sample, tmp_path):
    js, pdf = tmp_path / "r.json", tmp_path / "r.pdf"
    any_sample.save(js)
    assert cli(["build", str(js), "-o", str(pdf)]) == 0

    data = pdf.read_bytes()
    filename, xml = facturx.get_xml_from_pdf(data, check_xsd=False)
    assert filename == PROFILES[any_sample.profile]["filename"]

    # Beträge im XML stimmen mit der Berechnung überein
    root = etree.fromstring(xml)
    totals = compute(any_sample)
    summ = ".//ram:SpecifiedTradeSettlementHeaderMonetarySummation"
    assert root.findtext(f"{summ}/ram:GrandTotalAmount", namespaces=NS) == \
        format(totals.grand_total, "f")
    assert root.findtext(f"{summ}/ram:DuePayableAmount", namespaces=NS) == \
        format(totals.due_payable, "f")

    with pikepdf.open(io.BytesIO(data)) as doc:
        meta = doc.open_metadata()
        assert meta.get("pdfaid:part") == "3"
        assert meta.get(f"{FX}ConformanceLevel") == PROFILES[any_sample.profile]["xmp_level"]

    report = validate_pdf(pdf)
    assert not report.findings, report.as_text()
