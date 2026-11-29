"""Code lists for EN 16931 / ZUGFeRD (excerpts).

Labels are English source strings; translate them for display with
:func:`autoferd.i18n.tr` (German catalogue in :mod:`autoferd.locale_de`).
"""

from __future__ import annotations

from decimal import Decimal

# --- Profiles ------------------------------------------------------------------
# Key: internal name; values: guideline ID (BT-24), XMP conformance level,
# file name of the embedded XML, display label.
PROFILES: dict[str, dict[str, str]] = {
    "EN16931": {
        "guideline": "urn:cen.eu:en16931:2017",
        "xmp_level": "EN 16931",
        "filename": "factur-x.xml",
        "label": "EN 16931 (standard, B2B)",
    },
    "XRECHNUNG": {
        "guideline": "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0",
        "xmp_level": "XRECHNUNG",
        "filename": "xrechnung.xml",
        "label": "XRECHNUNG 3.0 (German public sector)",
    },
}
DEFAULT_PROFILE = "EN16931"

# Business process (BT-23), recommended by XRechnung
BUSINESS_PROCESS_PEPPOL = "urn:fdc:peppol.eu:2017:poacc:billing:01:1.0"

# --- Invoice type codes (UNTDID 1001) ------------------------------------------
INVOICE_TYPES: dict[str, str] = {
    "380": "Invoice",
    "326": "Partial invoice",
    "386": "Prepayment invoice",
    "384": "Corrected invoice",
    "381": "Credit note",
}

# --- VAT categories (UNTDID 5305) ------------------------------------------------
# The tax type is always VAT (UNTDID 5153 "VAT", BT-118).
TAX_TYPE_CODE = "VAT"
TAX_TYPE_LABEL = "Value added tax (VAT)"

# rate_fixed:     the rate is always 0 (None = rate entered by the user / not allowed for O)
# vatex:          exemption reason code (BT-121)
# default_reason: exemption reason text (BT-120); a dict selects the text by the seller's
#                 country, key "*" is the fallback
VAT_CATEGORIES: dict[str, dict] = {
    "S": {"short": "standard rated", "label": "S – standard/reduced rate",
          "rate_fixed": None, "needs_reason": False, "vatex": None, "default_reason": ""},
    "Z": {"short": "zero rated", "label": "Z – zero rated",
          "rate_fixed": Decimal("0"), "needs_reason": False, "vatex": None,
          "default_reason": ""},
    "E": {"short": "VAT exempt", "label": "E – exempt (e.g. small business)",
          "rate_fixed": Decimal("0"), "needs_reason": True, "vatex": None,
          "default_reason": {
              "*": "VAT exempt small business pursuant to section 19 UStG – no VAT is charged",
              "AT": "VAT exempt: small business pursuant to section 6(1)(27) UStG 1994",
          }},
    "AE": {"short": "reverse charge", "label": "AE – reverse charge (recipient liable)",
           "rate_fixed": Decimal("0"), "needs_reason": True, "vatex": "VATEX-EU-AE",
           "default_reason": {
               "*": "Reverse charge: the recipient of the service is liable for VAT",
               "AT": "Reverse charge: VAT liability passes to the recipient",
           }},
    "K": {"short": "intra-community supply", "label": "K – intra-community supply",
          "rate_fixed": Decimal("0"), "needs_reason": True, "vatex": "VATEX-EU-IC",
          "default_reason": "VAT exempt intra-community supply"},
    "G": {"short": "export", "label": "G – export outside the EU",
          "rate_fixed": Decimal("0"), "needs_reason": True, "vatex": "VATEX-EU-G",
          "default_reason": "VAT exempt export delivery"},
    "O": {"short": "not subject to VAT", "label": "O – not subject to VAT",
          "rate_fixed": None, "needs_reason": True, "vatex": "VATEX-EU-O",
          "default_reason": "Service not subject to VAT in this country"},
}


def default_exemption_reason(category: str, seller_country: str = "") -> str:
    """English default exemption reason (BT-120) for a category and seller country."""
    reason = VAT_CATEGORIES.get(category, {}).get("default_reason", "")
    if isinstance(reason, dict):
        return reason.get((seller_country or "").upper(), reason["*"])
    return reason


# Categories whose rate and amount are shown on the visual invoice. All other categories
# show only their mandatory note (BT-120) instead of a VAT amount.
VAT_SHOWN = frozenset({"S", "Z"})
# Abbreviations for the line table of mixed invoices
VAT_ABBREVIATIONS = {"E": "exempt", "AE": "RC", "K": "ICS", "G": "exp.", "O": "n/s"}

# Common rates offered as defaults
COMMON_VAT_RATES = {
    "DE": ["19", "7", "0"],
    "AT": ["20", "13", "10", "0"],
}

# --- Units (UN/ECE Recommendation 20/21, excerpt) -------------------------------
UNITS: dict[str, str] = {
    "C62": "piece",
    "H87": "piece (H87)",
    "HUR": "hour",
    "MIN": "minute",
    "DAY": "day",
    "WEE": "week",
    "MON": "month",
    "ANN": "year",
    "LS": "lump sum",
    "SET": "set",
    "PR": "pair",
    "KGM": "kilogram",
    "GRM": "gram",
    "TNE": "tonne",
    "MTR": "metre",
    "KMT": "kilometre",
    "MTK": "square metre",
    "MTQ": "cubic metre",
    "LTR": "litre",
    "KWH": "kilowatt hour",
    "P1": "percent",
    "XPK": "package",
}

# --- Payment means (UNTDID 4461, excerpt) ---------------------------------------
PAYMENT_MEANS: dict[str, str] = {
    "58": "SEPA credit transfer",
    "59": "SEPA direct debit",
    "30": "Credit transfer (non-SEPA)",
    "10": "Cash",
    "48": "Bank card",
    "1": "Not defined",
}
PAYMENT_MEANS_NEED_IBAN = {"58", "30"}
PAYMENT_MEANS_DIRECT_DEBIT = {"59"}

# --- Countries (ISO 3166-1 alpha-2, excerpt) -------------------------------------
COUNTRIES: dict[str, str] = {
    "DE": "Germany",
    "AT": "Austria",
    "CH": "Switzerland",
    "LI": "Liechtenstein",
    "BE": "Belgium",
    "BG": "Bulgaria",
    "CY": "Cyprus",
    "CZ": "Czechia",
    "DK": "Denmark",
    "EE": "Estonia",
    "ES": "Spain",
    "FI": "Finland",
    "FR": "France",
    "GR": "Greece",
    "HR": "Croatia",
    "HU": "Hungary",
    "IE": "Ireland",
    "IT": "Italy",
    "LT": "Lithuania",
    "LU": "Luxembourg",
    "LV": "Latvia",
    "MT": "Malta",
    "NL": "Netherlands",
    "PL": "Poland",
    "PT": "Portugal",
    "RO": "Romania",
    "SE": "Sweden",
    "SI": "Slovenia",
    "SK": "Slovakia",
    "NO": "Norway",
    "GB": "United Kingdom",
    "US": "United States",
}

EU_COUNTRIES = {
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU",
    "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
}

# Prefix of the VAT identification number per country (Greece uses "EL")
VAT_ID_PREFIX = {c: c for c in EU_COUNTRIES} | {"GR": "EL"}

CURRENCIES = ["EUR"]
