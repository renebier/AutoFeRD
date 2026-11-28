"""Sichtteil der Rechnung (ReportLab) und Formatierungsfunktionen."""

import io
import re
from datetime import date
from decimal import Decimal as D

import pikepdf
import pytest
from pypdf import PdfReader

from autoferd.model import LineItem
from autoferd.pdf_render import fmt_date, fmt_iban, fmt_money, fmt_number, render_pdf
from autoferd.samples import sample_reverse_charge, sample_xrechnung


def pdf_text(data: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)


class TestFormatting:
    @pytest.mark.parametrize("value,expected", [
        ("0", "0,00 €"), ("1", "1,00 €"), ("1234.5", "1.234,50 €"),
        ("1234567.891", "1.234.567,89 €"), ("-50", "-50,00 €"), ("0.005", "0,01 €"),
    ])
    def test_money(self, value, expected):
        assert fmt_money(D(value)) == expected

    def test_money_other_currency(self):
        assert fmt_money(D("10"), "CHF") == "10,00 CHF"

    @pytest.mark.parametrize("value,expected", [
        ("3.5", "3,5"), ("19", "19"), ("19.00", "19"), ("1000", "1.000"),
        ("1234.25", "1.234,25"), ("0", "0"), ("-2", "-2"),
    ])
    def test_number(self, value, expected):
        assert fmt_number(D(value)) == expected

    def test_date(self):
        assert fmt_date(date(2026, 3, 5)) == "05.03.2026"
        assert fmt_date(None) == ""

    def test_iban(self):
        assert fmt_iban("de02120300000000202051") == "DE02 1203 0000 0000 2020 51"


class TestRender:
    def test_returns_pdf(self, invoice):
        data = render_pdf(invoice)
        assert data.startswith(b"%PDF-")

    def test_contains_key_information(self, invoice):
        text = pdf_text(render_pdf(invoice))
        for expected in ["Rechnung Nr. RE-2026-0001", "Beispiel Handel AG", "27.11.2026",
                         "Softwarelizenz AutoFERD Pro", "1.665,12 €", "USt 19 % auf 1.327,50 €",
                         "DE02 1203 0000 0000 2020 51", "DE123456789", "PO-4711"]:
            assert expected in text, expected

    def test_exemption_hint_printed(self):
        text = pdf_text(render_pdf(sample_reverse_charge()))
        assert "Hinweis: Steuerschuldnerschaft des Leistungsempfängers" in text
        assert "01.11.2026 – 27.11.2026" in text  # Leistungszeitraum
        assert "ÖSTERREICH" in text  # Auslandsanschrift mit Land

    def test_xrechnung_shows_leitweg_id(self):
        text = pdf_text(render_pdf(sample_xrechnung()))
        assert "Leitweg-ID" in text and "04011000-12345-34" in text

    def test_prepaid_and_credit_note(self, invoice):
        invoice.prepaid_amount = D("100")
        invoice.type_code = "381"
        invoice.preceding_invoice = "RE-2026-0000"
        invoice.preceding_invoice_date = date(2026, 10, 1)
        text = pdf_text(render_pdf(invoice))
        assert "Gutschrift / Storno Nr. RE-2026-0001" in text
        assert "Bereits gezahlt" in text and "1.565,12 €" in text
        assert "Bezug: Rechnung Nr. RE-2026-0000 vom 01.10.2026" in text

    def test_cash_payment_text(self, invoice):
        invoice.payment_means = "10"
        assert "Zahlungsart: Barzahlung" in pdf_text(render_pdf(invoice))

    def test_multi_page(self, invoice):
        invoice.items = [LineItem(f"Position {i}", quantity=D("1"), unit_price=D("1"))
                         for i in range(60)]
        data = render_pdf(invoice)
        reader = PdfReader(io.BytesIO(data))
        assert len(reader.pages) >= 2
        assert "Seite 2" in reader.pages[1].extract_text()
        assert "Rechnung RE-2026-0001" in reader.pages[1].extract_text()  # Kopfzeile Folgeseite

    def test_only_embedded_fonts(self, invoice):
        with pikepdf.open(io.BytesIO(render_pdf(invoice))) as pdf:
            for page in pdf.pages:
                for font in page.Resources.Font.values():
                    assert "Helvetica" not in str(font.BaseFont)
                    assert "/FontFile2" in font.FontDescriptor, font.BaseFont

    def test_long_texts_do_not_crash(self, invoice):
        invoice.seller.email = "sehr.lange.adresse.fuer.rechnungen@" + "x" * 60 + ".example"
        invoice.items[0].name = "Bezeichnung " * 40
        invoice.items[0].description = "Beschreibung & <Sonderzeichen> " * 10
        assert pdf_text(render_pdf(invoice))


