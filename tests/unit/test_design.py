"""Gestaltung: Farben, Platzhalter, Ausgabe im PDF, Prüfregel."""

import io
from datetime import date
from decimal import Decimal as D

import pikepdf
import pytest
from pypdf import PdfReader

from autoferd.design import fill_placeholders, is_valid_color, rgb, tint
from autoferd.model import DEFAULT_ACCENT, Design, Invoice
from autoferd.pdf_render import render_pdf
from autoferd.validate import WARNING, check_fields


def pdf_text(data: bytes) -> str:
    return "\n".join(p.extract_text() for p in PdfReader(io.BytesIO(data)).pages)


@pytest.mark.parametrize("value,ok", [
    ("#214D87", True), ("#abcdef", True), ("214D87", False), ("#12345", False),
    ("#GGGGGG", False), ("", False), ("blau", False),
])
def test_is_valid_color(value, ok):
    assert is_valid_color(value) is ok


def test_rgb_and_tint():
    assert rgb("#FF0000") == (1.0, 0.0, 0.0)
    assert rgb("kaputt") == rgb(DEFAULT_ACCENT)
    assert tint((0.0, 0.0, 0.0), 0.9) == pytest.approx((0.9, 0.9, 0.9))


def test_fill_placeholders(invoice):
    text = ("{kunde}|{ansprechpartner_kunde}|{nummer}|{datum}|{faellig}|{betrag}|{firma}|"
            "{ansprechpartner}|{unbekannt}")
    out = fill_placeholders(text, invoice, D("1665.12"))
    assert out == ("Beispiel Handel AG|Max Mustermann|RE-2026-0001|27.11.2026|11.12.2026|"
                   "1.665,12 €|Muster Software GmbH|Erika Mustermann|{unbekannt}")


def test_fill_placeholders_missing_values():
    inv = Invoice(issue_date=date(2026, 1, 2))
    assert fill_placeholders("Fällig {faellig}, Betrag {betrag}.", inv) == "Fällig , Betrag ."
    assert fill_placeholders("ohne Platzhalter", inv) == "ohne Platzhalter"


def test_design_texts_in_pdf(invoice):
    invoice.design = Design(
        accent_color="#B41E2D",
        intro_text="Sehr geehrte Damen und Herren der {kunde},",
        closing_text="Mit freundlichen Grüßen\n{ansprechpartner}",
        footer_note="Geschäftsführung: Erika Mustermann",
    )
    text = pdf_text(render_pdf(invoice))
    assert "Sehr geehrte Damen und Herren der Beispiel Handel AG," in text
    assert "Mit freundlichen Grüßen" in text and "Erika Mustermann" in text
    assert "Geschäftsführung: Erika Mustermann" in text


def test_accent_color_used_in_content_stream(invoice):
    invoice.design.accent_color = "#FF0000"
    with pikepdf.open(io.BytesIO(render_pdf(invoice))) as pdf:
        content = pdf.pages[0].Contents.read_bytes() if not isinstance(
            pdf.pages[0].Contents, pikepdf.Array) else b"".join(
            c.read_bytes() for c in pdf.pages[0].Contents)
    assert b"1 0 0 rg" in content  # Füllfarbe Rot (Tabellenkopf, Firmenname)


def test_default_design_has_no_extra_text(invoice):
    text = pdf_text(render_pdf(invoice))
    assert "Geschäftsführung" not in text and "Mit freundlichen" not in text


def test_invalid_color_warns_and_renders(invoice):
    invoice.design.accent_color = "lila"
    hits = [f for f in check_fields(invoice) if f.code == "AF-60"]
    assert hits and hits[0].level == WARNING and hits[0].field == "design.accent_color"
    assert render_pdf(invoice).startswith(b"%PDF")


def test_very_long_footer_is_shortened(invoice):
    invoice.design.footer_note = "Sehr lange Fußzeile " * 30
    text = pdf_text(render_pdf(invoice))
    assert "…" in text


def test_design_json_roundtrip(invoice, tmp_path):
    invoice.design = Design("#00707A", "Hallo {kunde}", "Tschüss", "Fuß")
    invoice.save(tmp_path / "r.json")
    assert Invoice.load(tmp_path / "r.json").design == invoice.design


def test_old_json_without_design():
    assert Invoice.from_dict({"number": "1"}).design == Design()
