"""Beispielrechnungen (fiktive Daten) für GUI-Demo und Tests."""

from __future__ import annotations

import io
import os
from datetime import date, timedelta
from decimal import Decimal as D
from functools import lru_cache

from .model import Address, BankAccount, Invoice, LineItem, Logo, Party


@lru_cache(maxsize=8)
def demo_logo_png(initials: str, name: str, color: tuple[int, int, int]) -> bytes:
    """Erzeugt ein fiktives Demo-Logo (Signet mit Initialen + Firmenname) als PNG."""
    import reportlab
    from PIL import Image, ImageDraw, ImageFont

    font_dir = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    bold = ImageFont.truetype(os.path.join(font_dir, "VeraBd.ttf"), 150)
    text_font = ImageFont.truetype(os.path.join(font_dir, "VeraBd.ttf"), 96)
    text_w = int(text_font.getlength(name))
    width, height = 300 + 40 + text_w + 20, 300
    img = Image.new("RGBA", (width, height), (255, 255, 255, 0))  # transparenter Hintergrund
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((0, 0, 299, 299), radius=60, fill=(*color, 255))
    draw.text((150, 150), initials, font=bold, fill=(255, 255, 255, 255), anchor="mm")
    draw.text((340, 150), name, font=text_font, fill=(*color, 255), anchor="lm")
    out = io.BytesIO()
    img.save(out, format="PNG")
    return out.getvalue()


def demo_logo(initials: str, name: str, color: tuple[int, int, int], **kwargs) -> Logo:
    from .logo import logo_from_bytes

    return logo_from_bytes(demo_logo_png(initials, name, color),
                           filename=f"{name.lower().replace(' ', '-')}-logo.png", **kwargs)


def _seller_de() -> Party:
    return Party(
        name="Muster Software GmbH",
        contact_name="Erika Mustermann",
        address=Address("Beispielstraße 12", "", "10115", "Berlin", "DE"),
        vat_id="DE123456789",
        tax_number="30/123/45678",
        legal_id="HRB 123456 B",
        email="rechnung@muster-software.example",
        phone="+49 30 1234567",
    )


def _bank_de() -> BankAccount:
    return BankAccount(iban="DE02120300000000202051", bic="BYLADEM1001",
                       account_name="Muster Software GmbH", bank_name="Beispielbank")


def sample_de(today: date | None = None) -> Invoice:
    """Inländische B2B-Rechnung Deutschland, 19 % und 7 %."""
    today = today or date(2026, 11, 27)
    return Invoice(
        profile="EN16931",
        number="RE-2026-0001",
        issue_date=today,
        delivery_date=today - timedelta(days=3),
        due_date=today + timedelta(days=14),
        payment_terms="Zahlbar innerhalb von 14 Tagen ohne Abzug.",
        order_reference="PO-4711",
        note="Vielen Dank für Ihren Auftrag.",
        seller=_seller_de(),
        buyer=Party(
            name="Beispiel Handel AG",
            contact_name="Max Mustermann",
            address=Address("Hauptstraße 1", "Gebäude B", "80331", "München", "DE"),
            vat_id="DE987654321",
            email="einkauf@beispiel-handel.example",
        ),
        bank=_bank_de(),
        logo=demo_logo("MS", "Muster Software", (33, 77, 135), position="right",
                       width_mm=D("55")),
        items=[
            LineItem("Softwarelizenz AutoFERD Pro", "Jahreslizenz, 5 Arbeitsplätze",
                     D("5"), "C62", D("199.00"), "S", D("19"), "LIC-PRO"),
            LineItem("Einrichtung und Schulung", "", D("3.5"), "HUR", D("95.00"), "S", D("19")),
            LineItem("Fachbuch E-Rechnung", "", D("2"), "C62", D("39.90"), "S", D("7"), "BK-01"),
        ],
    )


