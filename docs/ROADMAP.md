# Roadmap

Ideas and planned work, roughly by priority. Contributions are welcome – see
[CONTRIBUTING.md](../CONTRIBUTING.md). The requirement analysis behind this list is in
[INVOICE-REQUIREMENTS.md](INVOICE-REQUIREMENTS.md).

## Done

- pre-release – ZUGFeRD 2.5 EN 16931 / XRECHNUNG, PDF/A-3b, GUI, CLI, validation (XSD, Schematron,
  own rules DE/AT), logo, templates, design, Windows/Linux executables, Mustang in CI
- 0.1 (first public release) – English code base and user interface, German translation, invoice language DE/EN,
  allowances and charges on document and line level, default VAT rate, SEPA direct debit,
  early payment discount (Skonto), delivery address, GiroCode, security hardening,
  open-source release (MIT)

## Next

- **Export formats:** XRechnung UBL / Peppol BIS Billing 3.0 and ebInterface 6.1/7.0
  (Austrian federal government, e-rechnung.gv.at)
- **Viewer for received e-invoices:** open ZUGFeRD PDFs and XRechnung XML (CII and UBL),
  show them readably and validate them
- gross price and price discount (BT-147/148), invoice period per line (BG-26), buyer's item
  number and GTIN
- **Attachments** (BG-24, supporting documents such as timesheets)
- **Invoice register** with gap-free numbering and an export for accounting (DATEV CSV)
- Customer and product master data
- Currencies other than EUR (BT-6 / BT-111)
- Self-billing (type code 389) and the profile **EXTENDED**

## Later

- **ZUGFeRD 3.0 / EN 16931-1:2026 / XRechnung 4.0** as soon as they are published (2027)
- ViDA (intra-EU B2B from 1 July 2030): digital reporting requirements
- Peppol sending via an access point
- Signed Windows installer (MSI), macOS app bundle, Flatpak
- More UI and invoice languages (French, Italian, Dutch, Spanish)
