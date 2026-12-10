"""Invoice data model (independent of GUI and output format).

Comments reference the EN 16931 business terms (BT-…) and groups (BG-…).
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field, fields
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from .codes import DEFAULT_PROFILE

DEFAULT_ACCENT = "#214D87"
INVOICE_LANGUAGES = ("de", "en")


@dataclass
class Address:
    line1: str = ""          # street and number (BT-35 / BT-50)
    line2: str = ""          # additional address line (BT-36 / BT-51)
    postcode: str = ""       # BT-38 / BT-53
    city: str = ""           # BT-37 / BT-52
    country: str = "DE"      # ISO 3166-1 alpha-2 (BT-40 / BT-55)


@dataclass
class Party:
    name: str = ""            # company name (BT-27 / BT-44)
    party_id: str = ""        # identifier, e.g. supplier/customer number (BT-29 / BT-46)
    contact_name: str = ""    # contact person (BT-41 / BT-56)
    address: Address = field(default_factory=Address)
    vat_id: str = ""          # VAT identification number (BT-31 / BT-48)
    tax_number: str = ""      # national tax number (BT-32), seller only
    legal_id: str = ""        # trade register number or similar (BT-30 / BT-47)
    email: str = ""           # e-mail, also used as electronic address (BT-34 / BT-49, BT-43)
    phone: str = ""           # BT-42
    # company law details of the seller (section 35a GmbHG, section 80 AktG, section 14 UGB);
    # printed on the invoice and written to BT-33 (seller additional legal information)
    managing_directors: str = ""        # managing directors / board members, comma-separated
    register_court: str = ""            # e.g. "Amtsgericht Berlin-Charlottenburg"
    supervisory_board_chair: str = ""   # chair of the supervisory board, if there is one

    @property
    def is_empty(self) -> bool:
        return not (self.name.strip() or self.address.line1.strip())


@dataclass
class BankAccount:
    iban: str = ""            # BT-84
    bic: str = ""             # BT-86
    account_name: str = ""    # BT-85
    bank_name: str = ""       # visual invoice only


@dataclass
class Logo:
    """Company logo for the visual invoice (not part of the XML)."""

    data: str = ""                       # image as Base64 (normalised to PNG on import)
    filename: str = ""                   # original file name, display only
    position: str = "right"              # "left" or "right" in the letterhead
    width_mm: Decimal = Decimal("45")    # requested width; height follows the aspect ratio

    @property
    def present(self) -> bool:
        return bool(self.data.strip())


@dataclass
class Design:
    """Styling of the visual invoice (not part of the XML).

    Texts may contain placeholders such as ``{customer}``, ``{number}`` or ``{amount}``
    (see ``autoferd.design.PLACEHOLDERS``).
    """

    accent_color: str = DEFAULT_ACCENT   # title, table header, lines (#RRGGBB)
    intro_text: str = ""                 # introduction above the line table
    closing_text: str = ""               # closing text / greeting
    footer_note: str = ""                # additional footer line
    payment_qr: bool = True              # GiroCode / EPC QR code for SEPA credit transfers
    legal_info_top: bool = False         # company law details as a block at the top, not in
                                         # the footer


@dataclass
class LineAllowanceCharge:
    """Allowance (e.g. discount) or charge on a single invoice line, BG-27 / BG-28.

    With ``percent`` set, the amount is ``percent`` of the line's quantity × unit price;
    otherwise ``amount`` is used.
    """

    is_charge: bool = False              # False = allowance (BG-27), True = charge (BG-28)
    percent: Decimal = Decimal("0")      # BT-138 / BT-143
    amount: Decimal = Decimal("0")       # BT-136 / BT-141 (used if no percentage is set)
    reason: str = ""                     # BT-139 / BT-144


@dataclass
class LineItem:
    name: str = ""                       # BT-153
    description: str = ""                # BT-154
    quantity: Decimal = Decimal("1")     # BT-129
    unit: str = "C62"                    # BT-130
    unit_price: Decimal = Decimal("0")   # BT-146 (net)
    vat_category: str = "S"              # BT-151
    vat_rate: Decimal = Decimal("19")    # BT-152
    item_id: str = ""                    # BT-155 (seller's item number)
    allowances_charges: list[LineAllowanceCharge] = field(default_factory=list)
    # price base quantity (BT-149): the unit price applies to this many units,
    # e.g. 100 for a price per 100 percent; line amount = quantity × price / base quantity
    base_quantity: Decimal = Decimal("1")


@dataclass
class Prepayment:
    """Prepayment invoice deducted in a final invoice (German: Anzahlung/Abschlagsrechnung).

    Referenced as preceding invoice (BG-3); its gross amount is part of the paid amount
    (BT-113), its net amount and VAT are listed on the invoice (section 14(5) UStG).
    """

    number: str = ""                     # BT-25
    issue_date: date | None = None       # BT-26
    payment_date: date | None = None     # shown on the invoice only
    net_amount: Decimal = Decimal("0")
    vat_category: str = "S"
    vat_rate: Decimal = Decimal("19")


@dataclass
class AllowanceCharge:
    """Document-level allowance (e.g. discount) or charge (e.g. shipping), BG-20 / BG-21."""

    is_charge: bool = False              # False = allowance (BG-20), True = charge (BG-21)
    amount: Decimal = Decimal("0")       # net amount (BT-92 / BT-99)
    reason: str = ""                     # BT-97 / BT-104
    vat_category: str = "S"              # BT-95 / BT-102
    vat_rate: Decimal = Decimal("19")    # BT-96 / BT-103


@dataclass
class Invoice:
    profile: str = DEFAULT_PROFILE
    language: str = "de"                   # language of the visual invoice and free texts
    # default VAT rate for new lines (None = usual standard rate of the seller's country)
    default_vat_rate: Decimal | None = None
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
    payment_reference: str = ""            # BT-83 (remittance information)
    cash_discount_percent: Decimal = Decimal("0")  # early payment discount (Skonto), in BT-20
    cash_discount_days: int = 0                    # days for the early payment discount
    mandate_reference: str = ""            # BT-89 (SEPA direct debit mandate)
    creditor_id: str = ""                  # BT-90 (SEPA creditor identifier)
    debtor_iban: str = ""                  # BT-91 (account to be debited)
    buyer_reference: str = ""              # BT-10 (buyer reference / German Leitweg-ID)
    order_reference: str = ""              # BT-13 (purchase order number)
    contract_reference: str = ""           # BT-12
    preceding_invoice: str = ""            # BT-25 (for credit notes / corrections)
    preceding_invoice_date: date | None = None  # BT-26
    note: str = ""                         # BT-22
    prepaid_amount: Decimal = Decimal("0")  # BT-113
    # exemption reasons per VAT category (BT-120), e.g. {"E": "Small business …"}
    exemption_reasons: dict[str, str] = field(default_factory=dict)
    seller: Party = field(default_factory=Party)
    buyer: Party = field(default_factory=Party)
    ship_to: Party = field(default_factory=Party)   # deliver-to party (BG-13), optional
    bank: BankAccount = field(default_factory=BankAccount)
    logo: Logo = field(default_factory=Logo)
    design: Design = field(default_factory=Design)
    items: list[LineItem] = field(default_factory=list)
    allowances_charges: list[AllowanceCharge] = field(default_factory=list)
    prepayments: list[Prepayment] = field(default_factory=list)   # final invoices

    # ------------------------------------------------------------------ JSON
    def to_dict(self) -> dict[str, Any]:
        return _encode(asdict(self))

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def save(self, path: str | Path) -> None:
        Path(path).write_text(self.to_json(), encoding="utf-8")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Invoice:
        if not isinstance(data, dict):
            raise ValueError("Invoice data must be a JSON object.")
        return _decode(cls, data)

    @classmethod
    def load(cls, path: str | Path) -> Invoice:
        return cls.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


# ---------------------------------------------------------------------------
# (De)serialisation: Decimal → string, date → ISO string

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
    for f in fields(cls):
        if f.name in data:
            kwargs[f.name] = _decode_value(f.type, data[f.name])
    return cls(**kwargs)


_NESTED = {"Address": Address, "Party": Party, "BankAccount": BankAccount,
           "LineItem": LineItem, "Logo": Logo, "Design": Design,
           "AllowanceCharge": AllowanceCharge, "LineAllowanceCharge": LineAllowanceCharge}
_LISTS = {"list[LineItem]": LineItem, "list[AllowanceCharge]": AllowanceCharge,
          "list[Prepayment]": Prepayment,
          "list[LineAllowanceCharge]": LineAllowanceCharge}


def _decode_value(type_hint: Any, raw: Any) -> Any:
    hint = type_hint if isinstance(type_hint, str) else getattr(type_hint, "__name__",
                                                                  str(type_hint))
    if hint in _NESTED:
        # missing or null nested objects fall back to their defaults
        return _decode(_NESTED[hint], raw) if isinstance(raw, dict) else _NESTED[hint]()
    if hint in _LISTS:
        return [_decode(_LISTS[hint], r) for r in (raw or []) if isinstance(r, dict)]
    if raw is None:
        return None
    if hint.startswith("Decimal"):
        return to_decimal(raw)
    if hint.startswith("date"):
        return date.fromisoformat(raw) if raw else None
    if hint == "int":
        return int(raw)
    if hint == "bool":
        if isinstance(raw, str):
            return raw.strip().lower() in ("1", "true", "yes", "on")
        return bool(raw)
    if hint == "str" and not isinstance(raw, str):
        # hand-written JSON: accept numbers in text fields (e.g. "number": 2026001)
        if isinstance(raw, (int, float, Decimal)) and not isinstance(raw, bool):
            return str(raw)
        raise ValueError(f"Expected text, got {raw!r}")
    return raw


def to_decimal(value: Any, default: Decimal = Decimal("0"), lang: str | None = None) -> Decimal:
    """Parse input such as ``"1.234,50"``, ``"1,234.50"``, ``"12,5"`` or ``3`` into a Decimal.

    If both separators occur, the last one is the decimal separator. A lone comma is a
    decimal comma (German notation) unless ``lang`` is ``"en"`` and the comma groups
    thousands (``"1,234"``). A lone dot is a decimal point unless ``lang`` is ``"de"`` and
    the dot groups thousands (``"1.500"`` = 1500).
    """
    if isinstance(value, Decimal):
        return value
    if value is None:
        return default
    text = str(value).strip().replace(" ", "").replace("\u00a0", "").replace("€", "")
    if not text:
        return default
    if "," in text and "." in text:
        if text.rfind(",") > text.rfind("."):
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        thousands = lang == "en" and re.fullmatch(r"[-+]?\d{1,3}(,\d{3})+", text)
        text = text.replace(",", "") if thousands else text.replace(",", ".")
    elif lang == "de" and re.fullmatch(r"[-+]?[1-9]\d{0,2}(\.\d{3})+", text):
        text = text.replace(".", "")
    try:
        result = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"Not a valid number: {value!r}") from exc
    if not result.is_finite():
        raise ValueError(f"Not a valid number: {value!r}")
    return result
