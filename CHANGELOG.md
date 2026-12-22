# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[semantic versioning](https://semver.org/).

## [Unreleased]

### Added
- company law details of the seller: managing directors (or board for an AG), register court
  and chair of the supervisory board (section 35a GmbHG, section 80 AktG, section 14 UGB);
  printed in the footer or, with a check box in the Design tab, as a block at the top, and
  written to BT-33 (seller additional legal information) in the XML
- warnings AF-95 (managing directors missing) and AF-96 (register court or number missing)
  for companies whose name shows a registered legal form (GmbH, Ges.m.b.H., UG, AG, KG,
  e.K., …); AF-97 when the additional footer line repeats these details
- a manual "Build EXE" run with `release_tag` creates the tag on the built commit and the
  GitHub release; it fails if the tag already exists

### Changed
- nothing on the visual invoice is truncated any more: letterhead, address field,
  information block, footer, later-page header and totals labels wrap long texts, and the
  footer grows upwards when it needs more room
- the footer no longer prints the note "E-invoice according to ZUGFeRD 2.5 / Factur-X 1.09
  … The embedded structured data is authoritative": no law or standard requires it, and the
  embedded XML and the PDF/A metadata already identify the format

### Upgrading
- if you typed the managing directors or the register court into the additional footer line
  (Design tab), move them to the new fields in the Seller tab: then they are also written to
  the XML and are not printed twice. AF-95, AF-96 and AF-97 point this out

## [0.1.0] – 2026-11-29

First public release: ZUGFeRD 2.5.2 / Factur-X 1.09.2 EN 16931 and XRECHNUNG invoices as
PDF/A-3b, PySide6 GUI in English and German, CLI, validation (own rules DE/AT, XSD,
Schematron), logo, templates, design, executables for Windows and Linux, Mustang
verification in CI. "Changed" and "Fixed" refer to the internal pre-release below.

### Added
- final invoices with prepayments: prepayment invoices (number, date, payment date, net,
  VAT) are deducted (BT-113), listed as "Prepayments made", referenced in the XML (BG-3)
  and stated with their VAT in an invoice note (section 14(5) UStG)
- price per base quantity (BT-149), unit "percent" (P1), invoice type "Prepayment invoice"
  (386; XRechnung requires 326 instead – checked as BR-DE-17)
- allowances and charges per invoice line (BG-27 / BG-28), as percentage or fixed amount,
  edited in the new *Allowance/charge* column of the lines table
- default VAT rate for new lines (e.g. 7 %) with *Apply to all lines and prepayments*
  (lines, document-level allowances/charges and prepayments with category S); saved with
  the invoice and in the template part *Seller*
- English user interface and German translation; UI language from the *Settings* menu,
  `AUTOFERD_LANG` or the system locale; `--lang` for the command line
- invoice language per invoice (German / English) for the PDF and default notes
- document-level allowances and charges (BG-20 / BG-21)
- SEPA direct debit (payment means 59) with mandate reference, creditor ID and debtor IBAN
- early payment discount (Skonto) in the structured `#SKONTO#` syntax
- separate delivery address (BG-13)
- GiroCode (EPC QR code) on invoices paid by SEPA credit transfer
- samples and compliance variants for the new features (40 variants, all valid in Mustang)
- MIT licence, third-party notices, contributing guide, security policy, agent guide
- English documentation: research, invoice requirement analysis, architecture, roadmap

### Changed
- all code, identifiers, comments and docstrings are in English
- CLI commands and options in English (`template list|show|save|apply|default|delete|export|import`,
  `--dir`, `--parts`, `--logo-width`, `--template` …); the German names still work
- template files are `*.template.json` (format `autoferd-template`) with English part names;
  `*.vorlage.json` files are still read and migrated on save
- placeholders `{customer}`, `{number}`, `{amount}` …; the German placeholders still work
- small business note mentions the tax exemption, as required since 2025
- Austrian small businesses without a UID get a warning instead of an error

### Fixed
- numbers of 1,000 and more in input fields were shown with thousands separators and read
  back wrongly (German "1.000" = 1); input fields now show numbers without grouping
- large amounts no longer wrap in the line table of the PDF
- crash at exit (or in long sessions) on Python 3.10/3.11: PySide6 6.12 loses a reference
  to `True` with every `Signal.emit()`; all signals are now emitted through
  `autoferd.gui.compat.emit`, and allowance/charge selectors no longer store bools as item data
- prepayments with category Z (or another fixed-rate category) were charged the rate typed in
  the row; the rate cell is now locked to the category's rate
- document-level allowances/charges with more than two decimals were rounded half-even in
  the XML but half-up in the totals (BR-CO-11); all XML amounts now round half up
- an unknown profile in a JSON file, or a number in a text field, crashed `build`/`validate`
  instead of reporting an error
- `autoferd --lang=de build …` started the GUI instead of the command line
- German input "1.500" is read as 1500 (thousands separator) in the German interface
- a prepayment without invoice date got today's date when saved from the GUI
- the GUI kept the currency of a loaded invoice instead of silently changing it to EUR
- unit prices with more than four decimals are printed exactly as in the XML

### Security
- XML parsing hardened against XXE and entity expansion; embedded XML with a DOCTYPE is rejected
- HTML escaping of template names and descriptions in the template dialog
- logo cache bounded and keyed by digest; decompression-bomb limit for logo images

## Internal pre-release – 2026-11-27

Not published. German code base and user interface: ZUGFeRD 2.5 EN 16931 / XRECHNUNG invoices as PDF/A-3b, PySide6 GUI, CLI,
validation (own rules DE/AT, XSD, Schematron), logo, templates, design, executables for
Windows and Linux, Mustang verification in CI.
