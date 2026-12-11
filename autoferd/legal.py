"""Company law details of the seller printed on invoices.

German company law requires them on every business letter, invoices included:
section 35a GmbHG (GmbH, UG), section 80 AktG (AG), section 125a HGB (GmbH & Co. KG),
section 37a HGB (registered merchants). Austria: section 14 UGB (company register data).
They are not part of section 14 UStG, so a missing entry does not invalidate the invoice
for VAT purposes – AutoFERD warns instead of blocking the export.

The same text is printed on the PDF and written to BT-33 (seller additional legal
information), so the visual invoice shows exactly what the XML says.
"""

from __future__ import annotations

import re

from .i18n import tr
from .model import Party

_NOT_LETTER = r"(?<![^\W\d_])"
_END = r"(?![^\W\d_])"

# legal forms whose managing directors / board members must be stated
CAPITAL_COMPANY = re.compile(_NOT_LETTER + r"(g?GmbH|mbH|UG|AG|KGaA|SE|FlexCo|FlexKapG)" + _END)
# legal forms led by a board (Vorstand) instead of managing directors
BOARD_LED = re.compile(_NOT_LETTER + r"(AG|SE)" + _END)
# legal forms that are entered in the commercial register
REGISTERED = re.compile(
    _NOT_LETTER + r"(g?GmbH|mbH|UG|AG|KGaA|SE|FlexCo|FlexKapG|KG|OHG|OG|e\.\s?K\.|"
    r"e\.\s?Kfm\.|e\.\s?Kfr\.|e\.\s?U\.)" + _END)


def is_capital_company(name: str) -> bool:
    return bool(CAPITAL_COMPANY.search(name))


def is_registered_company(name: str) -> bool:
    return bool(REGISTERED.search(name))


def register_text(seller: Party) -> str:
    """Register court and register number, e.g. ``Amtsgericht Berlin, HRB 12345 B``."""
    court, number = seller.register_court.strip(), seller.legal_id.strip()
    return ", ".join(x for x in (court, number) if x) if court else ""


def legal_info_parts(seller: Party, lang: str) -> list[str]:
    """The seller's company law details as separate statements in the invoice language."""
    parts = []
    directors = seller.managing_directors.strip()
    if directors:
        if BOARD_LED.search(seller.name):
            parts.append(tr("Board: {names}", lang, names=directors))
        else:
            parts.append(tr("Management: {names}", lang, names=directors))
    chair = seller.supervisory_board_chair.strip()
    if chair:
        parts.append(tr("Chair of the supervisory board: {name}", lang, name=chair))
    register = register_text(seller)
    if register:
        if seller.address.country == "AT":
            parts.append(tr("Company register court: {court}", lang, court=register))
        else:
            parts.append(tr("Register court: {court}", lang, court=register))
    return parts


def legal_info_text(seller: Party, lang: str) -> str:
    """All details in one line (BT-33 and the footer)."""
    return " · ".join(legal_info_parts(seller, lang))
