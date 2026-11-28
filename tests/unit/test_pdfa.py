"""PDF/A-3 conversion and embedding of the XML."""

import io
from datetime import datetime, timedelta, timezone

import pikepdf
import pytest
from lxml import etree
from reportlab.pdfgen import canvas

from autoferd.pdfa import FX_NAMESPACE, _pdf_date, _xmp_date, build_xmp, make_zugferd_pdf

FX = "{" + FX_NAMESPACE + "}"
CREATED = datetime(2026, 11, 27, 12, 30, 15, tzinfo=timezone.utc)
XML = b"<?xml version='1.0' encoding='UTF-8'?><rsm:CrossIndustryInvoice xmlns:rsm='x'/>"


@pytest.fixture
def plain_pdf() -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(100, 700, "Test")
    c.save()
    return buf.getvalue()


@pytest.fixture
def zugferd(plain_pdf) -> pikepdf.Pdf:
    data = make_zugferd_pdf(plain_pdf, XML, xml_filename="factur-x.xml",
                            conformance_level="EN 16931", title="Rechnung T-1",
                            author="Muster & Söhne <GmbH>", created=CREATED)
    pdf = pikepdf.open(io.BytesIO(data))
    yield pdf
    pdf.close()


def test_date_formats():
    assert _pdf_date(CREATED) == "D:20261127123015+00'00'"
    assert _xmp_date(CREATED) == "2026-11-27T12:30:15+00:00"


class TestXmp:
    def test_wellformed_and_values(self):
        xmp = build_xmp(title="A & B", author="<X>", subject="S", created=CREATED,
                        xml_filename="xrechnung.xml", conformance_level="XRECHNUNG")
        root = etree.fromstring(xmp.split(b"?>", 1)[1].rsplit(b"<?xpacket", 1)[0])
        ns = {"fx": FX_NAMESPACE, "pdfaid": "http://www.aiim.org/pdfa/ns/id/",
              "dc": "http://purl.org/dc/elements/1.1/",
              "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#"}
        assert root.findtext(".//pdfaid:part", namespaces=ns) == "3"
        assert root.findtext(".//pdfaid:conformance", namespaces=ns) == "B"
        assert root.findtext(".//fx:ConformanceLevel", namespaces=ns) == "XRECHNUNG"
        assert root.findtext(".//fx:DocumentFileName", namespaces=ns) == "xrechnung.xml"
        assert root.findtext(".//fx:DocumentType", namespaces=ns) == "INVOICE"
        assert root.findtext(".//fx:Version", namespaces=ns) == "1.0"
        assert root.findtext(".//dc:title/rdf:Alt/rdf:li", namespaces=ns) == "A & B"
        assert root.findtext(".//dc:creator/rdf:Seq/rdf:li", namespaces=ns) == "<X>"

    def test_extension_schema_declares_all_fx_properties(self):
        xmp = build_xmp(title="t", author="a", subject="s", created=CREATED,
                        xml_filename="factur-x.xml", conformance_level="EN 16931").decode()
        assert FX_NAMESPACE in xmp and "<pdfaSchema:prefix>fx</pdfaSchema:prefix>" in xmp
        for prop in ("DocumentFileName", "DocumentType", "Version", "ConformanceLevel"):
            assert f"<pdfaProperty:name>{prop}</pdfaProperty:name>" in xmp

    def test_xpacket_wrapper(self):
        xmp = build_xmp(title="t", author="a", subject="s", created=CREATED,
                        xml_filename="factur-x.xml", conformance_level="EN 16931")
        assert xmp.startswith(b"<?xpacket begin=") and xmp.rstrip().endswith(b'end="w"?>')


class TestZugferdPdf:
    def test_header_version(self, zugferd):
        assert zugferd.pdf_version == "1.7"

    def test_metadata_matches_info(self, zugferd):
        meta = zugferd.open_metadata()
        info = zugferd.docinfo
        assert meta.get("pdfaid:part") == "3"
        assert str(info.Title) == meta.get("dc:title") == "Rechnung T-1"
        assert str(info.Author) == "Muster & Söhne <GmbH>"
        assert meta.get("dc:creator") == ["Muster & Söhne <GmbH>"]
        assert str(info.Producer) == meta.get("pdf:Producer")
        assert str(info.Creator) == meta.get("xmp:CreatorTool")
        assert str(info.CreationDate) == "D:20261127123015+00'00'"
        assert meta.get("xmp:CreateDate") == "2026-11-27T12:30:15+00:00"
        assert meta.get(f"{FX}ConformanceLevel") == "EN 16931"

    def test_output_intent(self, zugferd):
        oi = zugferd.Root.OutputIntents[0]
        assert oi.S == "/GTS_PDFA1" and str(oi.OutputConditionIdentifier) == "sRGB IEC61966-2.1"
        icc = oi.DestOutputProfile.read_bytes()
        assert icc[36:40] == b"acsp" and int(oi.DestOutputProfile.N) == 3

    def test_embedded_file(self, zugferd):
        names = zugferd.Root.Names.EmbeddedFiles.Names
        assert str(names[0]) == "factur-x.xml"
        fs = names[1]
        assert fs.Type == "/Filespec" and fs.AFRelationship == "/Alternative"
        assert str(fs.F) == str(fs.UF) == "factur-x.xml"
        ef = fs.EF.F
        assert ef.read_bytes() == XML
        assert ef.Subtype == pikepdf.Name("/text/xml")
        assert int(ef.Params.Size) == len(XML)
        assert zugferd.Root.AF[0].objgen == fs.objgen

    def test_catalog_flags(self, zugferd):
        assert zugferd.Root.PageMode == "/UseAttachments"
        assert str(zugferd.Root.Lang) == "de-DE"
        assert not zugferd.is_encrypted and "/ID" in zugferd.trailer

    def test_language_en(self, plain_pdf):
        data = make_zugferd_pdf(plain_pdf, XML, xml_filename="factur-x.xml",
                                conformance_level="EN 16931", title="t", author="a", lang="en")
        with pikepdf.open(io.BytesIO(data)) as pdf:
            assert str(pdf.Root.Lang) == "en"
            assert str(pdf.trailer.Info.Subject) == "Electronic invoice (EN 16931)"

    def test_default_created_is_now_utc(self, plain_pdf):
        data = make_zugferd_pdf(plain_pdf, XML, xml_filename="factur-x.xml",
                                conformance_level="EN 16931", title="t", author="a")
        with pikepdf.open(io.BytesIO(data)) as pdf:
            stamp = str(pdf.docinfo.CreationDate)
        created = datetime.strptime(stamp[2:16], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        assert abs(datetime.now(timezone.utc) - created) < timedelta(minutes=5)
