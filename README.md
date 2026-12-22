# AutoFERD – free ZUGFeRD, Factur-X & XRechnung e-invoice generator

[![CI](https://github.com/renebier/AutoFeRD/actions/workflows/ci.yml/badge.svg)](https://github.com/renebier/AutoFeRD/actions/workflows/ci.yml)
[![Build EXE](https://github.com/renebier/AutoFeRD/actions/workflows/build-exe.yml/badge.svg)](https://github.com/renebier/AutoFeRD/actions/workflows/build-exe.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Python](https://img.shields.io/badge/python-3.10%20%E2%80%93%203.13-blue)
![ZUGFeRD 2.5.2](https://img.shields.io/badge/ZUGFeRD-2.5.2-214D87)
![Factur-X 1.09.2](https://img.shields.io/badge/Factur--X-1.09.2-214D87)
![XRechnung 3.0](https://img.shields.io/badge/XRechnung-3.0-214D87)

🇩🇪 **[Deutsche Anleitung: README.de.md](README.de.md)** – E-Rechnungen nach ZUGFeRD kostenlos erstellen.

**AutoFERD is a free, open-source desktop app and command-line tool to create
EN 16931 compliant e-invoices.** Fill in a form and get a **ZUGFeRD / Factur-X PDF**: a
PDF/A-3 document with a readable invoice layout and an embedded XML file
(`factur-x.xml`, UN/CEFACT CII). The same file works as a **German e-invoice
(E-Rechnung)** for the B2B mandate from 2025/2027/2028, as an **XRechnung** for German
public authorities, and as a **Factur-X** invoice in France and the rest of the EU.

- ✅ **ZUGFeRD 2.5.2 = Factur-X 1.09.2**, profiles **EN 16931** and **XRECHNUNG 3.0**
- ✅ **validated before export**: mandatory fields (Germany, Austria, XRechnung), XSD and EN 16931 Schematron
- ✅ **PDF/A-3b** verified with veraPDF; XML verified with the KoSIT rules – 0 errors, 0 warnings across 42 test invoices
- ✅ runs **offline** on Windows, macOS and Linux – no account, no cloud, your data stays on your computer
- ✅ English and German user interface, invoices in English or German
- ✅ [MIT licence](LICENSE) – free for private and commercial use

![AutoFERD – invoice lines with live totals](docs/img/gui-lines.png)

## Contents

- [Features](#features)
- [Download (Windows / Linux)](#download)
- [Install from source](#install-from-source)
- [Quick start](#quick-start)
- [Command line](#command-line)
- [Why is the PDF ZUGFeRD compliant?](#why-is-the-pdf-zugferd-compliant)
- [Limitations](#limitations)
- [FAQ](#faq)
- [Documentation](#documentation) · [Contributing](#contributing) · [License](#license)

## Features

**Invoices**
- profiles **EN 16931** (B2B standard, embedded `factur-x.xml`) and **XRECHNUNG 3.0** (German public sector, Leitweg-ID, embedded `xrechnung.xml`)
- invoice types: invoice (380), partial invoice (326), prepayment invoice (386), corrected invoice (384), credit note (381) with reference to the original invoice
- **final invoices (Schlussrechnung) with prepayments**: list the prepayment invoices with date, payment date, net and VAT; they are deducted, printed as "Prepayments made" and referenced in the XML
- **price per base quantity** (e.g. 25 % of a contract value: quantity 25, unit percent, price per 100)
- all VAT categories: **S** standard/reduced rate, **Z** zero rated, **E** exempt (e.g. small business under section 19 UStG), **AE** reverse charge, **K** intra-community supply, **G** export, **O** not subject to VAT – with the required exemption notes and VATEX codes
- **allowances and charges per line** (e.g. "10 % volume discount", percentage or fixed amount) and **on document level** (discounts, shipping, packaging) with correct VAT breakdown
- **default VAT rate** (e.g. 7 % for books) for new lines, applicable to all lines with one click and saved in templates
- payment means: SEPA credit transfer with **GiroCode** (EPC QR code), **SEPA direct debit** with mandate reference and creditor ID, cash, card
- **early payment discount (Skonto)** in the structured XRechnung syntax `#SKONTO#`
- **company details** required by company law: managing directors / board, register court, chair of the supervisory board – in the footer or as a block at the top, also in the XML (BT-33); a warning if they are missing for a GmbH, UG, AG, KG, e.K. …
- **nothing is cut off**: long names, addresses, references and footer texts wrap, the footer grows when needed
- delivery date or service period, separate **delivery address**, purchase order, contract and buyer reference, prepaid amounts
- **invoice language German or English** – the visual PDF and default texts follow the invoice, independent of the user interface
- VAT is printed **exactly as in the XML**: only S and Z categories show "VAT 19 % on …"; all others show their mandatory note instead

**Validation** – three layers before anything is exported:
1. mandatory fields with clear messages, including Germany (section 14 UStG), Austria (section 11 UStG 1994, e.g. buyer UID above EUR 10,000) and XRechnung (BR-DE rules)
2. **XSD** of Factur-X 1.09.2
3. **EN 16931 Schematron** (business rules BR-…)

Double-click a message to jump to the affected field. Existing ZUGFeRD PDFs from other software can be validated, too.

**Productivity**
- **templates**: save the seller, customer, recurring lines, payment terms or design as a template and create new invoices with one click; a default template pre-fills every new invoice; import/export to share templates
- **company logo** (PNG, JPEG, GIF, BMP, WebP, TIFF) – transparency, CMYK and 16-bit images are converted to PDF/A automatically
- **design**: accent colour, introduction, closing text and footer with placeholders such as `{customer}`, `{number}`, `{amount}`
- live totals, automatic invoice numbers, PDF preview, sample invoices, invoices saved as JSON
- **command line** for automation and batch processing

| Allowances, charges and totals | Validation |
|---|---|
| ![Allowances and charges](docs/img/gui-allowances.png) | ![Validation](docs/img/gui-check.png) |

| Resulting PDF (visual part) | Templates |
|---|---|
| ![Sample invoice](docs/img/sample-invoice.png) | ![Templates](docs/img/gui-templates.png) |

| Final invoice with prepayments | Prepayments in the form |
|---|---|
| ![Final invoice](docs/img/sample-final-invoice.png) | ![Prepayments](docs/img/gui-final-invoice.png) |

## Download

No Python needed: the GitHub Action **Build EXE** builds two standalone programs on every push and tests them before uploading:

| File | Purpose |
|---|---|
| `AutoFERD.exe` / `AutoFERD` | graphical user interface |
| `autoferd-cli.exe` / `autoferd-cli` | command line (`build`, `validate`, `sample`, `template`) |

**Download:** *Actions → Build EXE →* latest successful run *→ Artifacts → `AutoFERD-windows`* (or `AutoFERD-linux`). Tagged versions (`v0.1.0`, …) are also published under **Releases**.

> The executables are not code-signed, so Windows SmartScreen may warn on the first start (*More info → Run anyway*). The first start takes a few seconds because the program unpacks itself.

## Install from source

Requires Python ≥ 3.10.

```bash
git clone https://github.com/renebier/AutoFeRD.git
cd AutoFERD
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install -e ".[schematron]"
```

- The `schematron` extra installs `saxonche` to check the EN 16931 business rules. Without it, AutoFERD checks mandatory fields and the XSD only.
- On Linux, Qt may need system libraries, e.g. `sudo apt install libegl1 libgl1 libxkbcommon0 libfontconfig1`.

## Quick start

```bash
autoferd            # or: python -m autoferd
```

1. **Seller** – your company and bank details, optionally a logo. Then *Save as template…* with *Use as default* once: seller, logo, payment terms and design are pre-filled for every new invoice.
2. **Buyer** – customer details; the *Leitweg-ID* for German authorities; SEPA mandate or a different delivery address if needed.
3. **Invoice** – number, dates, profile, invoice language, payment terms, early payment discount.
4. **Lines** – default VAT rate, then name, quantity, unit, price, VAT category and rate; per-line allowances/charges (column *Allowance/charge*) and document-level allowances and charges. Totals update live.
5. **Design** (optional) – accent colour, texts, footer, GiroCode. *PDF preview* (Ctrl+P) shows the result.
6. **Check & export** – *Check* (F5), then *Create ZUGFeRD PDF…* (Ctrl+E). Invoices with errors are not exported.

To try it out: **File → Load sample invoice**. The user interface language follows your system; change it under **Settings → User interface language** or with `AUTOFERD_LANG=en|de`.

## Command line

```bash
autoferd sample                              # list sample invoices
autoferd sample 0 -o invoice.json            # save a sample as JSON
autoferd build invoice.json -o invoice.pdf [--xml invoice.xml] [--language en]
autoferd build invoice.json --logo logo.png --logo-position left --logo-width 40
autoferd validate invoice.pdf                # validate a ZUGFeRD PDF (or a .json)
autoferd --lang de validate invoice.pdf      # messages in German
```

Templates:

```bash
autoferd template list
autoferd template save invoice.json "Monthly maintenance" --parts seller,buyer,items,payment --default
autoferd template apply "Monthly maintenance" -o new-invoice.json --number RE-2027-0001
autoferd build invoice.json --template "Corporate design"     # apply parts before building
autoferd template export "Monthly maintenance" -o maintenance.template.json   # import, delete, default, show
```

Templates are stored as `*.template.json` in your user directory (Windows `%APPDATA%\AutoFERD\templates`, macOS `~/Library/Application Support/AutoFERD/templates`, Linux `~/.config/autoferd/templates`); use `--dir` or `AUTOFERD_TEMPLATES` for a shared folder.

Exit codes: `0` OK, `1` validation found errors, `2` build aborted because of errors. The invoice JSON format is the serialisation of [`autoferd/model.py`](autoferd/model.py) – `autoferd sample 0` prints an example.

## Why is the PDF ZUGFeRD compliant?

| Requirement | Implementation |
|---|---|
| structured data according to EN 16931 | [`autoferd/cii.py`](autoferd/cii.py): UN/CEFACT CII D16B, guideline ID `urn:cen.eu:en16931:2017` or the XRechnung CIUS |
| embedded file name | `factur-x.xml` (`xrechnung.xml` in the XRECHNUNG profile) |
| PDF/A-3b | [`autoferd/pdfa.py`](autoferd/pdfa.py): `pdfaid:part=3`, `conformance=B`, sRGB OutputIntent, embedded fonts, /Info consistent with XMP |
| Factur-X XMP | extension schema for `urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#` with `DocumentType`, `DocumentFileName`, `Version`, `ConformanceLevel` |
| attachment | `/EmbeddedFiles` and `/AF`, file specification with `/AFRelationship /Alternative`, MIME type `text/xml` |
| visual part = XML | the PDF is rendered from the same data; the test suite checks amounts, VAT statement, notes and lines against the XML |

**Independent verification:** a compliance catalogue of **42 invoice variants** ([`tests/variants.py`](tests/variants.py)) – all VAT categories, credit notes, corrections, partial invoices, service periods, rounding edge cases, multi-page invoices, allowances and charges per line and per document, final invoices with prepayments, direct debit, early payment discount, English invoices, Austria and XRechnung – is checked on every push with **[Mustang](https://www.mustangproject.org/) 2.26.0**: PDF/A-3b via **veraPDF**, XML and Schematron including the **KoSIT XRechnung rules**. Result: **all valid, 0 errors, 0 warnings**. A counter-check proves the validation works: an XRechnung without Leitweg-ID is rejected with BR-DE-15.

## Limitations

- currency **EUR** only
- profiles EN 16931 and XRECHNUNG, not yet BASIC or EXTENDED
- invoices to the **Austrian federal government** (e-rechnung.gv.at) need ebInterface or Peppol UBL – an export is on the [roadmap](docs/ROADMAP.md)
- AutoFERD creates and validates invoices; sending, archiving (GoBD) and accounting are up to you
- **no tax or legal advice** – you are responsible for the content of your invoices

The full requirement analysis is in [docs/INVOICE-REQUIREMENTS.md](docs/INVOICE-REQUIREMENTS.md).

## FAQ

**Is a ZUGFeRD PDF a valid e-invoice in Germany?**
Yes. Since 2025, ZUGFeRD from version 2.0.1 in every profile except MINIMUM and BASIC WL is an e-invoice under section 14 UStG. AutoFERD uses ZUGFeRD 2.5.2, profile EN 16931 or XRECHNUNG.

**Can I send ZUGFeRD invoices to Austria, France or other EU countries?**
In Austrian B2B: yes, with the recipient's consent. In France, Factur-X is one of the three formats of the B2B reform (transmitted via an accredited platform). Elsewhere a ZUGFeRD invoice is an EN 16931 invoice in CII syntax and usable unless a national platform is mandatory. Details: [docs/RESEARCH.md](docs/RESEARCH.md).

**Is a plain PDF enough?**
In Germany, no – from 2027/2028 domestic B2B invoices must be structured e-invoices. A ZUGFeRD PDF looks like a normal PDF but contains the required XML.

**Do small businesses (Kleinunternehmer) need this?**
They must be able to receive e-invoices since 2025 but do not have to issue them. AutoFERD supports them with category E and the required exemption note anyway.

**Does AutoFERD send data anywhere?**
No. AutoFERD works completely offline and has no telemetry.

## Documentation

- [docs/RESEARCH.md](docs/RESEARCH.md) – ZUGFeRD, e-invoicing law in Germany and Austria, euro area ([Deutsch](docs/RESEARCH.de.md))
- [docs/INVOICE-REQUIREMENTS.md](docs/INVOICE-REQUIREMENTS.md) – what an invoice needs and what AutoFERD covers
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) – modules, pipeline, design decisions
- [docs/ROADMAP.md](docs/ROADMAP.md) – planned features
- [CHANGELOG.md](CHANGELOG.md) · [SECURITY.md](SECURITY.md) · [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

## Contributing

Contributions are welcome – bug reports, translations, new features, test invoices. Please read [CONTRIBUTING.md](CONTRIBUTING.md). Contributors using AI coding agents find project conventions in [AGENTS.md](AGENTS.md).

```bash
pip install -e ".[dev]"
pytest                    # ~1,500 tests incl. headless GUI tests
ruff check .
MUSTANG_JAR=/path/Mustang-CLI-2.26.0.jar pytest -m mustang   # external validation (Java)
```

## License

AutoFERD is released under the [MIT License](LICENSE). The standalone programs bundle
third-party components (Qt/PySide6 under LGPL-3.0, ReportLab, pikepdf, lxml, Pillow,
SaxonC-HE and others) – see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

ZUGFeRD is a standard of FeRD, Factur-X of FNFE-MPE, XRechnung of KoSIT. AutoFERD is an
independent project and not affiliated with these organisations.

<sub>Keywords: ZUGFeRD generator, Factur-X generator, XRechnung erstellen, E-Rechnung erstellen kostenlos, e-invoice software, EN 16931, PDF/A-3, CII XML, Python, PySide6, open source invoice software, Rechnungsprogramm, E-Rechnungspflicht 2025, Kleinunternehmer, Reverse Charge, GiroCode.</sub>
