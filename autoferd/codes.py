"""Codelisten für EN 16931 / ZUGFeRD (Auszüge, deutschsprachig beschriftet)."""

from __future__ import annotations

from decimal import Decimal

# --- Profile -----------------------------------------------------------------
# Schlüssel: interner Name; Werte: Guideline-ID (BT-24), XMP-ConformanceLevel,
# Dateiname der eingebetteten XML, Anzeigename.
PROFILES: dict[str, dict[str, str]] = {
    "EN16931": {
        "guideline": "urn:cen.eu:en16931:2017",
        "xmp_level": "EN 16931",
        "filename": "factur-x.xml",
        "label": "EN 16931 (Standard, B2B)",
    },
    "XRECHNUNG": {
        "guideline": "urn:cen.eu:en16931:2017#compliant#urn:xeinkauf.de:kosit:xrechnung_3.0",
        "xmp_level": "XRECHNUNG",
        "filename": "xrechnung.xml",
        "label": "XRECHNUNG 3.0 (öffentliche Auftraggeber DE)",
    },
}
DEFAULT_PROFILE = "EN16931"

# Geschäftsprozess (BT-23), von XRechnung empfohlen
BUSINESS_PROCESS_PEPPOL = "urn:fdc:peppol.eu:2017:poacc:billing:01:1.0"

# --- Rechnungsarten (UNTDID 1001) ---------------------------------------------
INVOICE_TYPES: dict[str, str] = {
    "380": "Rechnung",
    "326": "Teilrechnung",
    "384": "Korrigierte Rechnung",
    "381": "Gutschrift / Storno (Credit Note)",
}

# --- USt-Kategorien (UNTDID 5305) ---------------------------------------------
# rate_fixed: Steuersatz ist fest 0 (bzw. None = kein Satz zulässig)
# vatex: Befreiungscode (BT-121), default_reason: Befreiungsgrund (BT-120)
VAT_CATEGORIES: dict[str, dict] = {
    "S": {"label": "S – Normal-/ermäßigter Satz", "rate_fixed": None, "needs_reason": False,
          "vatex": None, "default_reason": ""},
    "Z": {"label": "Z – Nullsatz", "rate_fixed": Decimal("0"), "needs_reason": False,
          "vatex": None, "default_reason": ""},
    "E": {"label": "E – Steuerbefreit (z. B. Kleinunternehmer)", "rate_fixed": Decimal("0"),
          "needs_reason": True, "vatex": None,
          "default_reason": "Kein Ausweis von Umsatzsteuer, da Kleinunternehmer gemäß § 19 UStG"},
    "AE": {"label": "AE – Reverse Charge (Steuerschuld Empfänger)", "rate_fixed": Decimal("0"),
           "needs_reason": True, "vatex": "VATEX-EU-AE",
           "default_reason": "Steuerschuldnerschaft des Leistungsempfängers"},
    "K": {"label": "K – Innergemeinschaftliche Lieferung", "rate_fixed": Decimal("0"),
          "needs_reason": True, "vatex": "VATEX-EU-IC",
          "default_reason": "Steuerfreie innergemeinschaftliche Lieferung"},
    "G": {"label": "G – Ausfuhr (Drittland)", "rate_fixed": Decimal("0"), "needs_reason": True,
          "vatex": "VATEX-EU-G", "default_reason": "Steuerfreie Ausfuhrlieferung"},
    "O": {"label": "O – Nicht steuerbar", "rate_fixed": None, "needs_reason": True,
          "vatex": "VATEX-EU-O", "default_reason": "Nicht im Inland steuerbare Leistung"},
}

# Gängige Steuersätze als Vorschlag
COMMON_VAT_RATES = {
    "DE": ["19", "7", "0"],
    "AT": ["20", "13", "10", "0"],
}

# --- Einheiten (UN/ECE Recommendation 20/21, Auszug) ---------------------------
UNITS: dict[str, str] = {
    "C62": "Stück",
    "H87": "Stück (piece)",
    "HUR": "Stunde",
    "MIN": "Minute",
    "DAY": "Tag",
    "WEE": "Woche",
    "MON": "Monat",
    "ANN": "Jahr",
    "LS": "Pauschale",
    "SET": "Satz/Set",
    "PR": "Paar",
    "KGM": "Kilogramm",
    "GRM": "Gramm",
    "TNE": "Tonne",
    "MTR": "Meter",
    "KMT": "Kilometer",
    "MTK": "Quadratmeter",
    "MTQ": "Kubikmeter",
    "LTR": "Liter",
    "KWH": "Kilowattstunde",
    "XPK": "Packung",
}

# --- Zahlungsarten (UNTDID 4461, Auszug) --------------------------------------
PAYMENT_MEANS: dict[str, str] = {
    "58": "SEPA-Überweisung",
    "30": "Überweisung (nicht SEPA)",
    "10": "Barzahlung",
    "48": "Kartenzahlung",
    "1": "Nicht festgelegt",
}
PAYMENT_MEANS_NEED_IBAN = {"58", "30"}

# --- Länder (ISO 3166-1 alpha-2, Auszug) --------------------------------------
COUNTRIES: dict[str, str] = {
    "DE": "Deutschland",
    "AT": "Österreich",
    "CH": "Schweiz",
    "LI": "Liechtenstein",
    "BE": "Belgien",
    "BG": "Bulgarien",
    "CY": "Zypern",
    "CZ": "Tschechien",
    "DK": "Dänemark",
    "EE": "Estland",
    "ES": "Spanien",
    "FI": "Finnland",
    "FR": "Frankreich",
    "GR": "Griechenland",
    "HR": "Kroatien",
    "HU": "Ungarn",
    "IE": "Irland",
    "IT": "Italien",
    "LT": "Litauen",
    "LU": "Luxemburg",
    "LV": "Lettland",
    "MT": "Malta",
    "NL": "Niederlande",
    "PL": "Polen",
    "PT": "Portugal",
    "RO": "Rumänien",
    "SE": "Schweden",
    "SI": "Slowenien",
    "SK": "Slowakei",
    "NO": "Norwegen",
    "GB": "Vereinigtes Königreich",
    "US": "Vereinigte Staaten",
}

EU_COUNTRIES = {
    "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU",
    "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK",
}

# Präfix der USt-IdNr. je Land (Griechenland nutzt "EL")
VAT_ID_PREFIX = {c: c for c in EU_COUNTRIES} | {"GR": "EL"}

CURRENCIES = ["EUR"]
