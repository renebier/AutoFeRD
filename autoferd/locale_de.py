"""German translations of all user-facing strings (English source string → German).

Keep the keys identical to the English strings in the code. ``tools/i18n_keys.py --missing``
lists strings without a translation; the test suite fails if one is missing.
Placeholders in curly braces (``{name}``) must be kept unchanged.
"""

from __future__ import annotations

GERMAN: dict[str, str] = {
    # ------------------------------------------------------------------ code lists
    "EN 16931 (standard, B2B)": "EN 16931 (Standard, B2B)",
    "XRECHNUNG 3.0 (German public sector)": "XRECHNUNG 3.0 (öffentliche Auftraggeber DE)",
    "Invoice": "Rechnung",
    "Partial invoice": "Teilrechnung",
    "Corrected invoice": "Korrigierte Rechnung",
    "Credit note": "Gutschrift / Storno",
    "Value added tax (VAT)": "Umsatzsteuer (USt)",
    "standard rated": "steuerpflichtig",
    "zero rated": "Nullsatz",
    "VAT exempt": "steuerbefreit",
    "reverse charge": "Reverse Charge",
    "intra-community supply": "innergemeinschaftliche Lieferung",
    "export": "Ausfuhrlieferung",
    "not subject to VAT": "nicht steuerbar",
    "S – standard/reduced rate": "S – Normal-/ermäßigter Satz",
    "Z – zero rated": "Z – Nullsatz",
    "E – exempt (e.g. small business)": "E – Steuerbefreit (z. B. Kleinunternehmer)",
    "AE – reverse charge (recipient liable)": "AE – Reverse Charge (Steuerschuld Empfänger)",
    "K – intra-community supply": "K – Innergemeinschaftliche Lieferung",
    "G – export outside the EU": "G – Ausfuhr (Drittland)",
    "O – not subject to VAT": "O – Nicht steuerbar",
    "standard/reduced rate": "Normal-/ermäßigter Satz",
    "exempt": "frei",
    "export outside the EU": "Ausfuhr",
    "VAT exempt small business pursuant to section 19 UStG – no VAT is charged":
        "Umsatzsteuerbefreiter Kleinunternehmer gemäß § 19 UStG – es wird keine "
        "Umsatzsteuer berechnet",
    "VAT exempt: small business pursuant to section 6(1)(27) UStG 1994":
        "Umsatzsteuerfrei aufgrund der Kleinunternehmerregelung gemäß § 6 Abs. 1 Z 27 UStG",
    "Reverse charge: the recipient of the service is liable for VAT":
        "Steuerschuldnerschaft des Leistungsempfängers",
    "Reverse charge: VAT liability passes to the recipient":
        "Übergang der Steuerschuld auf den Leistungsempfänger",
    "VAT exempt intra-community supply": "Steuerfreie innergemeinschaftliche Lieferung",
    "VAT exempt export delivery": "Steuerfreie Ausfuhrlieferung",
    "Service not subject to VAT in this country": "Nicht im Inland steuerbare Leistung",
    "RC": "RC",
    "ICS": "igL",
    "n/s": "n. st.",
    "exp.": "Ausf.",
    # units
    "piece": "Stück",
    "piece (H87)": "Stück (H87)",
    "hour": "Stunde",
    "minute": "Minute",
    "day": "Tag",
    "week": "Woche",
    "month": "Monat",
    "year": "Jahr",
    "lump sum": "Pauschale",
    "set": "Satz",
    "pair": "Paar",
    "kilogram": "Kilogramm",
    "gram": "Gramm",
    "tonne": "Tonne",
    "metre": "Meter",
    "kilometre": "Kilometer",
    "square metre": "Quadratmeter",
    "cubic metre": "Kubikmeter",
    "litre": "Liter",
    "kilowatt hour": "Kilowattstunde",
    "package": "Packung",
    # payment means
    "SEPA credit transfer": "SEPA-Überweisung",
    "SEPA direct debit": "SEPA-Lastschrift",
    "Credit transfer (non-SEPA)": "Überweisung (nicht SEPA)",
    "Cash": "Barzahlung",
    "Bank card": "Kartenzahlung",
    "Not defined": "Nicht festgelegt",
    # countries
    "Germany": "Deutschland",
    "Austria": "Österreich",
    "Switzerland": "Schweiz",
    "Liechtenstein": "Liechtenstein",
    "Belgium": "Belgien",
    "Bulgaria": "Bulgarien",
    "Cyprus": "Zypern",
    "Czechia": "Tschechien",
    "Denmark": "Dänemark",
    "Estonia": "Estland",
    "Spain": "Spanien",
    "Finland": "Finnland",
    "France": "Frankreich",
    "Greece": "Griechenland",
    "Croatia": "Kroatien",
    "Hungary": "Ungarn",
    "Ireland": "Irland",
    "Italy": "Italien",
    "Lithuania": "Litauen",
    "Luxembourg": "Luxemburg",
    "Latvia": "Lettland",
    "Malta": "Malta",
    "Netherlands": "Niederlande",
    "Poland": "Polen",
    "Portugal": "Portugal",
    "Romania": "Rumänien",
    "Sweden": "Schweden",
    "Slovenia": "Slowenien",
    "Slovakia": "Slowakei",
    "Norway": "Norwegen",
    "United Kingdom": "Vereinigtes Königreich",
    "United States": "Vereinigte Staaten",
    # ------------------------------------------------------------------ visual invoice (PDF)
    "{title} no. {number}": "{title} Nr. {number}",
    "Reference: invoice no. {number}": "Bezug: Rechnung Nr. {number}",
    "of {date}": "vom {date}",
    "Delivery address: {address}": "Lieferanschrift: {address}",
    "Note ({category})": "Hinweis ({category})",
    "Note": "Hinweis",
    "Attn. {name}": "z. Hd. {name}",
    "Invoice number": "Rechnungsnummer",
    "Invoice date": "Rechnungsdatum",
    "Delivery date": "Leistungsdatum",
    "Service period": "Leistungszeitraum",
    "Due date": "Fällig am",
    "Your order": "Ihre Bestellung",
    "Contract": "Vertrag",
    "Your reference": "Ihre Referenz",
    "Customer number": "Kundennummer",
    "Your VAT ID": "Ihre USt-IdNr.",
    "Tel. {phone}": "Tel. {phone}",
    "VAT ID: {vat_id}": "USt-IdNr.: {vat_id}",
    "Tax no.: {number}": "St.-Nr.: {number}",
    "E-invoice according to ZUGFeRD 2.5 / Factur-X 1.09 (profile {profile}). The embedded "
    "structured data is authoritative.":
        "E-Rechnung nach ZUGFeRD 2.5 / Factur-X 1.09 (Profil {profile}). Maßgeblich sind die "
        "eingebetteten strukturierten Daten.",
    "Page {n}": "Seite {n}",
    "Pos.": "Pos",
    "Description": "Beschreibung",
    "Qty": "Menge",
    "Unit": "Einheit",
    "Unit price": "Einzelpreis",
    "VAT": "USt",
    "Amount": "Betrag",
    "Item no. {id}": "Art.-Nr. {id}",
    "Tax type": "Steuerart",
    "Category": "Kategorie",
    "Rate": "Steuersatz",
    "Net amount": "Nettobetrag",
    "Tax amount": "Steuerbetrag",
    "Gross amount": "Bruttobetrag",
    "Total": "Summe",
    "Tax type: {label}": "Steuerart: {label}",
    "Total of lines": "Summe Positionen",
    "Allowance": "Nachlass",
    "Charge": "Zuschlag",
    "Net total": "Summe netto",
    "{label} on {amount}": "{label} auf {amount}",
    "Total amount": "Gesamtbetrag",
    "Already paid": "Bereits gezahlt",
    "Amount due": "Zahlbetrag",
    "Payment terms: {terms}": "Zahlungsbedingungen: {terms}",
    "If paid within {days} days of the invoice date, a {percent} early payment discount "
    "({amount}) may be deducted; amount to pay: {net}.":
        "Bei Zahlung innerhalb von {days} Tagen ab Rechnungsdatum können {percent} Skonto "
        "({amount}) abgezogen werden; Zahlbetrag dann: {net}.",
    "Payment reference: {reference}": "Verwendungszweck: {reference}",
    "Please transfer {amount} by {date} to the following account: {account}.":
        "Bitte überweisen Sie {amount} bis zum {date} auf folgendes Konto: {account}.",
    "Please transfer {amount} to the following account: {account}.":
        "Bitte überweisen Sie {amount} auf folgendes Konto: {account}.",
    "The amount of {amount} will be collected by SEPA direct debit from your account {iban} "
    "on or after {date}.":
        "Der Betrag von {amount} wird frühestens am {date} per SEPA-Lastschrift von Ihrem "
        "Konto {iban} eingezogen.",
    "The amount of {amount} will be collected by SEPA direct debit from your account "
    "{iban}.":
        "Der Betrag von {amount} wird per SEPA-Lastschrift von Ihrem Konto {iban} eingezogen.",
    "Mandate reference: {mandate}, creditor ID: {creditor}.":
        "Mandatsreferenz: {mandate}, Gläubiger-ID: {creditor}.",
    "Payment method: {means}": "Zahlungsart: {means}",
    "Scan to pay": "Scannen und zahlen",
    "Print GiroCode (QR code for banking apps) on SEPA credit transfer invoices":
        "GiroCode (QR-Code für Banking-Apps) auf Rechnungen mit SEPA-Überweisung drucken",
    "Electronic invoice ({level})": "Elektronische Rechnung ({level})",
    # ------------------------------------------------------------------ design placeholders
    "Name of the recipient": "Name des Empfängers",
    "Contact person at the recipient": "Ansprechpartner beim Empfänger",
    "Own company name": "eigener Firmenname",
    "Own contact person": "eigener Ansprechpartner",
    "Placeholders: {names}": "Platzhalter: {names}",
    "Placeholders:": "Platzhalter:",
    # ------------------------------------------------------------------ validation
    "Error": "Fehler",
    "Warning": "Warnung",
    "Mandatory fields": "Pflichtangaben",
    "XSD": "XSD",
    "Schematron": "Schematron",
    "PDF": "PDF",
    "No findings.": "Keine Befunde.",
    "Unknown profile “{value}”.": "Unbekanntes Profil „{value}“.",
    "Unknown invoice language “{value}” – the PDF is created in English.":
        "Unbekannte Rechnungssprache „{value}“ – die PDF wird auf Englisch erstellt.",
    "Invoice number is missing.": "Rechnungsnummer fehlt.",
    "Unknown invoice type “{value}”.": "Unbekannte Rechnungsart „{value}“.",
    "Currencies other than EUR are not fully supported yet (VAT amount in accounting "
    "currency BT-111 is missing).":
        "Andere Währungen als EUR werden noch nicht vollständig unterstützt (USt-Betrag in "
        "Buchungswährung BT-111 fehlt).",
    "The seller needs a VAT ID, a register number (e.g. HRB) or a seller identifier (e.g. "
    "supplier number at the customer).":
        "Rechnungssteller braucht eine USt-IdNr., eine Registernummer (z. B. HRB) oder eine "
        "Verkäufer-ID (z. B. Lieferantennummer beim Kunden).",
    "VAT ID or tax number of the seller is missing (mandatory under section 14(4) no. 2 "
    "UStG).":
        "USt-IdNr. oder Steuernummer des Rechnungsstellers fehlt (Pflichtangabe nach § 14 "
        "Abs. 4 Nr. 2 UStG).",
    "of the seller": "des Rechnungsstellers",
    "of the buyer": "des Empfängers",
    "VAT ID {of_party} has an invalid format.":
        "USt-IdNr. {of_party} hat kein gültiges Format.",
    "VAT ID {vat_id} does not match the usual format for {country}.":
        "USt-IdNr. {vat_id} entspricht nicht dem üblichen Format für {country}.",
    "At least one invoice line is required.": "Mindestens eine Rechnungsposition ist "
                                              "erforderlich.",
    "Line {n}": "Position {n}",
    "{where}: name is missing.": "{where}: Bezeichnung fehlt.",
    "{where}: unit “{unit}” is not in the selection list.":
        "{where}: Einheit „{unit}“ ist nicht in der Auswahlliste.",
    "{where}: the unit price must not be negative (use a negative quantity for "
    "reductions).":
        "{where}: Der Einzelpreis darf nicht negativ sein (für Minderungen eine negative "
        "Menge verwenden).",
    "{where}: quantity is 0.": "{where}: Menge ist 0.",
    "charge": "Zuschlag",
    "allowance": "Nachlass",
    "{where}: the {kind} needs a percentage between 0 and 100 or an amount greater than 0.":
        "{where}: Der {kind} braucht einen Prozentsatz zwischen 0 und 100 oder einen Betrag "
        "größer als 0.",
    "{where}: the {kind} needs a reason.": "{where}: Der {kind} braucht einen Grund.",
    "{where}: the allowances exceed the line amount.":
        "{where}: Die Nachlässe sind höher als der Positionsbetrag.",
    "{where}: unknown VAT category “{category}”.":
        "{where}: Unbekannte USt-Kategorie „{category}“.",
    "{where}: category S requires a VAT rate greater than 0.":
        "{where}: Bei Kategorie S muss der Steuersatz größer als 0 sein.",
    "Charge {n}": "Zuschlag {n}",
    "Allowance {n}": "Nachlass {n}",
    "{where}: the amount must be greater than 0.": "{where}: Der Betrag muss größer als 0 sein.",
    "{where}: a reason is required.": "{where}: Ein Grund ist erforderlich.",
    "{where}: VAT category {category} does not occur in any invoice line.":
        "{where}: USt-Kategorie {category} kommt in keiner Rechnungsposition vor.",
    "The net total is negative – consider issuing a credit note instead.":
        "Die Nettosumme ist negativ – ggf. stattdessen eine Gutschrift ausstellen.",
    "Reverse charge: VAT ID of the seller is missing.":
        "Reverse Charge: USt-IdNr. des Rechnungsstellers fehlt.",
    "Reverse charge: VAT ID of the buyer is missing.":
        "Reverse Charge: USt-IdNr. des Empfängers fehlt.",
    "Domestic reverse charge applies only in special cases (e.g. section 13b UStG). Please "
    "check.":
        "Reverse Charge im Inland gilt nur in Sonderfällen (z. B. § 13b UStG). Bitte prüfen.",
    "Intra-community supply: VAT IDs of both parties are required.":
        "Innergemeinschaftliche Lieferung: USt-IdNr. beider Parteien erforderlich.",
    "Intra-community supply: delivery date or billing period is required.":
        "Innergemeinschaftliche Lieferung: Lieferdatum oder Leistungszeitraum erforderlich.",
    "An intra-community supply requires a buyer in another EU member state.":
        "Innergemeinschaftliche Lieferung setzt einen Empfänger in einem anderen "
        "EU-Mitgliedstaat voraus.",
    "Export: VAT ID of the seller is missing.":
        "Ausfuhrlieferung: USt-IdNr. des Rechnungsstellers fehlt.",
    "Category O (not subject to VAT) must not be combined with other VAT categories in one "
    "invoice.":
        "Kategorie O (nicht steuerbar) darf nicht mit anderen USt-Kategorien in einer "
        "Rechnung kombiniert werden.",
    "With category O the VAT IDs are not written to the XML (rule BR-O-02).":
        "Bei Kategorie O werden die USt-IdNrn. nicht ins XML übernommen (Regel BR-O-02).",
    "The billing period needs a start and an end.": "Leistungszeitraum braucht Beginn und Ende.",
    "Billing period: the start is after the end.":
        "Leistungszeitraum: Beginn liegt nach dem Ende.",
    "Neither a delivery date nor a billing period is given (mandatory under section 14(4) "
    "no. 6 UStG and section 11 UStG 1994).":
        "Weder Leistungsdatum noch Leistungszeitraum angegeben (Pflichtangabe nach § 14 "
        "Abs. 4 Nr. 6 UStG bzw. § 11 UStG 1994).",
    "Delivery address: country is missing.": "Lieferanschrift: Land fehlt.",
    "Delivery address: postcode or city is missing.": "Lieferanschrift: PLZ oder Ort fehlt.",
    "Specify a due date or payment terms.": "Fälligkeitsdatum oder Zahlungsbedingungen angeben.",
    "The due date is before the invoice date.": "Fälligkeitsdatum liegt vor dem Rechnungsdatum.",
    "Unknown payment means “{value}”.": "Unbekannte Zahlungsart „{value}“.",
    "An IBAN is required for credit transfers.": "Für Überweisungen ist eine IBAN erforderlich.",
    "The IBAN is invalid (check digits).": "Die IBAN ist ungültig (Prüfziffer).",
    "SEPA direct debit: mandate reference is missing.":
        "SEPA-Lastschrift: Mandatsreferenz fehlt.",
    "SEPA direct debit: creditor identifier is missing.":
        "SEPA-Lastschrift: Gläubiger-Identifikationsnummer fehlt.",
    "SEPA direct debit: the creditor identifier looks invalid.":
        "SEPA-Lastschrift: Die Gläubiger-Identifikationsnummer sieht ungültig aus.",
    "SEPA direct debit: IBAN of the account to be debited is missing.":
        "SEPA-Lastschrift: IBAN des zu belastenden Kontos fehlt.",
    "SEPA direct debit: the IBAN of the account to be debited is invalid (check digits).":
        "SEPA-Lastschrift: Die IBAN des zu belastenden Kontos ist ungültig (Prüfziffer).",
    "The amount already paid is higher than the invoice total.":
        "Bereits gezahlter Betrag ist höher als der Gesamtbetrag.",
    "Early payment discount: the percentage must be between 0 and 100.":
        "Skonto: Der Prozentsatz muss zwischen 0 und 100 liegen.",
    "Early payment discount: the number of days must be greater than 0.":
        "Skonto: Die Anzahl der Tage muss größer als 0 sein.",
    "Credit notes and corrections should reference the original invoice number.":
        "Bei Gutschrift/Korrektur sollte die ursprüngliche Rechnungsnummer angegeben werden.",
    "Austria: the seller's VAT ID (UID) is mandatory for invoices above EUR 400 (section "
    "11(1) no. 3 lit. i UStG 1994).":
        "Österreich: UID des Rechnungsstellers ist bei Rechnungen über 400 € Pflicht (§ 11 "
        "Abs. 1 Z 3 lit. i UStG 1994).",
    "Austria: invoices above EUR 10,000 (gross) must state the buyer's VAT ID (section "
    "11(1) no. 3 lit. j UStG 1994).":
        "Österreich: Bei Rechnungen über 10.000 € (brutto) ist die UID des Empfängers "
        "anzugeben (§ 11 Abs. 1 Z 3 lit. j UStG 1994).",
    "The logo cannot be used and is left out: {error}":
        "Logo kann nicht verwendet werden und wird weggelassen: {error}",
    "Unknown logo position “{value}” – the logo is placed on the right.":
        "Unbekannte Logo-Position „{value}“ – das Logo wird rechts platziert.",
    "Accent colour “{value}” is not a colour in the format #RRGGBB – the default "
    "colour is used.":
        "Akzentfarbe „{value}“ ist kein Farbwert im Format #RRGGBB – es wird die "
        "Standardfarbe verwendet.",
    "XRechnung: buyer reference / Leitweg-ID (BT-10) is missing.":
        "XRechnung: Käuferreferenz / Leitweg-ID (BT-10) fehlt.",
    "XRechnung: contact person of the seller is missing.":
        "XRechnung: Ansprechpartner des Rechnungsstellers fehlt.",
    "XRechnung: telephone number of the seller is missing.":
        "XRechnung: Telefonnummer des Rechnungsstellers fehlt.",
    "XRechnung: e-mail address of the seller is missing.":
        "XRechnung: E-Mail des Rechnungsstellers fehlt.",
    "XRechnung: electronic address (e-mail) of the buyer is missing.":
        "XRechnung: Elektronische Adresse (E-Mail) des Empfängers fehlt.",
    "Name {of_party} is missing.": "Name {of_party} fehlt.",
    "Street address {of_party} is missing (the full address is mandatory).":
        "Straße/Anschrift {of_party} fehlt (vollständige Anschrift ist Pflichtangabe).",
    "Postcode {of_party} is missing.": "PLZ {of_party} fehlt.",
    "City {of_party} is missing.": "Ort {of_party} fehlt.",
    "Country {of_party} is missing.": "Land {of_party} fehlt.",
    "E-mail address {of_party} looks invalid.": "E-Mail-Adresse {of_party} sieht ungültig aus.",
    "XML is not well-formed: {error}": "XML nicht wohlgeformt: {error}",
    "Line {line}: {message}": "Zeile {line}: {message}",
    "Schematron validation skipped (package “saxonche” is not installed).":
        "Schematron-Prüfung übersprungen (Paket „saxonche“ nicht installiert).",
    "No ZUGFeRD XML found: {error}": "Kein ZUGFeRD-XML gefunden: {error}",
    "No ZUGFeRD XML is embedded.": "Kein ZUGFeRD-XML eingebettet.",
    "The embedded XML contains a DOCTYPE declaration, which is not allowed.":
        "Das eingebettete XML enthält eine DOCTYPE-Deklaration, die nicht zulässig ist.",
    "The PDF is not marked as PDF/A-3 (pdfaid:part={part}).":
        "PDF ist nicht als PDF/A-3 gekennzeichnet (pdfaid:part={part}).",
    "Factur-X metadata (fx:ConformanceLevel) is missing.":
        "Factur-X-Metadaten (fx:ConformanceLevel) fehlen.",
    "Profile “{value}” is only partially checked by AutoFERD.":
        "Profil „{value}“ wird von AutoFERD nur eingeschränkt geprüft.",
    "The embedded file is called “{name}”, expected “{expected}”.":
        "Eingebettete Datei heißt „{name}“, erwartet „{expected}“.",
    "The invoice contains errors:": "Die Rechnung enthält Fehler:",
    # ------------------------------------------------------------------ logo
    "left": "links",
    "right": "rechts",
    "Images ({patterns})": "Bilder ({patterns})",
    "The logo file is empty.": "Die Logo-Datei ist leer.",
    "The logo file is larger than 10 MB.": "Die Logo-Datei ist größer als 10 MB.",
    "The image is too large ({w} × {h} pixels).": "Das Bild ist zu groß ({w} × {h} Pixel).",
    "Unsupported image format. Allowed are PNG, JPEG, GIF, BMP, WebP and TIFF (no SVG/PDF).":
        "Bildformat wird nicht unterstützt. Erlaubt sind PNG, JPEG, GIF, BMP, WebP und TIFF "
        "(kein SVG/PDF).",
    "The image has no valid size.": "Das Bild hat keine gültige Größe.",
    "The logo data is corrupt (not valid Base64).":
        "Die Logo-Daten sind beschädigt (kein gültiges Base64).",
    "The logo file cannot be read: {error}": "Logo-Datei kann nicht gelesen werden: {error}",
    # ------------------------------------------------------------------ templates
    "Seller, bank account and logo": "Absender, Bankverbindung und Logo",
    "Buyer, references and delivery address": "Empfänger, Referenzen und Lieferanschrift",
    "Lines, allowances/charges and exemption reasons":
        "Positionen, Nachlässe/Zuschläge und Befreiungsgründe",
    "Payment terms, payment means, discount and payment period":
        "Zahlungsbedingungen, Zahlungsart, Skonto und Zahlungsziel",
    "Design (colour, introduction, closing text, footer)":
        "Gestaltung (Farbe, Einleitung, Schlusstext, Fußzeile)",
    "ZUGFeRD profile, invoice type, language and note":
        "ZUGFeRD-Profil, Rechnungsart, Sprache und Bemerkung",
    "Please enter a name for the template.": "Bitte einen Namen für die Vorlage angeben.",
    "The name is too long (at most {max} characters).":
        "Der Name ist zu lang (höchstens {max} Zeichen).",
    "The file is not an AutoFERD template.": "Die Datei ist keine AutoFERD-Vorlage.",
    "The template was created by a newer AutoFERD version.":
        "Die Vorlage stammt aus einer neueren AutoFERD-Version.",
    "The template contains no known parts.": "Die Vorlage enthält keine bekannten Bausteine.",
    "The template contains invalid data: {error}": "Die Vorlage enthält ungültige Daten: {error}",
    "The template “{name}” contains invalid data: {error}":
        "Die Vorlage „{name}“ enthält ungültige Daten: {error}",
    "Payable within 14 days without deduction.": "Zahlbar innerhalb von 14 Tagen ohne Abzug.",
    "Unknown parts: {parts}": "Unbekannte Bausteine: {parts}",
    "Please select at least one part for the template.":
        "Bitte mindestens einen Baustein für die Vorlage auswählen.",
    "The template “{name}” cannot be read: {error}":
        "Vorlage „{name}“ kann nicht gelesen werden: {error}",
    "Template “{name}” not found.": "Vorlage „{name}“ nicht gefunden.",
    "A template “{name}” already exists.":
        "Eine Vorlage „{name}“ gibt es bereits.",
    "Default seller": "Standard-Absender",
    "Taken over from the previous seller template.":
        "Aus der bisherigen Absender-Vorlage übernommen.",
    # ------------------------------------------------------------------ samples
    "Germany – standard (19 %/7 %)": "Deutschland – Standard (19 %/7 %)",
    "Austria – standard (20 %/10 %)": "Österreich – Standard (20 %/10 %)",
    "Reverse charge DE → AT": "Reverse Charge DE → AT",
    "Small business (section 19 UStG)": "Kleinunternehmer (§ 19 UStG)",
    "XRechnung to a public authority": "XRechnung an Behörde",
    "English invoice – reverse charge DE → NL": "Englische Rechnung – Reverse Charge DE → NL",
    "Final invoice with prepayments": "Schlussrechnung mit Anzahlungen",
    "Direct debit, discount, allowance and charge":
        "Lastschrift, Skonto, Nachlass und Zuschlag",
    # ------------------------------------------------------------------ CLI
    "Create and validate ZUGFeRD invoices": "ZUGFeRD-Rechnungen erstellen und prüfen",
    "language of the messages (default: system language)":
        "Sprache der Meldungen (Standard: Systemsprache)",
    "convert an invoice (JSON) into a ZUGFeRD PDF": "Rechnung (JSON) in ZUGFeRD-PDF umwandeln",
    "also save the XML separately": "XML zusätzlich separat speichern",
    "skip the Schematron validation": "Schematron-Prüfung überspringen",
    "logo file (PNG, JPEG, …) for the letterhead": "Logo-Datei (PNG, JPEG, …) für den Briefkopf",
    "position of the logo (default: from the JSON or right)":
        "Position des Logos (Standard: aus JSON bzw. rechts)",
    "width of the logo in mm (15–80)": "Breite des Logos in mm (15–80)",
    "apply the parts of this template before building":
        "Bausteine dieser Vorlage vor dem Erzeugen übernehmen",
    "invoice language of the PDF (default: from the JSON)":
        "Rechnungssprache der PDF (Standard: aus JSON)",
    "validate a JSON invoice or a ZUGFeRD PDF": "JSON-Rechnung oder ZUGFeRD-PDF prüfen",
    "print a sample invoice as JSON": "Beispielrechnung als JSON ausgeben",
    "template directory (default: user directory or {env})":
        "Vorlagenordner (Standard: Benutzerordner bzw. {env})",
    "manage invoice templates": "Rechnungsvorlagen verwalten",
    "list all templates": "alle Vorlagen anzeigen",
    "show the content of a template": "Inhalt einer Vorlage anzeigen",
    "create a template from an invoice (JSON)": "Vorlage aus einer Rechnung (JSON) erstellen",
    "parts, comma-separated: {parts} (default: {default})":
        "Bausteine, kommagetrennt: {parts} (Standard: {default})",
    "use as default template for new invoices":
        "als Standardvorlage für neue Rechnungen festlegen",
    "replace an existing template": "vorhandene Vorlage ersetzen",
    "create a new invoice (JSON) from a template":
        "neue Rechnung (JSON) aus einer Vorlage erzeugen",
    "existing invoice as basis (otherwise a new invoice)":
        "bestehende Rechnung als Grundlage (sonst neue Rechnung)",
    "invoice number of the new invoice": "Rechnungsnummer der neuen Rechnung",
    "show or set the default template": "Standardvorlage anzeigen oder festlegen",
    "no default template": "keine Standardvorlage",
    "delete a template": "Vorlage löschen",
    "export a template to a file": "Vorlage als Datei exportieren",
    "import a template file": "Vorlagendatei importieren",
    "No templates in {dir}": "Keine Vorlagen in {dir}",
    "Name": "Name",
    "Parts": "Bausteine",
    "Payment period": "Zahlungsziel",
    "{n} days": "{n} Tage",
    "Modified": "Geändert",
    "Default": "Standard",
    "yes": "ja",
    "no": "nein",
    "Unknown parts: {parts} (allowed: {allowed})":
        "Unbekannte Bausteine: {parts} (erlaubt: {allowed})",
    "Template saved: {name} ({path})": "Vorlage gespeichert: {name} ({path})",
    "Invoice from template “{name}” saved: {path}":
        "Rechnung aus Vorlage „{name}“ gespeichert: {path}",
    "No default template is set any more.": "Keine Standardvorlage mehr festgelegt.",
    "Default template: {name}": "Standardvorlage: {name}",
    "No default template is set.": "Keine Standardvorlage festgelegt.",
    "Template deleted: {name}": "Vorlage gelöscht: {name}",
    "Template exported: {path}": "Vorlage exportiert: {path}",
    "Template imported: {name}": "Vorlage importiert: {name}",
    "Template: {error}": "Vorlage: {error}",
    "Unknown sample {index} (0–{last}).": "Unbekanntes Beispiel {index} (0–{last}).",
    "Sample saved: {path}": "Beispiel gespeichert: {path}",
    "File not found: {path}": "Datei nicht gefunden: {path}",
    "The file could not be read: {error}": "Datei konnte nicht gelesen werden: {error}",
    "build expects a JSON invoice.": "build erwartet eine JSON-Rechnung.",
    "Logo: {error}": "Logo: {error}",
    "ZUGFeRD PDF created: {path} ({xml})": "ZUGFeRD-PDF erstellt: {path} ({xml})",
    # ------------------------------------------------------------------ GUI: widgets
    "specify": "angeben",
    "Company / name *": "Firma / Name *",
    "e.g. Muster GmbH": "z. B. Muster GmbH",
    "Contact person": "Ansprechpartner",
    "First and last name": "Vor- und Nachname",
    "Street, no. *": "Straße, Nr. *",
    "Street, no.": "Straße, Nr.",
    "Address line 2": "Adresszusatz",
    "Postcode": "PLZ",
    "City": "Ort",
    "Postcode, city *": "PLZ, Ort *",
    "Country *": "Land *",
    "Country": "Land",
    "VAT ID": "USt-IdNr. / UID",
    "e.g. DE123456789 / ATU12345678": "z. B. DE123456789 / ATU12345678",
    "Tax number": "Steuernummer",
    "e.g. 30/123/45678": "z. B. 30/123/45678",
    "BT-32 – alternative to the VAT ID (Germany)": "BT-32 – alternativ zur USt-IdNr. (Deutschland)",
    "Register number": "Registernummer",
    "e.g. HRB 12345 B / FN 123456 a": "z. B. HRB 12345 B / FN 123456 a",
    "Supplier no.": "Lieferantennr.",
    "BT-29 / BT-46 – identifier of the party": "BT-29 / BT-46 – Kennung der Partei",
    "E-mail (XRechnung *)": "E-Mail (XRechnung *)",
    "invoice@company.example": "rechnung@firma.de",
    "Electronic address BT-34 / BT-49": "Elektronische Adresse BT-34 / BT-49",
    "Phone (XRechnung *)": "Telefon (XRechnung *)",
    "Different delivery address": "Abweichende Lieferanschrift",
    "BG-13 – only needed if goods are delivered to another address":
        "BG-13 – nur nötig, wenn an eine andere Anschrift geliefert wird",
    "Bank account": "Bankverbindung",
    "Account holder": "Kontoinhaber",
    "Bank": "Bank",
    "Logo on the invoice": "Logo auf der Rechnung",
    "Choose logo…": "Logo wählen…",
    "Choose logo": "Logo wählen",
    "Remove": "Entfernen",
    "top {side}": "oben {side}",
    "Position": "Position",
    "Requested width. The height follows from the aspect ratio and is limited (left 26 mm, "
    "right 16 mm).":
        "Gewünschte Breite. Die Höhe ergibt sich aus dem Seitenverhältnis und ist begrenzt "
        "(links 26 mm, rechts 16 mm).",
    "Width": "Breite",
    "Logo": "Logo",
    "No logo": "Kein Logo",
    "PNG, JPEG, GIF, BMP, WebP or TIFF. Transparency and colours are converted to PDF/A "
    "automatically.":
        "PNG, JPEG, GIF, BMP, WebP oder TIFF. Transparenz und Farben werden automatisch "
        "PDF/A-tauglich umgewandelt.",
    "Invalid logo": "Logo ungültig",
    "Blue": "Blau",
    "Petrol": "Petrol",
    "Green": "Grün",
    "Red": "Rot",
    "Orange": "Orange",
    "Violet": "Violett",
    "Anthracite": "Anthrazit",
    "Accent colour (title, table header, lines, company name)":
        "Akzentfarbe (Titel, Tabellenkopf, Linien, Firmenname)",
    "Choose colour…": "Farbe auswählen…",
    "Texts on the invoice (visual part only, not in the XML)":
        "Texte auf der Rechnung (nur Sichtteil, nicht im XML)",
    "e.g. Dear Sir or Madam,\nfor our services we charge you as follows:":
        "z. B. Sehr geehrte Damen und Herren,\nfür unsere Leistungen berechnen wir Ihnen:",
    "Introduction": "Einleitung",
    "e.g. Kind regards\n{contact}": "z. B. Mit freundlichen Grüßen\n{contact}",
    "Closing text": "Schlusstext",
    "Additional footer line": "Zusätzliche Fußzeile",
    "Reset design": "Gestaltung zurücksetzen",
    "Choose accent colour": "Akzentfarbe wählen",
    "Colour in the format #RRGGBB, e.g. #214D87": "Farbwert im Format #RRGGBB, z. B. #214D87",
    # ------------------------------------------------------------------ GUI: line table
    "Name *": "Bezeichnung *",
    "Item no.": "Art.-Nr.",
    "Net price": "Preis netto",
    "VAT category": "USt-Kategorie",
    "VAT %": "USt %",
    "Type": "Art",
    "Reason *": "Grund *",
    "Not a valid number": "Keine gültige Zahl",
    "Allowances and charges on document level": "Nachlässe und Zuschläge auf Belegebene",
    "＋ Allowance": "＋ Nachlass",
    "e.g. discount or loyalty bonus": "z. B. Rabatt oder Treuebonus",
    "＋ Charge": "＋ Zuschlag",
    "e.g. shipping, packaging or a minimum order surcharge":
        "z. B. Versand, Verpackung oder Mindermengenzuschlag",
    "Allowance/charge {n}: “{text}” is not a valid number ({column}).":
        "Nachlass/Zuschlag {n}: „{text}“ ist keine gültige Zahl ({column}).",
    "＋ Line": "＋ Position",
    "Per": "je",
    "Base quantity (BT-149): the net price applies to this quantity, e.g. 100 for a price "
    "per 100 percent":
        "Basismenge (BT-149): Der Nettopreis gilt für diese Menge, z. B. 100 bei einem Preis "
        "je 100 Prozent",
    "Base quantity: {quantity}": "Basismenge: {quantity}",
    "percent": "Prozent",
    "Prepayment invoice": "Anzahlungsrechnung",
    "XRechnung does not allow the type \u201cPrepayment invoice\u201d (386) – use "
    "\u201cPartial invoice\u201d (326).":
        "XRechnung erlaubt die Art \u201eAnzahlungsrechnung\u201c (386) nicht – bitte "
        "\u201eTeilrechnung\u201c (326) verwenden.",
    "Prepayments deducted (final invoice)": "Abgezogene Anzahlungen (Schlussrechnung)",
    "List the prepayment invoices of this order. Their net amount and VAT are deducted and "
    "listed on the invoice; the XML references them.":
        "Anzahlungs- bzw. Abschlagsrechnungen zu diesem Auftrag eintragen. Netto und USt "
        "werden abgezogen und auf der Rechnung aufgeführt; das XML verweist auf sie.",
    "Invoice no. *": "Rechnungs-Nr. *",
    "Invoice no.": "Rechnungs-Nr.",
    "Payment date": "Zahlungsdatum",
    "Paid on": "Bezahlt am",
    "Gross": "Brutto",
    "Net": "Netto",
    "＋ Prepayment": "＋ Anzahlung",
    "Prepayment {n}": "Anzahlung {n}",
    "Prepayment {n}: \u201c{text}\u201d is not a valid number ({column}).":
        "Anzahlung {n}: \u201e{text}\u201c ist keine gültige Zahl ({column}).",
    "Prepayments (net)": "Anzahlungen (netto)",
    "Prepayments ({label})": "Anzahlungen ({label})",
    "Prepayments made": "Geleistete Anzahlungen",
    "Prepayments made (deducted):": "Geleistete Anzahlungen (abgezogen):",
    "{reference}: net {net}, VAT {rate} {tax}, gross {gross}":
        "{reference}: netto {net}, USt {rate} {tax}, brutto {gross}",
    "Total: net {net}, VAT {tax}, gross {gross}":
        "Summe: netto {net}, USt {tax}, brutto {gross}",
    "{where}: the base quantity of the price must be greater than 0.":
        "{where}: Die Basismenge des Preises muss größer als 0 sein.",
    "{where}: the invoice number is missing.": "{where}: Die Rechnungsnummer fehlt.",
    "{where}: the net amount must be greater than 0.":
        "{where}: Der Nettobetrag muss größer als 0 sein.",
    "{where}: the prepayment invoice is dated after this invoice.":
        "{where}: Die Anzahlungsrechnung ist jünger als diese Rechnung.",
    "Prepayments are usually deducted in a final invoice (type \u201cInvoice\u201d).":
        "Anzahlungen werden üblicherweise in der Schlussrechnung (Art \u201eRechnung\u201c) "
        "abgezogen.",
    "Allowance/charge": "Nachlass/Zuschlag",
    "Default VAT rate for new lines:": "Standard-Steuersatz für neue Positionen:",
    "Used for new lines, allowances and charges with VAT category S. Saved with the invoice "
    "and in templates.":
        "Gilt für neue Positionen, Nachlässe und Zuschläge mit USt-Kategorie S. Wird mit der "
        "Rechnung und in Vorlagen gespeichert.",
    "Apply to all lines and prepayments": "Auf alle Positionen und Anzahlungen anwenden",
    "Set the VAT rate of all lines, allowances, charges and prepayments with category S to "
    "the default rate":
        "Steuersatz aller Positionen, Nachlässe, Zuschläge und Anzahlungen mit Kategorie S auf "
        "den Standard-Steuersatz setzen",
    "Allowances (e.g. discount) and charges of this line":
        "Nachlässe (z. B. Rabatt) und Zuschläge dieser Position",
    "{n} entries": "{n} Einträge",
    "Allowances and charges of the line": "Nachlässe und Zuschläge der Position",
    "{name} – quantity × price: {amount}. Enter a percentage or a fixed amount.":
        "{name} – Menge × Preis: {amount}. Prozentsatz oder festen Betrag eingeben.",
    "Line": "Position",
    "Percent": "Prozent",
    "Discount": "Rabatt",
    "Row {n}: \u201c{text}\u201d is not a valid number ({column}).":
        "Zeile {n}: \u201e{text}\u201c ist keine gültige Zahl ({column}).",
    "Duplicate": "Duplizieren",
    "Exemption reasons (shown on the invoice)": "Befreiungsgründe (erscheinen auf der Rechnung)",
    "Totals": "Summen",
    "Line {n}: “{text}” is not a valid number ({column}).":
        "Position {n}: „{text}“ ist keine gültige Zahl ({column}).",
    "Input incomplete": "Eingaben unvollständig",
    "Allowances": "Nachlässe",
    "Charges": "Zuschläge",
    "of which {category} (no VAT)": "davon {category} (ohne USt)",
    # ------------------------------------------------------------------ GUI: main window
    "E-invoices according to ZUGFeRD 2.5 · Factur-X 1.09 · XRechnung 3.0":
        "E-Rechnungen nach ZUGFeRD 2.5 · Factur-X 1.09 · XRechnung 3.0",
    "Seller (your company)": "Rechnungssteller (Ihre Firma)",
    "Templates": "Vorlagen",
    "Save seller, logo, payment terms and design as a template – the default template "
    "pre-fills every new invoice.":
        "Absender, Logo, Zahlungsbedingungen und Gestaltung als Vorlage speichern – die "
        "Standardvorlage füllt jede neue Rechnung vor.",
    "Save as template…": "Als Vorlage speichern…",
    "Manage templates…": "Vorlagen verwalten…",
    "1 · Seller": "1 · Rechnungssteller",
    "Buyer": "Rechnungsempfänger",
    "References": "Referenzen",
    "e.g. 04011000-12345-34": "z. B. 04011000-12345-34",
    "BT-10 – the Leitweg-ID for German public authorities":
        "BT-10 – bei Behörden in Deutschland die Leitweg-ID",
    "Buyer reference / Leitweg-ID": "Käuferreferenz / Leitweg-ID",
    "Purchase order no.": "Bestellnummer",
    "Contract no.": "Vertragsnummer",
    "SEPA direct debit mandate": "SEPA-Lastschriftmandat",
    "BT-89 – unique mandate reference": "BT-89 – eindeutige Mandatsreferenz",
    "Mandate reference": "Mandatsreferenz",
    "IBAN of the buyer": "IBAN des Kunden",
    "BT-91 – account to be debited": "BT-91 – zu belastendes Konto",
    "Buyer's IBAN": "IBAN des Kunden",
    "2 · Buyer": "2 · Empfänger",
    "ZUGFeRD profile": "ZUGFeRD-Profil",
    "Invoice type": "Rechnungsart",
    "Language of the PDF and of the default texts": "Sprache der PDF und der Standardtexte",
    "Invoice language": "Rechnungssprache",
    "sequential number, e.g. RE-2026-0001": "fortlaufende Nummer, z. B. RE-2026-0001",
    "Invoice number *": "Rechnungsnummer *",
    "Invoice date *": "Rechnungsdatum *",
    "not specified": "keine Angabe",
    "Supply": "Leistung",
    "to": "bis",
    "BT-25 – for credit notes and corrections": "BT-25 – bei Gutschrift/Korrektur",
    "Refers to invoice no.": "Bezug auf Rechnung Nr.",
    "dated": "vom",
    "Date of that invoice": "Datum der Bezugsrechnung",
    "Free text, e.g. thanks or project reference (BT-22)":
        "Freitext, z. B. Dank oder Projektbezug (BT-22)",
    "Remark": "Bemerkung",
    "Payment": "Zahlung",
    "due on": "fällig am",
    " days": " Tage",
    "Set due date": "Fälligkeit setzen",
    "Due date = invoice date + payment period": "Fälligkeit = Rechnungsdatum + Zahlungsziel",
    "e.g. Payable within 14 days without deduction.":
        "z. B. Zahlbar innerhalb von 14 Tagen ohne Abzug.",
    "Payment terms": "Zahlungsbedingungen",
    "% within": "% innerhalb von",
    "Early payment discount (Skonto); written to BT-20 in the structured XRechnung syntax "
    "#SKONTO#":
        "Skonto; wird in BT-20 in der strukturierten XRechnung-Syntax #SKONTO# angegeben",
    "Early payment discount": "Skonto",
    "Payment means": "Zahlungsart",
    "e.g. DE98ZZZ09999999999": "z. B. DE98ZZZ09999999999",
    "BT-90 – SEPA creditor identifier of the seller":
        "BT-90 – Gläubiger-Identifikationsnummer des Rechnungsstellers",
    "Creditor ID": "Gläubiger-ID",
    "Remittance information (empty = invoice number)":
        "Verwendungszweck (leer = Rechnungsnummer)",
    "Payment reference": "Verwendungszweck",
    "BT-113 – amounts already paid (advance payments)":
        "BT-113 – bereits gezahlte Beträge (Anzahlungen)",
    "Currency": "Währung",
    "3 · Invoice": "3 · Rechnung",
    "4 · Lines": "4 · Positionen",
    "PDF preview": "PDF-Vorschau",
    "Save design as template…": "Gestaltung als Vorlage speichern…",
    "5 · Design": "5 · Gestaltung",
    "Not checked yet – “Check” (F5) validates the invoice against EN 16931 and "
    "ZUGFeRD.":
        "Noch nicht geprüft – „Prüfen“ (F5) startet die Prüfung nach EN 16931 und "
        "ZUGFeRD.",
    "Level": "Stufe",
    "Rule": "Regel",
    "Message": "Meldung",
    "Source": "Quelle",
    "Double-click a message to jump to the affected field.":
        "Doppelklick auf eine Meldung springt zum betroffenen Feld.",
    "Check": "Prüfen",
    "Show XML…": "XML anzeigen…",
    "Export XML…": "XML exportieren…",
    "Check existing ZUGFeRD PDF…": "Vorhandene ZUGFeRD-PDF prüfen…",
    "Create ZUGFeRD PDF…": "ZUGFeRD-PDF erstellen…",
    "6 · Check && export": "6 · Prüfen && Export",
    "&File": "&Datei",
    "New invoice": "Neue Rechnung",
    "New invoice from template…": "Neue Rechnung aus Vorlage…",
    "Open…": "Öffnen…",
    "Save": "Speichern",
    "Save as…": "Speichern unter…",
    "Load sample invoice": "Beispielrechnung laden",
    "Quit": "Beenden",
    "&Templates": "&Vorlagen",
    "Save current invoice as template…": "Aktuelle Rechnung als Vorlage speichern…",
    "Save seller && design as template…": "Absender && Gestaltung als Vorlage speichern…",
    "&Settings": "&Einstellungen",
    "User interface language": "Sprache der Oberfläche",
    "&Help": "&Hilfe",
    "About AutoFERD": "Über AutoFERD",
    "Actions": "Aktionen",
    "From template": "Aus Vorlage",
    "New invoice from template (Ctrl+Shift+N)": "Neue Rechnung aus Vorlage (Strg+Umschalt+N)",
    "“{field}” is not a valid number.": "„{field}“ ist keine gültige Zahl.",
    "Leitweg-ID *": "Leitweg-ID *",
    "Input incomplete (check the numbers marked in red)":
        "Eingaben unvollständig (rot markierte Zahlen prüfen)",
    "(no number)": "(ohne Nummer)",
    "Profile {profile}": "Profil {profile}",
    "Net {net}   ·   VAT {vat}   ·   Gross {gross}": "Netto {net}   ·   USt {vat}   ·   "
                                                     "Brutto {gross}",
    "The current invoice has been changed. Save the changes?":
        "Die aktuelle Rechnung wurde geändert. Änderungen speichern?",
    "Sample “{name}” loaded (fictitious data).":
        "Beispiel „{name}“ geladen (fiktive Daten).",
    "Open invoice": "Rechnung öffnen",
    "AutoFERD invoice (*.json)": "AutoFERD-Rechnung (*.json)",
    "The file could not be read:": "Datei konnte nicht gelesen werden:",
    "Saved: {path}": "Gespeichert: {path}",
    "invoice": "rechnung",
    "Save invoice": "Rechnung speichern",
    "Template “{name}” saved.": "Vorlage „{name}“ gespeichert.",
    "New invoice from template “{name}”.":
        "Neue Rechnung aus Vorlage „{name}“.",
    "Template “{name}” applied: {parts}.":
        "Vorlage „{name}“ übernommen: {parts}.",
    "✖ {errors} error(s), {warnings} warning(s) – please correct.":
        "✖ {errors} Fehler, {warnings} Warnung(en) – bitte korrigieren.",
    "✔ No errors – ZUGFeRD compliant": "✔ Keine Fehler – ZUGFeRD-konform",
    "(without Schematron)": "(ohne Schematron)",
    "profile {profile}": "Profil {profile}",
    "{n} note(s)": "{n} Hinweis(e)",
    "The preview could not be created:": "Vorschau konnte nicht erstellt werden:",
    "Preview (not validated for sending): {path}": "Vorschau (nicht zum Versand geprüft): {path}",
    "The invoice still contains errors. Please correct the marked items and try again.":
        "Die Rechnung enthält noch Fehler. Bitte die markierten Punkte korrigieren und erneut "
        "erstellen.",
    "Save ZUGFeRD PDF": "ZUGFeRD-PDF speichern",
    "PDF files (*.pdf)": "PDF-Dateien (*.pdf)",
    "The PDF could not be created:": "PDF konnte nicht erstellt werden:",
    "ZUGFeRD PDF created:\n{path}\n\nProfile: {profile} · embedded: {xml}":
        "ZUGFeRD-PDF erstellt:\n{path}\n\nProfil: {profile} · eingebettet: {xml}",
    "Open PDF": "PDF öffnen",
    "Please enter invoice lines first.": "Bitte zuerst Positionen erfassen.",
    "{name} – preview": "{name} – Vorschau",
    "Export XML": "XML exportieren",
    "XML files (*.xml)": "XML-Dateien (*.xml)",
    "XML saved: {path}": "XML gespeichert: {path}",
    "Check ZUGFeRD PDF": "ZUGFeRD-PDF prüfen",
    "{name}: XML, XMP, XSD and Schematron without findings.":
        "{name}: XML, XMP, XSD und Schematron ohne Befund.",
    "The user interface language will change the next time AutoFERD is started.":
        "Die Sprache der Oberfläche ändert sich beim nächsten Start von AutoFERD.",
    "About {app}": "Über {app}",
    "Creates e-invoices according to ZUGFeRD 2.5 / Factur-X 1.09 (PDF/A-3 with embedded XML, "
    "UN/CEFACT CII).<br>Profiles: EN 16931 and XRECHNUNG 3.0.<br><br>Validation: mandatory "
    "fields (DE/AT), XSD and EN 16931 Schematron.<br><br>Open source under the MIT licence – "
    "{url}<br><br>Note: no tax or legal advice.":
        "Erstellt E-Rechnungen nach ZUGFeRD 2.5 / Factur-X 1.09 (PDF/A-3 mit eingebettetem "
        "XML, UN/CEFACT CII).<br>Profile: EN 16931 und XRECHNUNG 3.0.<br><br>Prüfung: "
        "Pflichtangaben (DE/AT), XSD und EN-16931-Schematron.<br><br>Open Source unter der "
        "MIT-Lizenz – {url}<br><br>Hinweis: Keine Steuer- oder Rechtsberatung.",
    # ------------------------------------------------------------------ GUI: template dialogs
    "Save as template": "Als Vorlage speichern",
    "e.g. maintenance contract Beispiel Handel": "z. B. Wartungsvertrag Beispiel Handel",
    "optional, e.g. monthly billing": "optional, z. B. monatliche Abrechnung",
    "What should the template contain?": "Was soll die Vorlage enthalten?",
    "Invoice number and dates are never copied. The payment period is stored in days and "
    "recalculated for every new invoice.":
        "Rechnungsnummer und Datum werden nie übernommen. Das Zahlungsziel wird in Tagen "
        "gespeichert und bei jeder neuen Rechnung neu berechnet.",
    "Use as default for new invoices": "Für neue Rechnungen als Standard verwenden",
    "Template": "Vorlage",
    "The template “{name}” already exists. Replace it?":
        "Die Vorlage „{name}“ gibt es bereits. Ersetzen?",
    "The template could not be saved:": "Vorlage konnte nicht gespeichert werden:",
    "Content": "Inhalt",
    "No templates yet. Fill in an invoice and create one with <b>Templates → Save current "
    "invoice as template…</b>":
        "Noch keine Vorlagen vorhanden. Eine Rechnung ausfüllen und über <b>Vorlagen → "
        "Aktuelle Rechnung als Vorlage speichern…</b> anlegen.",
    "New invoice from it": "Neue Rechnung daraus",
    "Apply to current invoice": "Auf aktuelle Rechnung anwenden",
    "Set as default": "Als Standard festlegen",
    "Remove default": "Standard aufheben",
    "Rename…": "Umbenennen…",
    "Delete…": "Löschen…",
    "Import…": "Importieren…",
    "Export…": "Exportieren…",
    "Open folder": "Ordner öffnen",
    "Close": "Schließen",
    "(default for new invoices)": "(Standard für neue Rechnungen)",
    "Contains: {parts}": "Enthält: {parts}",
    "Rename template": "Vorlage umbenennen",
    "New name:": "Neuer Name:",
    "Delete template": "Vorlage löschen",
    "Really delete the template “{name}”?":
        "Vorlage „{name}“ wirklich löschen?",
    "Import template": "Vorlage importieren",
    "Replace the existing template?": "Vorhandene Vorlage ersetzen?",
    "Export template": "Vorlage exportieren",
    "AutoFERD template (*.template.json *.vorlage.json *.json)":
        "AutoFERD-Vorlage (*.template.json *.vorlage.json *.json)",
    # company law details (section 35a GmbHG, section 14 UGB)
    "Management: {names}": "Geschäftsführung: {names}",
    "Board: {names}": "Vorstand: {names}",
    "Chair of the supervisory board: {name}": "Aufsichtsratsvorsitz: {name}",
    "Register court: {court}": "Registergericht: {court}",
    "Company register court: {court}": "Firmenbuchgericht: {court}",
    "The managing directors (for an AG: the board members) are missing. Company law requires "
    "them on invoices (section 35a GmbHG, section 80 AktG).":
        "Die Geschäftsführer (bei einer AG: die Vorstandsmitglieder) fehlen. Das "
        "Gesellschaftsrecht verlangt sie auf Rechnungen (§ 35a GmbHG, § 80 AktG).",
    "Register court and register number (e.g. HRB) are required on invoices of registered "
    "companies (section 35a GmbHG, section 37a HGB).":
        "Registergericht und Registernummer (z. B. HRB) sind auf Rechnungen eingetragener "
        "Unternehmen Pflicht (§ 35a GmbHG, § 37a HGB).",
    "Austria: company register court and company register number (FN) are required on "
    "invoices (section 14 UGB).":
        "Österreich: Firmenbuchgericht und Firmenbuchnummer (FN) sind auf Rechnungen Pflicht "
        "(§ 14 UGB).",
    "The additional footer line seems to name the managing directors. Enter them in the "
    "Seller tab instead: then they are also written to the XML (BT-33).":
        "Die zusätzliche Fußzeile scheint die Geschäftsführer zu nennen. Tragen Sie sie "
        "stattdessen im Reiter Rechnungssteller ein: dann stehen sie auch im XML (BT-33).",
    "The additional footer line seems to contain the register details. Enter register court "
    "and register number in the Seller tab instead: then they are also written to the XML "
    "(BT-33).":
        "Die zusätzliche Fußzeile scheint die Registerangaben zu enthalten. Tragen Sie "
        "Registergericht und Registernummer stattdessen im Reiter Rechnungssteller ein: dann "
        "stehen sie auch im XML (BT-33).",
    "The additional footer line repeats company details from the Seller tab, so they are "
    "printed twice. Remove them from the footer line.":
        "Die zusätzliche Fußzeile wiederholt Firmenangaben aus dem Reiter Rechnungssteller, sie "
        "stehen also doppelt auf der Rechnung. Entfernen Sie sie aus der Fußzeile.",
    "Register court": "Registergericht",
    "Managing directors / board": "Geschäftsführer / Vorstand",
    "Chair of the supervisory board": "Aufsichtsratsvorsitz",
    "Required on invoices of companies (section 35a GmbHG, section 80 AktG, section 14 UGB). "
    "Printed on the invoice and written to BT-33.":
        "Auf Rechnungen von Gesellschaften Pflicht (§ 35a GmbHG, § 80 AktG, § 14 UGB). Wird "
        "auf die Rechnung gedruckt und in BT-33 geschrieben.",
    "e.g. Amtsgericht Berlin-Charlottenburg / Handelsgericht Wien":
        "z. B. Amtsgericht Berlin-Charlottenburg / Handelsgericht Wien",
    "e.g. Erika Mustermann, Max Beispiel": "z. B. Erika Mustermann, Max Beispiel",
    "only if there is a supervisory board": "nur wenn es einen Aufsichtsrat gibt",
    "Print the company details (management, register court) as a block at the top instead "
    "of in the footer":
        "Firmenangaben (Geschäftsführung, Registergericht) als Block oben statt in der "
        "Fußzeile drucken",
    "The details are entered in the Seller tab.":
        "Die Angaben werden im Reiter „Rechnungssteller“ eingetragen.",
    "e.g. Our general terms and conditions apply.":
        "z. B. Es gelten unsere Allgemeinen Geschäftsbedingungen.",
}

CATALOG = GERMAN
