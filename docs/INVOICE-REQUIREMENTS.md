# What an invoice needs – and what AutoFERD covers

A field-by-field check of the requirements for invoices in Germany and Austria (VAT law,
EN 16931, ZUGFeRD/XRechnung, common business practice) against AutoFERD 0.1. The legal
background is in [RESEARCH.md](RESEARCH.md). This is not legal or tax advice.

Legend: ✅ supported · 🟡 partly / manual · ❌ not yet (see [ROADMAP.md](ROADMAP.md))

## 1. Mandatory content under VAT law

| Requirement | DE (section 14(4) UStG) | AT (section 11 UStG 1994) | EN 16931 | AutoFERD |
|---|---|---|---|---|
| name and address of supplier and recipient | ✅ | ✅ (above EUR 400) | BG-4/5, BG-7/8 | ✅ incl. checks for street, postcode, city, country |
| tax number or VAT ID of the supplier | ✅ | UID above EUR 400 | BT-31/32 | ✅ rule `BR-S-02`, `AT-11-i` |
| VAT ID of the recipient | reverse charge, intra-community | additionally above EUR 10,000 | BT-48 | ✅ rules `BR-AE-02`, `BR-IC-02`, `AT-11-j` |
| date of issue | ✅ | ✅ | BT-2 | ✅ |
| sequential, unique invoice number | ✅ | ✅ | BT-1 | 🟡 next number is suggested from the last exported one; no central register yet |
| quantity and type of goods / services | ✅ | ✅ | BG-25 | ✅ lines with UN/ECE units |
| date or period of the supply | ✅ | ✅ | BT-72 / BG-14 | ✅ delivery date or service period (warning if missing) |
| consideration broken down by rate / exemption | ✅ | ✅ | BG-23 | ✅ computed per category and rate |
| agreed reductions (discounts, early payment discount) | ✅ | ✅ | BG-20, BT-20 | ✅ document-level allowances; early payment discount (Skonto) in the structured `#SKONTO#` syntax |
| VAT rate and amount, or a note on the exemption | ✅ | ✅ | BT-117/119, BT-120/121 | ✅ VAT shown only for S/Z; exemption notes with VATEX codes |
| small business note (section 19 UStG / section 6(1) no. 27 UStG 1994) | ✅ note on the **exemption** since 2025 | ✅ | BT-120 | ✅ default text per seller country, editable |
| reverse charge note | "Steuerschuldnerschaft des Leistungsempfängers" | "Übergang der Steuerschuld" | BT-120 | ✅ default text per seller country |
| "Gutschrift" for self-billing | ✅ | ✅ | BT-3 = 389 | ❌ self-billing (type 389) not offered; credit note 381 is |
| retention note for private recipients (section 14b UStG, construction services) | special cases | – | BT-22 | 🟡 via the free-text note |
| small-amount invoice (DE ≤ EUR 250, AT ≤ EUR 400) | simplified | simplified | – | ✅ a full invoice is always created (allowed) |
| company law details on business letters: managing directors / board, register court and number, supervisory board chair (DE: section 35a GmbHG, section 80 AktG, section 37a/125a HGB; AT: section 14 UGB) | company law | company law | BT-33, BT-30 | ✅ printed in the footer or at the top, BT-33 in the XML; warnings `AF-95`, `AF-96`, `AF-97` (details still in the free footer line) |

## 2. EN 16931 / ZUGFeRD / XRechnung

