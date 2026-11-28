"""Gestaltung des Sichtteils: Farben und Texte mit Platzhaltern."""

from __future__ import annotations

import re
from decimal import Decimal

from .model import DEFAULT_ACCENT, Design, Invoice

HEX_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")

# Platzhalter → Beschreibung (für Hilfetexte in der Oberfläche)
PLACEHOLDERS: dict[str, str] = {
    "{kunde}": "Name des Empfängers",
    "{ansprechpartner_kunde}": "Ansprechpartner beim Empfänger",
    "{nummer}": "Rechnungsnummer",
    "{datum}": "Rechnungsdatum",
    "{faellig}": "Fälligkeitsdatum",
    "{betrag}": "Zahlbetrag",
    "{firma}": "eigener Firmenname",
    "{ansprechpartner}": "eigener Ansprechpartner",
}


def is_valid_color(value: str) -> bool:
    return bool(HEX_COLOR.fullmatch(value or ""))


def rgb(value: str) -> tuple[float, float, float]:
    """#RRGGBB → (r, g, b) im Bereich 0–1; ungültige Werte ergeben die Standardfarbe."""
    if not is_valid_color(value):
        value = DEFAULT_ACCENT
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))  # type: ignore[return-value]


def tint(color: tuple[float, float, float], amount: float) -> tuple[float, float, float]:
    """Mischt eine Farbe mit Weiß (amount=0.9 → 90 % Weiß)."""
    return tuple(c + (1 - c) * amount for c in color)  # type: ignore[return-value]


def fill_placeholders(text: str, invoice: Invoice, due_payable: Decimal | None = None) -> str:
    """Ersetzt bekannte Platzhalter; unbekannte geschweifte Klammern bleiben stehen."""
    if not text or "{" not in text:
        return text
    from .pdf_render import fmt_date, fmt_money

    values = {
        "{kunde}": invoice.buyer.name,
        "{ansprechpartner_kunde}": invoice.buyer.contact_name,
        "{nummer}": invoice.number,
        "{datum}": fmt_date(invoice.issue_date),
        "{faellig}": fmt_date(invoice.due_date),
        "{betrag}": fmt_money(due_payable, invoice.currency) if due_payable is not None else "",
        "{firma}": invoice.seller.name,
        "{ansprechpartner}": invoice.seller.contact_name,
    }
    for key, value in values.items():
        text = text.replace(key, value or "")
    return text


def placeholder_help() -> str:
    return "Platzhalter: " + ", ".join(PLACEHOLDERS)


__all__ = ["PLACEHOLDERS", "Design", "fill_placeholders", "is_valid_color", "rgb", "tint"]