def sample_at(today: date | None = None) -> Invoice:
    """Inländische B2B-Rechnung Österreich, 20 % und 10 %, Betrag > 10.000 € (UID Empfänger)."""
    today = today or date(2026, 11, 27)
    return Invoice(
        profile="EN16931",
        number="2026-AT-0042",
        issue_date=today,
        delivery_date=today,
        due_date=today + timedelta(days=30),
        payment_terms="Zahlbar binnen 30 Tagen netto.",
        seller=Party(
            name="Alpen Consulting GmbH",
            contact_name="Johann Huber",
            address=Address("Ringstraße 5", "", "1010", "Wien", "AT"),
            vat_id="ATU12345678",
            legal_id="FN 123456 a",
            email="office@alpen-consulting.example",
            phone="+43 1 2345678",
        ),
        buyer=Party(
            name="Tiroler Bau KG",
            address=Address("Museumstraße 3", "", "6020", "Innsbruck", "AT"),
            vat_id="ATU87654321",
            email="buchhaltung@tiroler-bau.example",
        ),
        bank=BankAccount(iban="AT611904300234573201", bic="BKAUATWW",
                         account_name="Alpen Consulting GmbH"),
        logo=demo_logo("AC", "Alpen Consulting", (180, 30, 45), position="left",
                       width_mm=D("70")),
        items=[
            LineItem("Projektberatung", "Digitalisierung Rechnungseingang", D("80"), "HUR",
                     D("140.00"), "S", D("20")),
            LineItem("Fachliteratur", "", D("10"), "C62", D("45.00"), "S", D("10")),
        ],
    )


def sample_reverse_charge(today: date | None = None) -> Invoice:
    """Deutsche Leistung an österreichischen Unternehmer (Reverse Charge, AE)."""
    today = today or date(2026, 11, 27)
    inv = sample_de(today)
    inv.number = "RE-2026-0002"
    inv.buyer = Party(
        name="Alpen Consulting GmbH",
        address=Address("Ringstraße 5", "", "1010", "Wien", "AT"),
        vat_id="ATU12345678",
        email="office@alpen-consulting.example",
    )
    inv.items = [
        LineItem("IT-Beratungsleistung", "Leistungszeitraum November 2026", D("12"), "HUR",
                 D("120.00"), "AE", D("0")),
    ]
    inv.delivery_date = None
    inv.period_start = date(today.year, today.month, 1)
    inv.period_end = today
    return inv


def sample_small_business(today: date | None = None) -> Invoice:
    """Kleinunternehmer nach § 19 UStG (Kategorie E)."""
    today = today or date(2026, 11, 27)
    inv = sample_de(today)
    inv.number = "2026-017"
    inv.seller = Party(
        name="Grafikdesign Lena Beispiel",
        party_id="70012",  # Lieferantennummer beim Kunden (BT-29), erfüllt BR-CO-26
        contact_name="Lena Beispiel",
        address=Address("Gartenweg 7", "", "50667", "Köln", "DE"),
        tax_number="215/5678/1234",
        email="hallo@lena-beispiel.example",
        phone="+49 221 998877",
    )
    inv.bank = BankAccount(iban="DE89370400440532013000", bic="COBADEFFXXX",
                           account_name="Lena Beispiel")
    inv.logo = Logo()  # Kleinunternehmerin ohne Logo
    inv.items = [
        LineItem("Logo-Entwurf", "inkl. 2 Korrekturschleifen", D("1"), "LS", D("650.00"),
                 "E", D("0")),
    ]
    return inv


def sample_xrechnung(today: date | None = None) -> Invoice:
    """Rechnung an eine deutsche Behörde im Profil XRECHNUNG (Leitweg-ID)."""
    today = today or date(2026, 11, 27)
    inv = sample_de(today)
    inv.profile = "XRECHNUNG"
    inv.number = "RE-2026-0003"
    inv.buyer_reference = "04011000-12345-34"
    inv.buyer = Party(
        name="Beispielbehörde des Bundes",
        address=Address("Amtsplatz 1", "", "53113", "Bonn", "DE"),
        email="erechnung@behoerde.example",
    )
    inv.order_reference = ""
    return inv


SAMPLES = {
    "Deutschland – Standard (19 %/7 %)": sample_de,
    "Österreich – Standard (20 %/10 %)": sample_at,
    "Reverse Charge DE → AT": sample_reverse_charge,
    "Kleinunternehmer (§ 19 UStG)": sample_small_business,
    "XRechnung an Behörde": sample_xrechnung,
}