class TestPriceFormatting:
    @pytest.mark.parametrize("value,expected", [
        ("199", "199,00 €"), ("39.9", "39,90 €"), ("0.335", "0,335 €"),
        ("1.23456", "1,2346 €"), ("1250.5", "1.250,50 €"), ("0.12345", "0,1235 €"),
    ])
    def test_price(self, value, expected):
        from autoferd.pdf_render import fmt_price

        assert fmt_price(D(value)) == expected

    def test_price_shown_with_full_precision(self, invoice):
        invoice.items = [LineItem("Schraube", quantity=D("3"), unit_price=D("0.335"))]
        text = pdf_text(render_pdf(invoice))
        assert "0,335 €" in text and "1,01 €" in text  # 3 × 0,335 = 1,005 → 1,01


class TestLogo:
    @staticmethod
    def images(data: bytes) -> list:
        with pikepdf.open(io.BytesIO(data)) as pdf:
            out = []
            for page in pdf.pages:
                for _, obj in page.Resources.get("/XObject", {}).items():
                    if obj.Subtype == "/Image":
                        out.append({"w": int(obj.Width), "h": int(obj.Height),
                                    "cs": str(obj.ColorSpace), "smask": "/SMask" in obj,
                                    "bpc": int(obj.BitsPerComponent)})
            return out

    def test_sample_logo_drawn_once_on_first_page(self, invoice):
        invoice.items = invoice.items * 30  # mehrseitig: Logo nur im Briefkopf der 1. Seite
        imgs_ = self.images(render_pdf(invoice))
        assert len(imgs_) == 1

    def test_image_is_pdfa_friendly(self, invoice):
        from autoferd.logo import logo_from_bytes
        from tests import logo_images

        for factory in (logo_images.rgba_png, logo_images.cmyk_jpeg, logo_images.la_png):
            invoice.logo = logo_from_bytes(factory())
            (img,) = self.images(render_pdf(invoice))
            assert img["cs"] == "/DeviceRGB" and not img["smask"] and img["bpc"] == 8

    def test_no_logo(self, invoice):
        from autoferd.model import Logo

        invoice.logo = Logo()
        assert self.images(render_pdf(invoice)) == []

    def test_invalid_logo_is_skipped(self, invoice):
        invoice.logo.data = "kaputt!!"
        data = render_pdf(invoice)
        assert self.images(data) == [] and "Muster Software GmbH" in pdf_text(data)

    @pytest.mark.parametrize("position", ["left", "right"])
    def test_seller_block_still_printed(self, invoice, position):
        invoice.logo.position = position
        text = pdf_text(render_pdf(invoice))
        assert "Muster Software GmbH" in text and "Beispielstraße 12" in text

    def test_long_name_with_left_logo_does_not_crash(self, invoice):
        invoice.logo.position = "left"
        invoice.logo.width_mm = D("80")
        invoice.seller.name = "Sehr lange Firmenbezeichnung Unternehmensberatung GmbH & Co. KG"
        assert "Co. KG" in pdf_text(render_pdf(invoice))


