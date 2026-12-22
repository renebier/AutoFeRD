# AGENTS.md – guide for contributors and coding agents

This file tells humans and AI coding agents (Claude Code, Codex, Copilot, Cursor, …) how
this repository works, so that a fork or a contribution starts on the right foot. Read it
together with [CONTRIBUTING.md](CONTRIBUTING.md) and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## What this project is

AutoFERD creates **ZUGFeRD 2.5.2 / Factur-X 1.09.2 e-invoices** (PDF/A-3b with embedded
UN/CEFACT CII XML, EN 16931 and XRechnung 3.0 profiles) from a PySide6 GUI or the command
line, and validates them. It runs completely offline. Legal background (Germany, Austria,
euro area): [docs/RESEARCH.md](docs/RESEARCH.md). Feature coverage and gaps:
[docs/INVOICE-REQUIREMENTS.md](docs/INVOICE-REQUIREMENTS.md).

## Setup and commands

```bash
python -m venv .venv && source .venv/bin/activate     # Python ≥ 3.10
pip install -e ".[dev]"                                # runtime + pytest, ruff, saxonche

ruff check .                                           # must pass (line length 100)
pytest                                                 # ~1,500 tests, GUI headless
pytest tests/unit -q                                   # fast subset (seconds)
pytest -m "not gui"                                    # without Qt
MUSTANG_JAR=/path/Mustang-CLI-2.26.0.jar pytest -m mustang   # external validation, needs Java
python tools/i18n_keys.py --missing                    # untranslated strings
QT_QPA_PLATFORM=offscreen python tools/screenshots.py  # regenerate docs/img
pyinstaller packaging/autoferd.spec --noconfirm --clean     # standalone executables
```

GUI tests need `QT_QPA_PLATFORM=offscreen` (set automatically by `tests/conftest.py`). On
headless Linux install `libegl1 libgl1 libxkbcommon0 libfontconfig1`.

## Map of the code

| Path | What lives there |
|---|---|
| `autoferd/model.py` | dataclasses and JSON; **add new fields with defaults** |
| `autoferd/calc.py` | EN 16931 totals (Decimal, round half up) |
| `autoferd/cii.py` | XML; element order must follow the Factur-X XSD |
| `autoferd/pdf_render.py` | visual PDF in the **invoice language** |
| `autoferd/pdfa.py` | PDF/A-3b and attachment |
| `autoferd/validate.py` | own rules, XSD, Schematron, PDF validation |
| `autoferd/legal.py` | company law details (managing directors, register court) for PDF and BT-33 |
| `autoferd/codes.py` | code lists (labels are English source strings) |
| `autoferd/i18n.py`, `autoferd/locale_de.py` | `tr()` and the German catalogue |
| `autoferd/templates.py` | templates (parts), store, legacy migration |
| `autoferd/gui/` | PySide6 GUI; `main_window.py` maps model ↔ form |
| `autoferd/__main__.py` | CLI (English commands, German aliases) |
| `tests/variants.py` | compliance catalogue – every business case as an invoice |
| `tests/unit`, `tests/gui`, `tests/integration` | tests by layer |

## Rules that keep the project correct

1. **Everything in English** – identifiers, comments, docstrings, commit messages, docs.
   User-facing strings are English and go through `tr()`; add the German translation to
   `autoferd/locale_de.py` in the same change (`tests/unit/test_i18n.py` enforces it,
   including identical `{placeholders}`).
2. **UI language ≠ invoice language.** `tr(text)` uses the UI language; anything printed on
   the PDF or written into free-text XML (e.g. exemption reasons) uses
   `tr(text, invoice.language)`.
3. **The XML is legally authoritative** (Germany). The PDF must show exactly what the XML
   says: VAT is printed only for categories S and Z (`codes.VAT_SHOWN`), all other
   categories print their exemption note. `tests/integration/test_compliance.py` compares
   PDF text and XML for every variant – extend `tests/variants.py` for new features.
4. **Never weaken validation to make a test pass.** Invoices must pass XSD, EN 16931
   Schematron and (in CI) Mustang with 0 errors and 0 warnings. If a rule seems wrong, cite
   the specification in the PR.
5. **Money is `Decimal`**, rounded with `calc.q2`; amounts in XML via `cii._amount`.
6. **Backward compatibility:** old invoice JSON files, German template files
   (`*.vorlage.json`, part names `absender` …), German CLI commands and placeholders must keep
   working. Add aliases instead of renaming.
7. **PDF/A:** only embedded fonts (`pdf_render.FONT*`) – ReportLab tables and drawings
   default to Helvetica, so set `FONTNAME` on every `TableStyle` and draw graphics directly.
   `tests/unit/test_pdf_render.py::TestRender::test_only_embedded_fonts` catches mistakes.
   Never truncate text on the PDF: wrap it with `pdf_render._wrap` and let the layout grow
   (`TestNothingIsTruncated` in `tests/unit/test_legal.py` checks bounds and overlaps).
8. **Security:** parse untrusted XML only with `validate.parse_xml`; escape user text in Qt
   rich text with `html.escape`; no network access and no telemetry.
9. **Emit Qt signals with `autoferd.gui.compat.emit(signal)`**, never `signal.emit()`:
   PySide6 6.12 corrupts the reference count of `True` on Python 3.10/3.11 with every
   `emit()` and the interpreter eventually aborts. Do not store Python bools as Qt item
   data either (use strings such as `widgets.CHARGE`). `tests/gui/test_compat.py` checks both.
10. **GUI tests** must not open modal dialogs: monkeypatch `QMessageBox`, `QFileDialog`,
   `QInputDialog` or the dialog's `exec`. A real modal dialog hangs the test run.
11. **No real personal data** in tests, samples or issues – use the fictitious sample
    companies (`autoferd/samples.py`) and publicly documented example IBANs.

## Adding an invoice feature – checklist

- [ ] field in `model.py` (default value, comment with BT/BG number)
- [ ] calculation in `calc.py` if amounts are affected
- [ ] XML in `cii.py` in XSD order; check with `check_xsd`
- [ ] rules in `validate.check_fields` with a `field` hint for the GUI
- [ ] PDF output in `pdf_render.py` (both invoice languages)
- [ ] GUI input in `gui/` and the mapping in `MainWindow.collect` / `populate`
- [ ] template part in `templates.PARTS` if it belongs to a reusable part
- [ ] translations in `locale_de.py`
- [ ] unit tests, a variant in `tests/variants.py`, docs (`README.md`, `CHANGELOG.md`,
      `docs/INVOICE-REQUIREMENTS.md`)

## Forking

- Rename the package and app name in `pyproject.toml`, `autoferd/__init__.py` (`APP_NAME`)
  and `packaging/autoferd.spec` if you publish your own distribution.
- Keep [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); the
  executables bundle LGPL components (Qt/PySide6) whose notices must be shipped.
- Settings are stored with `QSettings("AutoFERD", "AutoFERD")` and templates in the user
  config directory (`templates.default_template_dir`) – change both to avoid clashing with
  an installed AutoFERD.
- The CI downloads Mustang from Maven Central and verifies its SHA-1; no secrets are needed.

## Standards and references

- ZUGFeRD 2.5.2 / Factur-X 1.09.2 – XSD and Schematron ship with the `factur-x` package
- EN 16931-1:2017, CII D16B, XRechnung 3.0 (KoSIT), Peppol BIS Billing 3.0
- German VAT law: section 14 UStG, sections 33/34a UStDV, BMF letters 2024–2026
- Austrian VAT law: section 11 UStG 1994
