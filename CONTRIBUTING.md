# Contributing to AutoFERD

Thank you for helping! Bug reports, test invoices, translations, documentation and code are
all welcome. AutoFERD is released under the [MIT License](LICENSE); by contributing you agree
that your contribution is licensed under it.

## Reporting bugs and requesting features

Open an issue with:

- AutoFERD version (`autoferd --version`) and how you run it (EXE or Python, OS)
- what you did, what you expected and what happened
- for invoice problems: the invoice as JSON (*File → Save*) **with personal data removed**,
  and the validation messages

Never post real customer data, IBANs or VAT IDs of real people in public issues. Security
problems go to [SECURITY.md](SECURITY.md), not to public issues.

## Development setup

```bash
git clone https://github.com/renebier/AutoFeRD.git
cd AutoFERD
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
autoferd                      # start the GUI
```

## Before you open a pull request

```bash
ruff check .                  # lint (line length 100)
pytest                        # all tests; the GUI runs headless (QT_QPA_PLATFORM=offscreen)
pytest -m "not gui"           # quick run without the GUI
MUSTANG_JAR=/path/Mustang-CLI-2.26.0.jar pytest -m mustang   # optional, needs Java
```

CI runs the same on Linux (Python 3.10–3.13), Windows and macOS, plus the Mustang job and the
executable build. A pull request should keep all of them green.

## Conventions

- **Language:** code, identifiers, comments, docstrings, commit messages and documentation
  are in **English**. User-facing text is written in English and wrapped in `tr()`; add the
  German translation to `autoferd/locale_de.py` (the test suite fails otherwise –
  `python tools/i18n_keys.py --missing` lists missing strings).
- **Two languages:** the **UI language** (`tr(text)`) and the **invoice language**
  (`tr(text, invoice.language)`) are independent. Everything printed on the PDF or written
  into free-text XML fields uses the invoice language.
- **Money** is `decimal.Decimal`, rounded half up (`calc.q2`); never use `float`.
- **EN 16931 references:** comment fields with their business terms (`BT-…`, `BG-…`); use
  official rule IDs (`BR-…`, `BR-DE-…`) for validation findings where they exist, otherwise
  `AF-…` (AutoFERD) or `AT-…` (Austria).
- **The XML is authoritative:** when you change what is printed, keep the visual PDF and the
  XML consistent – `tests/integration/test_compliance.py` checks this for every variant.
- **New invoice features** need: model field (with a default, so old JSON files keep
  loading), XML in the XSD element order, validation rules, PDF output, GUI input,
  translation, unit tests and at least one variant in `tests/variants.py`.
- **Backward compatibility:** do not rename JSON fields, template part names or CLI commands
  without keeping the old name working (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).
- **Security:** parse untrusted XML only with `validate.parse_xml`; escape user text before
  putting it into Qt rich text (`html.escape`).

## Translations

To add a language, create `autoferd/locale_<code>.py` with a `CATALOG` dictionary (English
source string → translation, see `locale_de.py`), add the code to `SUPPORTED_LANGUAGES` in
`autoferd/i18n.py`, extend the completeness test in `tests/unit/test_i18n.py` and add it to
`INVOICE_LANGUAGES` in `autoferd/model.py` if invoices should be printed in it. Run
`tools/i18n_keys.py` to get all strings.

## Screenshots

`QT_QPA_PLATFORM=offscreen python tools/screenshots.py` regenerates `docs/img` (English) and
`docs/img/de` (German).

## Building the executables

```bash
pip install -e ".[build]"
pyinstaller packaging/autoferd.spec --noconfirm --clean
dist/autoferd-cli --version
dist/AutoFERD --selftest test.pdf     # writes test.pdf and test.pdf.log; exit code 0 = OK
```

## Releases

1. update `CHANGELOG.md` and the version in `pyproject.toml` and `autoferd/__init__.py`
2. tag `vX.Y.Z` – the *Build EXE* workflow runs the full CI and publishes a GitHub release
