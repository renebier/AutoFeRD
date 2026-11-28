"""Datenmodell einer Rechnung (unabhängig von GUI und Ausgabeformat)."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from .codes import DEFAULT_PROFILE


@dataclass
class Address:
    line1: str = ""          # Straße und Hausnummer (BT-35 / BT-50)
    line2: str = ""          # Adresszusatz (BT-36 / BT-51)
    postcode: str = ""       # PLZ (BT-38 / BT-53)
    city: str = ""           # Ort (BT-37 / BT-52)
    country: str = "DE"      # ISO 3166-1 alpha-2 (BT-40 / BT-55)


@dataclass
class Party:
    name: str = ""            # Firmenname (BT-27 / BT-44)
    party_id: str = ""        # Kennung, z. B. Lieferanten-/Kundennummer (BT-29 / BT-46)
    contact_name: str = ""    # Ansprechpartner (BT-41 / BT-56)
    address: Address = field(default_factory=Address)
    vat_id: str = ""          # USt-IdNr. / UID (BT-31 / BT-48)
    tax_number: str = ""      # Steuernummer (BT-32), nur Verkäufer
    legal_id: str = ""        # Handelsregister o. Ä. (BT-30 / BT-47)
    email: str = ""           # E-Mail, auch elektronische Adresse (BT-34 / BT-49, BT-43)
    phone: str = ""           # Telefon (BT-42)


@dataclass
class BankAccount:
    iban: str = ""            # BT-84
    bic: str = ""             # BT-86
    account_name: str = ""    # BT-85
    bank_name: str = ""       # nur für den Sichtteil


@dataclass
class Logo:
    """Firmenlogo für den Sichtteil der Rechnung (nicht Bestandteil des XML)."""

    data: str = ""                       # Bild als Base64 (beim Import zu PNG normalisiert)
    filename: str = ""                   # ursprünglicher Dateiname, nur zur Anzeige
    position: str = "right"              # "left" oder "right" im Briefkopf
    width_mm: Decimal = Decimal("45")    # gewünschte Breite; Höhe proportional, begrenzt

    @property
    def present(self) -> bool:
        return bool(self.data.strip())


DEFAULT_ACCENT = "#214D87"


@dataclass
class Design:
    """Gestaltung des Sichtteils (nicht Bestandteil des XML).

    Texte dürfen Platzhalter enthalten, z. B. ``{kunde}``, ``{nummer}``, ``{betrag}``
    (siehe ``autoferd.design.PLACEHOLDERS``).
    """

    accent_color: str = DEFAULT_ACCENT   # Titel, Tabellenkopf, Linien (#RRGGBB)
    intro_text: str = ""                 # Einleitung über der Positionstabelle
    closing_text: str = ""               # Schlusstext / Grußformel
    footer_note: str = ""                # zusätzliche Fußzeile (z. B. Geschäftsführung)


@dataclass
class LineItem:
    name: str = ""                       # BT-153
    description: str = ""                # BT-154
    quantity: Decimal = Decimal("1")     # BT-129
    unit: str = "C62"                    # BT-130
    unit_price: Decimal = Decimal("0")   # BT-146 (netto)
    vat_category: str = "S"              # BT-151
    vat_rate: Decimal = Decimal("19")    # BT-152
    item_id: str = ""                    # BT-155 (Artikelnummer)


@dataclass
class Invoice:
    profile: str = DEFAULT_PROFILE
    number: str = ""                       # BT-1
    type_code: str = "380"                 # BT-3
    issue_date: date = field(default_factory=date.today)   # BT-2
    currency: str = "EUR"                  # BT-5
    delivery_date: date | None = None      # BT-72
    period_start: date | None = None       # BT-73
    period_end: date | None = None         # BT-74
    due_date: date | None = None           # BT-9
    payment_terms: str = ""                # BT-20
    payment_means: str = "58"              # BT-81
    payment_reference: str = ""            # BT-83 (Verwendungszweck)
    buyer_reference: str = ""              # BT-10 (Käuferreferenz / Leitweg-ID)
    order_reference: str = ""              # BT-13 (Bestellnummer)
    contract_reference: str = ""           # BT-12
    preceding_invoice: str = ""            # BT-25 (bei Korrektur/Gutschrift)
    preceding_invoice_date: date | None = None  # BT-26
    note: str = ""                         # BT-22
    prepaid_amount: Decimal = Decimal("0")  # BT-113
    # Befreiungsgründe je USt-Kategorie (BT-120), z. B. {"E": "Kleinunternehmer …"}
    exemption_reasons: dict[str, str] = field(default_factory=dict)
    seller: Party = field(default_factory=Party)
    buyer: Party = field(default_factory=Party)
    bank: BankAccount = field(default_factory=BankAccount)
    logo: Logo = field(default_factory=Logo)
    design: Design = field(default_factory=Design)
    items: list[LineItem] = field(default_factory=list)

    # ------------------------------------------------------------------ JSON
    def to_dict(self) -> dict[str, Any]:
        return _encode(asdict(self))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Invoice:
        return _decode(cls, data)

    @classmethod
    def load(cls, path: str | Path) -> Invoice:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------
# (De-)Serialisierung: Decimal → String, date → ISO-String

def _encode(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _encode(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_encode(v) for v in value]
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, date):
        return value.isoformat()
    return value


def _decode(cls: type, data: dict[str, Any]) -> Any:
    kwargs = {}
    hints = {f.name: f for f in fields(cls)}
    for name, f in hints.items():
        if name not in data:
            continue
        raw = data[name]
        kwargs[name] = _decode_value(f.type, raw)
    return cls(**kwargs)


_NESTED = {"Address": Address, "Party": Party, "BankAccount": BankAccount, "LineItem": LineItem,
           "Logo": Logo, "Design": Design}


def _decode_value(type_hint: Any, raw: Any) -> Any:
    if isinstance(type_hint, str):
        hint = type_hint
    else:
        hint = getattr(type_hint, "__name__", str(type_hint))
    if raw is None:
        return None
    if hint in _NESTED:
        return _decode(_NESTED[hint], raw)
    if hint.startswith("list[LineItem]"):
        return [_decode(LineItem, r) for r in raw]
    if hint.startswith("Decimal"):
        return to_decimal(raw)
    if hint.startswith("date"):
        return date.fromisoformat(raw) if raw else None
    return raw


def to_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    """Wandelt Eingaben wie "1.234,50", "12,5" oder 3 robust in Decimal um."""
    if isinstance(value, Decimal):
        return value
    if value is None:
        return default
    text = str(value).strip().replace(" ", "").replace("€", "")
    if not text:
        return default
    if "," in text:
        # deutsche Schreibweise: Punkt = Tausendertrenner, Komma = Dezimaltrenner
        text = text.replace(".", "").replace(",", ".")
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Keine gültige Zahl: {value!r}") from exc
