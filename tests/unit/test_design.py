"""Design: colours, placeholders, output in the PDF, validation rule."""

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
    ("#GGGGGG", False), ("", False), ("blue", False),
])
def test_is_valid_color(value, ok):
    assert is_valid_color(value) is ok


def test_rgb_and_tint():
    assert rgb("#FF0000") == (1.0, 0.0, 0.0)
    assert rgb("broken") == rgb(DEFAULT_ACCENT)
    assert tint((0.0, 0.0, 0.0), 0.9) == pytest.approx((0.9, 0.9, 0.9))


EXPECTED = ("Beispiel Handel AG|Max Mustermann|RE-2026-0001|27.11.2026|11.12.2026|"
            "1.665,12 €|Muster Software GmbH|Erika Mustermann|{unknown}")


def test_fill_placeholders(invoice):
    text = ("{customer}|{customer_contact}|{number}|{date}|{due_date}|{amount}|{company}|"
            "{contact}|{unknown}")
    assert fill_placeholders(text, invoice, D("1665.12")) == EXPECTED


def test_legacy_german_placeholders(invoice):
    """Templates of the AutoFERD pre-release used German placeholder names."""
    text = ("{kunde}|{ansprechpartner_kunde}|{nummer}|{datum}|{faellig}|{betrag}|{firma}|"
            "{ansprechpartner}|{unknown}")
    assert fill_placeholders(text, invoice, D("1665.12")) == EXPECTED


def test_placeholders_follow_invoice_language(invoice):
    invoice.language = "en"
    out = fill_placeholders("{date} {due_date} {amount}", invoice, D("1665.12"))
    assert out == "2026-11-27 2026-12-11 €1,665.12"


def test_placeholder_help(german_ui):
    from autoferd.design import placeholder_help

    assert placeholder_help().startswith("Platzhalter: {customer}")


def test_fill_placeholders_missing_values():
    inv = Invoice(issue_date=date(2026, 1, 2))
    assert fill_placeholders("Due {due_date}, amount {amount}.", inv) == "Due , amount ."
    assert fill_placeholders("no placeholders", inv) == "no placeholders"


def test_design_texts_in_pdf(invoice):
    invoice.design = Design(
        accent_color="#B41E2D",
        intro_text="Sehr geehrte Damen und Herren der {customer},",
        closing_text="Mit freundlichen Grüßen\n{contact}",
        footer_note="Es gelten unsere AGB · muster.example/agb",
    )
    text = pdf_text(render_pdf(invoice))
    assert "Sehr geehrte Damen und Herren der Beispiel Handel AG," in text
    assert "Mit freundlichen Grüßen" in text and "Erika Mustermann" in text
    assert "Es gelten unsere AGB · muster.example/agb" in text


def test_accent_color_used_in_content_stream(invoice):
    invoice.design.accent_color = "#FF0000"
    with pikepdf.open(io.BytesIO(render_pdf(invoice))) as pdf:
        content = pdf.pages[0].Contents.read_bytes() if not isinstance(
            pdf.pages[0].Contents, pikepdf.Array) else b"".join(
            c.read_bytes() for c in pdf.pages[0].Contents)
    assert b"1 0 0 rg" in content  # red fill colour (table header, company name)


def test_default_design_has_no_extra_text(invoice):
    invoice.seller.managing_directors = ""   # company details are printed independently
    text = pdf_text(render_pdf(invoice))
    assert "Geschäftsführung" not in text and "Mit freundlichen" not in text


def test_invalid_color_warns_and_renders(invoice):
    invoice.design.accent_color = "purple"
    hits = [f for f in check_fields(invoice) if f.code == "AF-60"]
    assert hits and hits[0].level == WARNING and hits[0].field == "design.accent_color"
    assert render_pdf(invoice).startswith(b"%PDF")


def test_very_long_footer_wraps_and_is_complete(invoice):
    invoice.design.footer_note = " ".join(f"Fußzeile{i}" for i in range(60))
    text = pdf_text(render_pdf(invoice))
    assert "…" not in text
    assert all(f"Fußzeile{i}" in text for i in range(60))


def test_design_json_roundtrip(invoice, tmp_path):
    invoice.design = Design("#00707A", "Hallo {customer}", "Tschüss", "Fuß")
    invoice.save(tmp_path / "r.json")
    assert Invoice.load(tmp_path / "r.json").design == invoice.design


def test_old_json_without_design():
    assert Invoice.from_dict({"number": "1"}).design == Design()
