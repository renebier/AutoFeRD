"""PDF/A-3b conversion and embedding of the ZUGFeRD / Factur-X XML (with pikepdf).

Implements the requirements of PDF/A-3 (ISO 19005-3) and the Factur-X / ZUGFeRD
specification:

* XMP metadata with ``pdfaid:part=3`` / ``pdfaid:conformance=B``
* PDF/A extension schema for the ``fx`` (Factur-X) namespace with the values
  ``DocumentType``, ``DocumentFileName``, ``Version``, ``ConformanceLevel``
* document information (/Info) consistent with the XMP data
* OutputIntent with an sRGB ICC profile
* XML as embedded file (``/EmbeddedFiles``) with ``/AFRelationship`` and a
  reference in the catalogue's ``/AF`` array
"""

from __future__ import annotations

import hashlib
import io
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import pikepdf
from pikepdf import Array, Dictionary, Name, String

from . import APP_NAME, __version__
from .i18n import tr

FX_NAMESPACE = "urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#"


def _srgb_icc() -> bytes:
    from PIL import ImageCms

    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def _pdf_date(dt: datetime) -> str:
    return dt.strftime("D:%Y%m%d%H%M%S+00'00'")


def _xmp_date(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%dT%H:%M:%S+00:00")


def build_xmp(*, title: str, author: str, subject: str, created: datetime,
              xml_filename: str, conformance_level: str) -> bytes:
    producer = f"{APP_NAME} {__version__}"
    t, a, s = escape(title), escape(author), escape(subject)
    props = [
        ("DocumentFileName", "The name of the embedded XML document"),
        ("DocumentType",
         "The type of the hybrid document in capital letters, e.g. INVOICE or ORDER"),
        ("Version", "The actual version of the standard applying to the embedded XML document"),
        ("ConformanceLevel", "The conformance level of the embedded XML document"),
    ]
    prop_xml = "".join(
        f"""
              <rdf:li rdf:parseType="Resource">
                <pdfaProperty:name>{name}</pdfaProperty:name>
                <pdfaProperty:valueType>Text</pdfaProperty:valueType>
                <pdfaProperty:category>external</pdfaProperty:category>
                <pdfaProperty:description>{desc}</pdfaProperty:description>
              </rdf:li>""" for name, desc in props)
    xmp = f"""<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/">
  <rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
    <rdf:Description rdf:about="" xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/">
      <pdfaid:part>3</pdfaid:part>
      <pdfaid:conformance>B</pdfaid:conformance>
    </rdf:Description>
    <rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/">
      <dc:format>application/pdf</dc:format>
      <dc:title><rdf:Alt><rdf:li xml:lang="x-default">{t}</rdf:li></rdf:Alt></dc:title>
      <dc:creator><rdf:Seq><rdf:li>{a}</rdf:li></rdf:Seq></dc:creator>
      <dc:description><rdf:Alt><rdf:li xml:lang="x-default">{s}</rdf:li></rdf:Alt></dc:description>
    </rdf:Description>
    <rdf:Description rdf:about="" xmlns:pdf="http://ns.adobe.com/pdf/1.3/">
      <pdf:Producer>{producer}</pdf:Producer>
    </rdf:Description>
    <rdf:Description rdf:about="" xmlns:xmp="http://ns.adobe.com/xap/1.0/">
      <xmp:CreatorTool>{producer}</xmp:CreatorTool>
      <xmp:CreateDate>{_xmp_date(created)}</xmp:CreateDate>
      <xmp:ModifyDate>{_xmp_date(created)}</xmp:ModifyDate>
      <xmp:MetadataDate>{_xmp_date(created)}</xmp:MetadataDate>
    </rdf:Description>
    <rdf:Description rdf:about=""
        xmlns:pdfaExtension="http://www.aiim.org/pdfa/ns/extension/"
        xmlns:pdfaSchema="http://www.aiim.org/pdfa/ns/schema#"
        xmlns:pdfaProperty="http://www.aiim.org/pdfa/ns/property#">
      <pdfaExtension:schemas>
        <rdf:Bag>
          <rdf:li rdf:parseType="Resource">
            <pdfaSchema:schema>Factur-X PDFA Extension Schema</pdfaSchema:schema>
            <pdfaSchema:namespaceURI>{FX_NAMESPACE}</pdfaSchema:namespaceURI>
            <pdfaSchema:prefix>fx</pdfaSchema:prefix>
            <pdfaSchema:property>
              <rdf:Seq>{prop_xml}
              </rdf:Seq>
            </pdfaSchema:property>
          </rdf:li>
        </rdf:Bag>
      </pdfaExtension:schemas>
    </rdf:Description>
    <rdf:Description rdf:about="" xmlns:fx="{FX_NAMESPACE}">
      <fx:DocumentType>INVOICE</fx:DocumentType>
      <fx:DocumentFileName>{xml_filename}</fx:DocumentFileName>
      <fx:Version>1.0</fx:Version>
      <fx:ConformanceLevel>{conformance_level}</fx:ConformanceLevel>
    </rdf:Description>
  </rdf:RDF>
</x:xmpmeta>
<?xpacket end="w"?>"""
    return xmp.encode("utf-8")


def make_zugferd_pdf(pdf_bytes: bytes, xml_bytes: bytes, *, xml_filename: str,
                     conformance_level: str, title: str, author: str, subject: str = "",
                     created: datetime | None = None, lang: str = "de") -> bytes:
    """Convert a (visual) PDF into a ZUGFeRD-compliant PDF/A-3b.

    ``xml_bytes`` must be trusted XML created by AutoFERD; ``lang`` is the
    document language (``/Lang``) and the language of the default subject.
    """
    created = (created or datetime.now(timezone.utc)).astimezone(timezone.utc)
    created = created.replace(microsecond=0)
    subject = subject or tr("Electronic invoice ({level})", lang, level=conformance_level)
    producer = f"{APP_NAME} {__version__}"

    with pikepdf.open(io.BytesIO(pdf_bytes)) as pdf:
        root = pdf.Root

        # 1) document information – identical to the XMP data
        pdf.trailer.Info = pdf.make_indirect(Dictionary(
            Title=String(title), Author=String(author), Subject=String(subject),
            Creator=String(producer), Producer=String(producer),
            CreationDate=String(_pdf_date(created)), ModDate=String(_pdf_date(created)),
        ))

        # 2) XMP metadata
        xmp = build_xmp(title=title, author=author, subject=subject, created=created,
                        xml_filename=xml_filename, conformance_level=conformance_level)
        meta = pdf.make_stream(xmp)
        meta.Type = Name.Metadata
        meta.Subtype = Name.XML
        root.Metadata = meta

        # 3) OutputIntent (sRGB)
        icc = pdf.make_stream(_srgb_icc())
        icc.N = 3
        root.OutputIntents = Array([pdf.make_indirect(Dictionary(
            Type=Name.OutputIntent, S=Name.GTS_PDFA1,
            OutputConditionIdentifier=String("sRGB IEC61966-2.1"),
            Info=String("sRGB IEC61966-2.1"), DestOutputProfile=icc,
        ))])

        # 4) embed the XML (EmbeddedFile + Filespec with AFRelationship)
        ef = pdf.make_stream(xml_bytes)
        ef.Type = Name.EmbeddedFile
        ef.Subtype = Name("/text/xml")
        ef.Params = Dictionary(
            ModDate=String(_pdf_date(created)), Size=len(xml_bytes),
            # MD5 is required by the PDF specification for /CheckSum (not a security use)
            CheckSum=String(hashlib.md5(xml_bytes, usedforsecurity=False).digest()),
        )
        filespec = pdf.make_indirect(Dictionary(
            Type=Name.Filespec, F=String(xml_filename), UF=String(xml_filename),
            Desc=String("Factur-X/ZUGFeRD invoice data"),
            AFRelationship=Name.Alternative,
            EF=Dictionary(F=ef, UF=ef),
        ))
        root.Names = Dictionary(EmbeddedFiles=Dictionary(
            Names=Array([String(xml_filename), filespec])))
        root.AF = Array([filespec])
        root.PageMode = Name.UseAttachments
        root.MarkInfo = Dictionary(Marked=False)
        root.Lang = String("de-DE" if lang == "de" else "en")

        out = io.BytesIO()
        pdf.save(out, min_version="1.7", fix_metadata_version=False,
                 object_stream_mode=pikepdf.ObjectStreamMode.disable)
        return out.getvalue()