class TestTaxDisplay:
    """Steuerausweis im Sichtteil folgt exakt den USt-Kategorien des XML.

    Nur S (Normal-/ermäßigter Satz) und Z (Nullsatz) weisen Umsatzsteuer aus; alle anderen
    Kategorien erhalten ausschließlich ihren Pflichthinweis.
    """

    VAT_LINE = re.compile(r"USt \d+(,\d+)? % auf")

    @staticmethod
    def last_page_text(data: bytes) -> str:
        return PdfReader(io.BytesIO(data)).pages[-1].extract_text()

    @staticmethod
    def only(invoice, category, rate="0"):
        invoice.items = [LineItem("Leistung", quantity=D("1"), unit_price=D("100"),
                                  vat_category=category, vat_rate=D(rate))]
        return invoice

    @pytest.mark.parametrize("category,rate,line", [
        ("S", "19", "USt 19 % auf 100,00 € 19,00 €"),
        ("S", "7", "USt 7 % auf 100,00 € 7,00 €"),
        ("Z", "0", "USt 0 % auf 100,00 € 0,00 €"),
    ])
    def test_vat_shown_for_s_and_z(self, invoice, category, rate, line):
        text = pdf_text(render_pdf(self.only(invoice, category, rate)))
        assert line in text
        assert "Steuerart: Umsatzsteuer (USt)" in text
        assert "Summe netto" in text

    @pytest.mark.parametrize("category,hint", [
        ("E", "Kein Ausweis von Umsatzsteuer, da Kleinunternehmer gemäß § 19 UStG"),
        ("AE", "Steuerschuldnerschaft des Leistungsempfängers"),
        ("K", "Steuerfreie innergemeinschaftliche Lieferung"),
        ("G", "Steuerfreie Ausfuhrlieferung"),
        ("O", "Nicht im Inland steuerbare Leistung"),
    ])
    def test_no_vat_for_other_categories(self, invoice, category, hint):
        text = pdf_text(render_pdf(self.only(invoice, category)))
        assert f"Hinweis: {hint}" in text
        assert not self.VAT_LINE.search(text)
        assert "Steuerart" not in text and "Summe netto" not in text
        assert "Steuerbetrag" not in text
        assert "Gesamtbetrag 100,00 €" in text

    def test_no_vat_column_without_vat(self, invoice):
        text = pdf_text(render_pdf(self.only(invoice, "E")))
        header = next(line for line in text.splitlines() if line.startswith("Pos"))
        assert "USt" not in header

    def test_mixed_invoice(self, invoice):
        invoice.items = [
            LineItem("Lizenz", quantity=D("1"), unit_price=D("100"), vat_rate=D("19")),
            LineItem("Beratung RC", quantity=D("1"), unit_price=D("50"), vat_category="AE"),
        ]
        invoice.buyer.vat_id = "ATU12345678"
        text = pdf_text(render_pdf(invoice))
        assert "USt 19 % auf 100,00 € 19,00 €" in text
        assert "Hinweis (RC): Steuerschuldnerschaft des Leistungsempfängers" in text
        assert "Gesamtbetrag 169,00 €" in text
        # Aufstellung: USt nur in der S-Zeile, RC-Zeile ohne Steuer
        assert "USt S – steuerpflichtig 19 % 100,00 € 19,00 € 119,00 €" in text
        assert "– AE – Reverse Charge – 50,00 € – 50,00 €" in text
        assert "Summe 150,00 € 19,00 € 169,00 €" in text
        assert re.search(r"Beratung RC 1 Stück 50,00 € RC 50,00 €", text)

    def test_summary_is_last_block(self, invoice):
        invoice.design.closing_text = "Mit freundlichen Grüßen"
        text = pdf_text(render_pdf(invoice))
        pos = text.index("Steuerart: Umsatzsteuer (USt)")
        assert pos > text.index("Bitte überweisen Sie")
        assert pos > text.index("Mit freundlichen Grüßen")

    def test_summary_rows(self, invoice):
        text = pdf_text(render_pdf(invoice))
        assert "USt S – steuerpflichtig 19 % 1.327,50 € 252,23 € 1.579,73 €" in text
        assert "USt S – steuerpflichtig 7 % 79,80 € 5,59 € 85,39 €" in text
        assert "Summe 1.407,30 € 257,82 € 1.665,12 €" in text

    def test_summary_on_last_page_for_long_invoice(self, invoice):
        invoice.items = [LineItem(f"Position {i}", quantity=D("1"), unit_price=D("1"))
                         for i in range(70)]
        data = render_pdf(invoice)
        assert len(PdfReader(io.BytesIO(data)).pages) >= 2
        assert "Steuerart: Umsatzsteuer (USt)" in self.last_page_text(data)

    def test_samples(self):
        from autoferd.samples import sample_reverse_charge, sample_small_business

        rc = pdf_text(render_pdf(sample_reverse_charge()))
        assert not self.VAT_LINE.search(rc) and "Steuerart" not in rc
        ku = pdf_text(render_pdf(sample_small_business()))
        assert not self.VAT_LINE.search(ku) and "Gesamtbetrag 650,00 €" in ku