| Requirement | AutoFERD |
|---|---|
| CII D16B, guideline ID EN 16931 / XRechnung 3.0 | ✅ |
| PDF/A-3b, `factur-x.xml` / `xrechnung.xml`, XMP extension schema, `AFRelationship` | ✅ checked with veraPDF in CI |
| XSD + EN 16931 Schematron + XRechnung (KoSIT) rules | ✅ XSD and Schematron built in, KoSIT via Mustang in CI |
| Leitweg-ID (BT-10), seller contact (BR-DE-5/6/7), buyer e-mail (BT-49) | ✅ |
| payment means: SEPA credit transfer (58), credit transfer (30), cash, card | ✅ |
| SEPA direct debit (59) with mandate reference (BT-89), creditor ID (BT-90), debtor IBAN (BT-91) | ✅ incl. check digit validation |
| document-level allowances and charges (BG-20/21) | ✅ |
| line-level allowances and charges (BG-27/28) | ✅ percentage or amount, with reason |
| gross price and price discount (BT-147/148) | ❌ |
| deliver-to address (BG-13) | ✅ |
| preceding invoice reference (BT-25/26) for credit notes and corrections | ✅ |
| prepaid amount (BT-113) | ✅ |
| final invoice with prepayment invoices (BG-3 repeated, BT-113, deducted VAT per section 14(5) UStG) | ✅ listed on the PDF and as invoice note in the XML |
| price base quantity (BT-149/150), unit percent (P1) | ✅ |
| invoice note (BT-22), purchase order (BT-13), contract (BT-12) | ✅ |
| item identifiers: seller's item number (BT-155) | ✅; buyer's item number, standard ID (GTIN), item attributes ❌ |
| invoice period per line (BG-26), object identifier (BT-18), project reference (BT-11) | ❌ |
| supporting documents / attachments (BG-24) | ❌ |
| payee different from seller (BG-10), tax representative (BG-11) | ❌ |
| currencies other than EUR (BT-6 / BT-111) | ❌ (warning) |
| rounding amount (BT-114) | ❌ |
| profiles BASIC / EXTENDED, sub-lines (ZUGFeRD 2.4+) | ❌ |
| ZUGFeRD 3.0 / EN 16931-1:2026 / XRechnung 4.0 | ❌ planned for 2027, once published |

## 3. Business practice

| Need | AutoFERD |
|---|---|
| invoice language for foreign customers | ✅ German and English (PDF texts, default notes); free texts are entered by the user |
| user interface in English and German | ✅ (Settings menu, `AUTOFERD_LANG`) |
| logo and corporate design, placeholders in texts | ✅ |
| templates for recurring invoices, default template | ✅ incl. import/export |
| early payment discount (Skonto) | ✅ shown on the PDF with amount, structured in BT-20 |
| customer and product master data | 🟡 via templates (buyer / lines parts); no database |
| invoice register, gap-free numbering across devices | ❌ |
| GoBD-compliant archive (unalterable, 8/7 years) | ❌ – use your DMS / accounting software for archiving |
| sending by e-mail / Peppol | ❌ – AutoFERD creates the file; send it with your mail program or a Peppol access point |
| import and display of received e-invoices (ZUGFeRD, XRechnung UBL/CII) | 🟡 existing ZUGFeRD PDFs can be validated; a viewer for received invoices is planned |
| export as XRechnung UBL / Peppol BIS / ebInterface (Austrian federal government) | ❌ planned |
| VIES check of VAT IDs | ❌ format and Austrian/German patterns are checked offline |
| dunning, payment tracking, recurring scheduling | ❌ out of scope for now |
| GiroCode (EPC QR code) for credit transfers | ❌ planned – it would make paying easier for recipients |

## 4. Implemented in this release from this analysis

- invoice language per invoice (German / English) and English user interface
- document-level allowances and charges (BG-20 / BG-21) with VAT breakdown per rate
- line-level allowances and charges (BG-27 / BG-28)
- a default VAT rate for new lines (e.g. 7 %), saved in templates
- SEPA direct debit (BT-89 / BT-90 / BT-91) with creditor ID and IBAN validation
- early payment discount (Skonto) in the structured XRechnung syntax `#SKONTO#TAGE=…#PROZENT=…#`
- deliver-to address (BG-13)
- company law details of the seller (managing directors, register court, supervisory board chair) in BT-33
- updated small business note (tax exemption wording required since 2025)
- Austrian small businesses without UID: warning instead of an error

All new features are part of the compliance catalogue (`tests/variants.py`, 42 variants)
and pass Mustang (veraPDF + KoSIT) with 0 errors and 0 warnings.
