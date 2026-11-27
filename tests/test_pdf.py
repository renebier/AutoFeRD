import io
from datetime import datetime, timezone

import facturx
import pikepdf
import pytest

from autoferd.builder import InvoiceInvalidError, build, build_to_file
from autoferd.samples import SAMPLES, sample_de, sample_xrechnung
from autoferd.validate import validate_pdf

FX = "{urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#}"


@pytest.fixture(scope="module")
def built():
    return build(sample_de(), created=datetime(2026, 11, 27, 12, 0, tzinfo=timezone.utc))


def test_embedded_xml_identical(built):
    filename, xml = facturx.get_xml_from_pdf(built.pdf, check_xsd=True)
    assert filename == "factur-x.xml"
    assert xml == built.xml


def test_pdfa_metadata(built):
    with pikepdf.open(io.BytesIO(built.pdf)) as pdf:
        meta = pdf.open_metadata()
        assert meta.get("pdfaid:part") == "3"
        assert meta.get("pdfaid:conformance") == "B"
        assert meta.get(f"{FX}ConformanceLevel") == "EN 16931"
        assert meta.get(f"{FX}DocumentFileName") == "factur-x.xml"
        assert meta.get(f"{FX}DocumentType") == "INVOICE"
        # /Info und XMP müssen übereinstimmen (PDF/A)
        assert str(pdf.docinfo.Title) == meta.get("dc:title") == "Rechnung RE-2026-0001"
        assert str(pdf.docinfo.Producer) == meta.get("pdf:Producer")
        assert str(pdf.docinfo.CreationDate) == "D:20261127120000+00'00'"
        assert meta.get("xmp:CreateDate") == "2026-11-27T12:00:00+00:00"


def test_pdfa_structure(built):
    with pikepdf.open(io.BytesIO(built.pdf)) as pdf:
        assert pdf.pdf_version == "1.7"
        assert not pdf.is_encrypted
        assert "/ID" in pdf.trailer
        oi = pdf.Root.OutputIntents[0]
        assert oi.S == "/GTS_PDFA1" and int(oi.DestOutputProfile.N) == 3
        fs = pdf.Root.AF[0]
        assert fs.AFRelationship == "/Alternative"
        assert str(fs.UF) == "factur-x.xml"
        assert fs.EF.F.Subtype == pikepdf.Name("/text/xml")
        # Alle verwendeten Schriften müssen eingebettet sein
        for page in pdf.pages:
            for font in page.Resources.Font.values():
                assert "/FontFile2" in font.FontDescriptor, font.BaseFont


def test_xrechnung_profile_filename(tmp_path):
    result = build_to_file(sample_xrechnung(), tmp_path / "x.pdf")
    assert result.xml_filename == "xrechnung.xml"
    filename, _ = facturx.get_xml_from_pdf((tmp_path / "x.pdf").read_bytes(), check_xsd=False)
    assert filename == "xrechnung.xml"
    with pikepdf.open(tmp_path / "x.pdf") as pdf:
        assert pdf.open_metadata().get(f"{FX}ConformanceLevel") == "XRECHNUNG"


@pytest.mark.parametrize("name", list(SAMPLES))
def test_validate_generated_pdf(name, tmp_path):
    path = tmp_path / "r.pdf"
    build_to_file(SAMPLES[name](), path)
    report = validate_pdf(path)
    assert not report.findings, report.as_text()


def test_strict_build_rejects_invalid():
    inv = sample_de()
    inv.number = ""
    with pytest.raises(InvoiceInvalidError) as exc:
        build(inv)
    assert any(f.code == "BT-1" for f in exc.value.report.errors)


def test_multi_page_invoice(tmp_path):
    inv = sample_de()
    inv.items = inv.items * 25
    result = build_to_file(inv, tmp_path / "lang.pdf")
    with pikepdf.open(io.BytesIO(result.pdf)) as pdf:
        assert len(pdf.pages) >= 2
