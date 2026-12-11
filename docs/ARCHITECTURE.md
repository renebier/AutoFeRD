# Architecture

AutoFERD turns a form (or a JSON file) into a **ZUGFeRD / Factur-X e-invoice**: a PDF/A-3
document with a human-readable layout and an embedded UN/CEFACT CII XML file according to
EN 16931. Everything happens locally – no server, no account, no network access.

## Pipeline

```
GUI form / JSON ──► Invoice (model.py)
                       │
                       ├─► calc.compute()      totals, VAT breakdown (EN 16931 rounding)
                       ├─► validate.check_fields()   own rules DE/AT/XRechnung
                       ├─► cii.build_xml()      CII D16B XML ─► XSD + Schematron (validate.py)
                       ├─► pdf_render.render_pdf()   visual PDF (ReportLab)
                       └─► pdfa.make_zugferd_pdf()   PDF/A-3b + XMP + embedded XML (pikepdf)
                                                       │
                                                       └─► ZUGFeRD PDF
```

`builder.build()` runs the whole pipeline and refuses to write a PDF with errors (unless
`strict=False`, used for the preview).

## Modules

| Module | Responsibility |
|---|---|
| `autoferd/model.py` | dataclasses (`Invoice`, `Party`, `LineItem`, `AllowanceCharge`, …), JSON (de)serialisation, number parsing |
| `autoferd/codes.py` | code lists: profiles, invoice types, VAT categories with exemption texts, units, payment means, countries |
| `autoferd/calc.py` | totals according to EN 16931 (BR-CO rules), rounding half up, early payment discount |
| `autoferd/cii.py` | XML generation; element order follows the Factur-X 1.09.2 XSD |
| `autoferd/pdf_render.py` | visual invoice: letterhead (DIN 5008), line table, totals, VAT summary, payment block, GiroCode |
| `autoferd/pdfa.py` | PDF/A-3b conversion: XMP with Factur-X extension schema, sRGB OutputIntent, `/AF`, `AFRelationship` |
| `autoferd/validate.py` | own mandatory-field rules, XSD, Schematron (saxonche), validation of existing PDFs; XXE-safe parsing |
| `autoferd/legal.py` | company law details of the seller (section 35a GmbHG, section 14 UGB): legal-form detection, text for the PDF and BT-33 |
| `autoferd/payment_qr.py` | GiroCode / EPC QR payload and vector drawing |
| `autoferd/logo.py` | logo import and normalisation to a PDF/A-friendly PNG |
| `autoferd/design.py` | accent colour, placeholders such as `{customer}` |
| `autoferd/templates.py` | invoice templates (parts), template store, legacy migration |
| `autoferd/i18n.py`, `autoferd/locale_de.py` | translation layer and German catalogue |
| `autoferd/samples.py` | fictitious sample invoices |
| `autoferd/__main__.py` | entry point: GUI or CLI (`build`, `validate`, `sample`, `template`) |
| `autoferd/gui/` | PySide6 user interface and the `--selftest` used for the EXE |

## Key design decisions

| Topic | Decision | Reason |
|---|---|---|
| GUI | PySide6 (Qt 6) | cross-platform, pip-installable, testable headless (`QT_QPA_PLATFORM=offscreen`) |
| Visual PDF | ReportLab with the embedded Bitstream Vera fonts | PDF/A requires embedded fonts; the fonts contain €, umlauts and § |
| PDF/A-3 | own implementation with pikepdf | full control over XMP, OutputIntent, `/AF` |
| XML | own generator with lxml | transparent and testable; only the EN 16931 and XRECHNUNG profiles |
| Schemas | XSD and Schematron from the `factur-x` package | official, current artefacts (Factur-X 1.09.2 = ZUGFeRD 2.5.2) |
| Money | `decimal.Decimal`, `ROUND_HALF_UP` | no floating point errors, EN 16931 rounding |
| Languages | English source strings + `tr()`; UI language and invoice language are independent | international contributors, German and English invoices |
| Storage | invoices as JSON files, templates as JSON files in the user's config directory | simple, diff-able, no database |
| Visual = XML | the PDF is rendered from the same model as the XML and the test suite checks that they match | in Germany the XML is authoritative, in Austria the PDF can be the invoice |

## Validation layers

1. **Own rules** (`validate.check_fields`) with understandable messages and a `field` hint so
   that the GUI can jump to the affected input. Rule codes are EN 16931 / XRechnung rule IDs
   where they exist (`BR-…`, `BR-DE-…`, `BT-…`), otherwise `AF-…` (AutoFERD) or `AT-11-…`
   (Austria).
2. **XSD** of Factur-X 1.09.2 (EN 16931 profile).
3. **Schematron** of EN 16931 / Factur-X, compiled with SaxonC-HE (optional dependency).
4. In CI additionally **Mustang** (veraPDF for PDF/A, KoSIT for XRechnung) over the compliance
   catalogue in `tests/variants.py`.

## Backward compatibility

The AutoFERD pre-release used German names. The following are still accepted:

- CLI: `vorlage liste|zeigen|speichern|anwenden|standard|loeschen|export|import` and the options
  `--ordner`, `--teile`, `--beschreibung`, `--standard`, `--ersetzen`, `--rechnung`, `--nummer`,
  `--aus`, `--vorlage`, `--logo-breite`
- template files `*.vorlage.json` with the format `autoferd-vorlage` and German part names
  (`absender`, `empfaenger`, `positionen`, `zahlung`, `gestaltung`, `einstellungen`),
  `standard.txt` as default marker, the directory `Vorlagen` and `AUTOFERD_VORLAGEN`
- placeholders `{kunde}`, `{ansprechpartner_kunde}`, `{nummer}`, `{datum}`, `{faellig}`,
  `{betrag}`, `{firma}`, `{ansprechpartner}`
- invoice JSON files without the new fields (defaults apply)
