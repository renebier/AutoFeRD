"""Styling of the visual invoice: colours and texts with placeholders."""

from __future__ import annotations

import re
from decimal import Decimal

from .i18n import tr
from .model import DEFAULT_ACCENT, Design, Invoice

HEX_COLOR = re.compile(r"#[0-9A-Fa-f]{6}")

# Placeholder → description (English source string, used in UI help texts)
PLACEHOLDERS: dict[str, str] = {
    "{customer}": "Name of the recipient",
    "{customer_contact}": "Contact person at the recipient",
    "{number}": "Invoice number",
    "{date}": "Invoice date",
    "{due_date}": "Due date",
    "{amount}": "Amount due",
    "{company}": "Own company name",
    "{contact}": "Own contact person",
}

# German placeholder names of the AutoFERD pre-release – still accepted in existing templates
LEGACY_PLACEHOLDERS: dict[str, str] = {
    "{kunde}": "{customer}",
    "{ansprechpartner_kunde}": "{customer_contact}",
    "{nummer}": "{number}",
    "{datum}": "{date}",
    "{faellig}": "{due_date}",
    "{betrag}": "{amount}",
    "{firma}": "{company}",
    "{ansprechpartner}": "{contact}",
}


def is_valid_color(value: str) -> bool:
    return bool(HEX_COLOR.fullmatch(value or ""))


def rgb(value: str) -> tuple[float, float, float]:
    """``#RRGGBB`` → (r, g, b) in the range 0–1; invalid values give the default colour."""
    if not is_valid_color(value):
        value = DEFAULT_ACCENT
    return tuple(int(value[i:i + 2], 16) / 255 for i in (1, 3, 5))  # type: ignore[return-value]


def tint(color: tuple[float, float, float], amount: float) -> tuple[float, float, float]:
    """Mix a colour with white (``amount=0.9`` → 90 % white)."""
    return tuple(c + (1 - c) * amount for c in color)  # type: ignore[return-value]


def fill_placeholders(text: str, invoice: Invoice, due_payable: Decimal | None = None) -> str:
    """Replace known placeholders; unknown curly braces are left untouched."""
    if not text or "{" not in text:
        return text
    from .pdf_render import fmt_date, fmt_money

    lang = invoice.language
    values = {
        "{customer}": invoice.buyer.name,
        "{customer_contact}": invoice.buyer.contact_name,
        "{number}": invoice.number,
        "{date}": fmt_date(invoice.issue_date, lang),
        "{due_date}": fmt_date(invoice.due_date, lang),
        "{amount}": (fmt_money(due_payable, invoice.currency, lang)
                     if due_payable is not None else ""),
        "{company}": invoice.seller.name,
        "{contact}": invoice.seller.contact_name,
    }
    # Longest names first so that "{ansprechpartner_kunde}" wins over "{ansprechpartner}"
    for legacy in sorted(LEGACY_PLACEHOLDERS, key=len, reverse=True):
        text = text.replace(legacy, LEGACY_PLACEHOLDERS[legacy])
    for key, value in values.items():
        text = text.replace(key, value or "")
    return text


def placeholder_help() -> str:
    return tr("Placeholders: {names}", names=", ".join(PLACEHOLDERS))


__all__ = ["LEGACY_PLACEHOLDERS", "PLACEHOLDERS", "Design", "fill_placeholders",
           "is_valid_color", "placeholder_help", "rgb", "tint"]
