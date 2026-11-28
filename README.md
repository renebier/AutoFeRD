# AutoFERD

[![CI](https://github.com/renebier/AutoFERD/actions/workflows/ci.yml/badge.svg)](https://github.com/renebier/AutoFERD/actions/workflows/ci.yml)
[![Build EXE](https://github.com/renebier/AutoFERD/actions/workflows/build-exe.yml/badge.svg)](https://github.com/renebier/AutoFERD/actions/workflows/build-exe.yml)

**E-Rechnungen nach ZUGFeRD erstellen, mit grafischer Oberfläche, in Python.**

Mit AutoFERD trägt man Rechnungsdaten in ein Formular ein. Das Programm erzeugt daraus eine **ZUGFeRD-konforme PDF**: ein PDF/A-3-Dokument mit lesbarem Rechnungslayout und eingebetteter XML-Datei (`factur-x.xml`) im europäischen Standard **EN 16931** (Syntax UN/CEFACT CII).

> Stand: ZUGFeRD 2.5.2 / Factur-X 1.09.2, XRechnung 3.0. Hintergrund zu Rechtslage und Standards in Deutschland, Österreich und im Euro-Raum: [docs/RECHERCHE.md](docs/RECHERCHE.md). Projektplan und Roadmap: [docs/PLAN.md](docs/PLAN.md).

![Positionserfassung](docs/img/gui-positionen.png)

## Funktionen

- **Moderne Oberfläche (PySide6/Qt):**
  - Kopfbanner mit Live-Gesamtbetrag, Rechnungsnummer und Profil
  - Registerkarten für Rechnungssteller, Empfänger, Rechnung, Positionen, Gestaltung sowie Prüfen & Export
  - Werkzeugleiste mit Symbolen und farbige Prüfbanner
  - einheitliches helles Design auf Windows, macOS und Linux, mit eigenem App-Symbol (auch für die EXE)
- **Live-Berechnung** von Positionsbeträgen, USt-Aufschlüsselung je Steuersatz und Gesamtbetrag. Die Rundung folgt EN 16931 (kaufmännisch, `Decimal`).
- **ZUGFeRD-Profile:**
  - **EN 16931** (Standard für B2B) mit eingebetteter `factur-x.xml`
  - **XRECHNUNG 3.0** für deutsche Behörden, mit Leitweg-ID und eingebetteter `xrechnung.xml`
- **USt-Kategorien:**
  - **S** Normal- und ermäßigter Satz
  - **Z** Nullsatz
  - **E** steuerbefreit, z. B. Kleinunternehmer nach § 19 UStG
  - **AE** Reverse Charge
  - **K** innergemeinschaftliche Lieferung
  - **G** Ausfuhr
  - **O** nicht steuerbar

  Befreiungsgründe werden automatisch ergänzt (inkl. VATEX-Codes).
- **PDF/A-3b** mit eingebetteten Schriften, sRGB-OutputIntent, XMP-Metadaten samt Factur-X-Extension-Schema, `AFRelationship=Alternative` und `/AF`-Verknüpfung.
- **Steuerausweis exakt nach XML:** Die PDF zeigt Umsatzsteuer nur, wenn das XML sie ausweist:

  | USt-Kategorie im XML | Anzeige in der PDF |
  |---|---|
  | S (Normal-/ermäßigter Satz), Z (Nullsatz) | „USt 19 % auf …“ mit Steuerbetrag, USt-Spalte und am Ende die Aufstellung **„Steuerart: Umsatzsteuer (USt)“** |
  | E (z. B. Kleinunternehmer § 19 UStG), AE (Reverse Charge), K (innergemeinschaftlich), G (Ausfuhr), O (nicht steuerbar) | **kein** USt-Ausweis, nur der Pflichthinweis (z. B. „Steuerschuldnerschaft des Leistungsempfängers“) |
- **Dreistufige Prüfung** vor dem Export:
  1. Pflichtangaben mit verständlichen deutschen Meldungen. Dazu gehören die Regeln für Deutschland (§ 14 UStG), Österreich (§ 11 UStG 1994, z. B. UID des Empfängers ab 10.000 €) und XRechnung (BR-DE).
  2. **XSD** (offizielles Schema Factur-X 1.09.2)
  3. **EN-16931-Schematron** (Geschäftsregeln BR-…)

  Ein Doppelklick auf eine Meldung springt zum betroffenen Feld.
- **Vorhandene ZUGFeRD-PDFs prüfen:** eingebettetes XML, XMP, XSD und Schematron.
- **Eigenes Firmenlogo** im Briefkopf (oben links oder rechts, Breite einstellbar).
  - Unterstützt werden PNG, JPEG, GIF, BMP, WebP und TIFF.
  - Transparenz, CMYK und 16-Bit-Bilder werden automatisch PDF/A-tauglich umgewandelt (mit veraPDF geprüft).
  - Das Logo wird in der Rechnungsdatei und in Vorlagen gespeichert. Die **PDF-Vorschau** zeigt die Platzierung sofort.
- **Vorlagen bauen:** Eine Rechnung oder Teile davon als benannte Vorlage speichern und daraus mit einem Klick neue Rechnungen erzeugen. Sechs Bausteine stehen zur Wahl:
  - Absender mit Bankverbindung und Logo
  - Empfänger
  - Positionen
  - Zahlungsbedingungen mit Zahlungsziel in Tagen
  - Gestaltung
  - Einstellungen

  Eine **Standardvorlage** füllt jede neue Rechnung vor. Vorlagen lassen sich umbenennen, löschen und als Datei **exportieren oder importieren**, etwa für Kollegen.
- **Gestaltung:** Akzentfarbe (mit Farbvorschlägen), Einleitungs- und Schlusstext sowie eine zusätzliche Fußzeile. Platzhalter wie `{kunde}`, `{nummer}`, `{betrag}` und `{ansprechpartner}` werden automatisch ersetzt. Das betrifft nur den Sichtteil, das XML bleibt unverändert.
- Rechnungen als **JSON** speichern und laden, automatische Vorschläge für Rechnungsnummern, **Beispielrechnungen** (DE, AT, Reverse Charge, Kleinunternehmer, XRechnung).
- **Kommandozeile** für Automatisierung (`build`, `validate`, `sample`).

## Fertiges Programm herunterladen (Windows-EXE)

Ohne Python geht es so: Die GitHub Action **Build EXE** kompiliert bei jedem Push zwei eigenständige Programme und testet sie vor dem Hochladen:

| Datei | Zweck |
|---|---|
| `AutoFERD.exe` | Grafische Oberfläche (Doppelklick) |
| `autoferd-cli.exe` | Kommandozeile für Automatisierung (`build`, `validate`, `sample`) |

**Download:** *Actions → Build EXE →* letzter erfolgreicher Lauf *→ Artifacts → `AutoFERD-windows`*. Bei Versions-Tags (`v0.1.0` usw.) erscheint das Paket zusätzlich unter **Releases**.

> Die EXE ist nicht code-signiert. Windows SmartScreen kann deshalb beim ersten Start warnen (*Weitere Informationen → Trotzdem ausführen*). Der erste Start dauert einige Sekunden, weil sich das Programm entpackt.

## Installation aus dem Quellcode

Voraussetzung ist Python ≥ 3.10.

```bash
git clone https://github.com/renebier/AutoFERD.git
cd AutoFERD
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install -e ".[schematron]"
```

- Das Extra `schematron` installiert `saxonche`, damit die EN-16931-Geschäftsregeln geprüft werden können. Ohne dieses Extra prüft AutoFERD nur Pflichtangaben und XSD.
- Unter Linux braucht Qt gegebenenfalls Systembibliotheken, z. B. `sudo apt install libegl1 libgl1 libxkbcommon0 libfontconfig1`.

## Start

```bash
autoferd            # oder: python -m autoferd
```

**Ablauf in der Oberfläche:**

1. **Rechnungssteller:** Eigene Firmen- und Bankdaten eintragen, bei Bedarf *„Logo wählen…“*, Position und Breite festlegen. Danach einmalig *„Als Vorlage speichern…“* mit „Als Standard verwenden“. Absender, Logo, Zahlungsbedingungen und Gestaltung sind dann bei jeder neuen Rechnung dabei.
2. **Empfänger:** Kundendaten. Für Behörden die *Leitweg-ID* eintragen.
3. **Rechnung:** Nummer, Datum, Leistungsdatum oder -zeitraum, Fälligkeit, Zahlungsbedingungen, Profil.
4. **Positionen:** Bezeichnung, Menge, Einheit, Einzelpreis, USt-Kategorie und Satz. Die Summen erscheinen live.
5. **Gestaltung** (optional): Akzentfarbe, Einleitung, Schlusstext, Fußzeile. *PDF-Vorschau* (Strg+P) zeigt das Ergebnis.
6. **Prüfen & Export:** *Prüfen* (F5), dann *ZUGFeRD-PDF erstellen…* (Strg+E). Bei Fehlern wird nicht exportiert.

**Wiederkehrende Rechnungen, z. B. monatliche Wartung beim Stammkunden:**
1. Rechnung einmal vollständig ausfüllen.
2. *Vorlagen → Aktuelle Rechnung als Vorlage speichern…* (Strg+Umschalt+S) wählen und die Bausteine Absender, Empfänger, Positionen und Zahlung anhaken.
3. Ab dann *Aus Vorlage…* (Strg+Umschalt+N) → *Neue Rechnung daraus*. Nummer, Datum und Fälligkeit werden neu gesetzt.

| Gestaltung | Vorlagen verwalten |
|---|---|
| ![Gestaltung](docs/img/gui-gestaltung.png) | ![Vorlagen](docs/img/gui-vorlagen.png) |

Zum Ausprobieren: **Datei → Beispielrechnung laden**.

| Ergebnis (Sichtteil der PDF) | Rechnungssteller-Formular |
|---|---|
| ![Beispielrechnung](docs/img/beispiel-rechnung.png) | ![Formular](docs/img/gui-rechnungssteller.png) |

## Kommandozeile

```bash
autoferd sample                          # Beispiele auflisten
autoferd sample 0 -o rechnung.json       # Beispiel als JSON speichern
autoferd build rechnung.json -o rechnung.pdf [--xml rechnung.xml]
autoferd build rechnung.json --logo firmenlogo.png --logo-position left --logo-breite 40
autoferd validate rechnung.pdf           # ZUGFeRD-PDF prüfen (oder eine .json)
```

Vorlagen auf der Kommandozeile:

```bash
autoferd vorlage liste
autoferd vorlage speichern rechnung.json "Wartung Müller" --teile absender,empfaenger,positionen,zahlung --standard
autoferd vorlage anwenden "Wartung Müller" -o neue-rechnung.json --nummer RE-2027-0001
autoferd build rechnung.json --vorlage "Corporate Design"   # Bausteine vor dem Erzeugen übernehmen
autoferd vorlage export "Wartung Müller" -o wartung.vorlage.json   # bzw. import, loeschen, standard, zeigen
```

Gespeichert werden Vorlagen als `*.vorlage.json` im Benutzerordner:
- Windows: `%APPDATA%\AutoFERD\Vorlagen`
- macOS: `~/Library/Application Support/AutoFERD/Vorlagen`
- Linux: `~/.config/autoferd/vorlagen`

Mit `--ordner` oder der Umgebungsvariablen `AUTOFERD_VORLAGEN` lässt sich ein anderer Ordner wählen, z. B. ein Teamlaufwerk.

Exit-Codes: `0` = in Ordnung, `1` = Prüfung mit Fehlern, `2` = Erstellung wegen Fehlern abgebrochen.

## Was macht die PDF ZUGFeRD-konform?

| Anforderung | Umsetzung |
|---|---|
| Strukturierte Daten nach EN 16931 | `autoferd/cii.py`: UN/CEFACT CII D16B, Guideline-ID `urn:cen.eu:en16931:2017` bzw. XRechnung-CIUS |
| Dateiname im PDF | `factur-x.xml` (bzw. `xrechnung.xml` im Profil XRECHNUNG) |
| PDF/A-3 | `autoferd/pdfa.py`: `pdfaid:part=3`, `conformance=B`, sRGB-OutputIntent, alle Schriften eingebettet, /Info inhaltsgleich mit XMP |
| Factur-X-XMP | Extension-Schema für `urn:factur-x:pdfa:CrossIndustryDocument:invoice:1p0#` mit `DocumentType`, `DocumentFileName`, `Version`, `ConformanceLevel` |
| Einbettung | `/EmbeddedFiles` und `/AF` am Katalog, Filespec mit `/AFRelationship /Alternative`, MIME-Typ `text/xml` |
| Maßgeblicher Teil | Der XML-Teil (deutsches BMF-Schreiben). Der Sichtteil wird aus denselben Daten erzeugt und automatisch gegen das XML geprüft (Beträge, Steuerausweis, Hinweise, Positionen). |

### Externe Gegenprüfung mit Mustang

Ein **Prüfkatalog mit 24 Rechnungsvarianten** (`tests/variants.py`) deckt die typischen Geschäftsfälle ab:
- alle USt-Kategorien (S, Z, E, AE, K, G, O) und gemischte Sätze
- Gutschrift (381), Korrekturrechnung (384), Teilrechnung mit Anzahlung (326)
- Leistungszeitraum, Rundungsgrenzfälle, negative Positionen, mehrseitige Rechnungen
- Bar- und Kartenzahlung, XRechnung, Österreich mit drei Steuersätzen, Logo und Gestaltung

Jede Variante wird mit dem unabhängigen Validator **Mustang 2.26.0** geprüft. Ergebnis: **alle gültig, 0 Fehler, 0 Warnungen**.
- PDF/A-3b über **veraPDF**: konform, 0 Fehler bei rund 3.900 Prüfungen je Datei
- XML und Schematron: gültig, beim Profil XRECHNUNG inklusive der **KoSIT-Regeln (BR-DE)**

Eine Gegenprobe zeigt, dass die Prüfung greift: Eine XRechnung ohne Leitweg-ID wird mit **BR-DE-15** abgelehnt.

Diese Prüfung läuft bei jedem Push automatisch in der CI (Job *Externe Prüfung*). Die Prüfberichte stehen dort als Artefakt `mustang-pruefberichte` zum Download.

Eigene Dateien prüfen:

```bash
java -jar Mustang-CLI-2.26.0.jar --action validate --source rechnung.pdf
```

Mustang gibt es auf Maven Central unter `org.mustangproject:Mustang-CLI`.

## Grenzen der Version 0.1

- Nur die Währung **EUR**. Keine Nachlässe oder Zuschläge auf Beleg- bzw. Positionsebene.
- Logos nur als Rastergrafik. SVG und PDF bitte vorher als PNG exportieren. Das Logo erscheint nur im Briefkopf der ersten Seite.
- Profile EN 16931 und XRECHNUNG, noch **nicht EXTENDED**.
- Für den **österreichischen Bund** (e-rechnung.gv.at) ist ebInterface oder Peppol-UBL nötig. Dieser Export ist in Planung, siehe [Roadmap](docs/PLAN.md).
- Keine Steuer- oder Rechtsberatung. Die Verantwortung für den Rechnungsinhalt liegt beim Rechnungssteller.

## Projektstruktur

```
autoferd/
├── __main__.py     GUI-Start und CLI
├── model.py        Datenmodell, JSON
├── codes.py        Codelisten (Profile, Einheiten, USt-Kategorien, Länder …)
├── calc.py         Summenberechnung nach EN 16931
├── cii.py          XML-Erzeugung (CII D16B)
├── pdf_render.py   Sichtteil (ReportLab)
├── logo.py         Logo-Import und PDF/A-Normalisierung (Pillow)
├── design.py       Gestaltung: Farben, Platzhalter
├── branding.py     App-Symbol (PNG/ICO)
├── templates.py    Rechnungsvorlagen: Bausteine, Ablage, Import/Export
├── pdfa.py         PDF/A-3 + Einbettung (pikepdf)
├── validate.py     Pflichtangaben, XSD, Schematron, PDF-Prüfung
├── builder.py      Gesamtablauf
├── samples.py      Beispielrechnungen (fiktiv)
└── gui/            PySide6-Oberfläche, style.py (Design), Selbsttest --selftest
tests/
├── unit/           Module einzeln: Codelisten, Modell, Berechnung, XML, PDF, PDF/A, Prüfregeln, CLI
├── gui/            Oberfläche headless (Formulare, Positionstabelle, Hauptfenster, Selbsttest)
└── integration/    Ende-zu-Ende über die CLI und externe Prüfung mit Mustang
packaging/          PyInstaller-Spezifikation und Einstiegspunkte der EXE
.github/workflows/  ci.yml (Prüfung) und build-exe.yml (EXE-Build und Release)
docs/               Recherche, Plan, Bilder
```

## Entwicklung und Tests

```bash
pip install -e ".[dev]"
pytest                         # alle Tests; GUI läuft headless (QT_QPA_PLATFORM=offscreen)
pytest tests/unit              # nur Unit-Tests
pytest -m "not gui"            # ohne Oberfläche
pytest --cov                   # mit Abdeckungsbericht
ruff check .                   # Lint
MUSTANG_JAR=/pfad/Mustang-CLI-2.26.0.jar pytest -m mustang   # externe Prüfung (Java nötig)
```

Die Suite umfasst rund 650 Tests bei etwa 94 % Zweigabdeckung. Dazu gehören der Prüfkatalog (24 Varianten, Konsistenz von PDF und XML), tabellengesteuerte Tests für jede Prüfregel, Vorlagen- und Gestaltungstests, Logo-Tests für alle Bildformate und Farbmodelle, Strukturtests des XML per XPath, viele XSD-Varianten optionaler Felder, PDF/A-Metadaten, Textinhalt des Sichtteils und GUI-Bedienabläufe.

### GitHub Actions

| Workflow | Auslöser | Inhalt |
|---|---|---|
| **CI** (`ci.yml`) | jeder Push und Pull Request | Lint (ruff), Tests auf Ubuntu mit Python 3.10–3.13 sowie auf Windows und macOS, Coverage, externe Prüfung aller 24 Katalog-Varianten mit Mustang/veraPDF (0 Fehler, 0 Warnungen verlangt) |
| **Build EXE** (`build-exe.yml`) | jeder Push, Tags `v*`, manuell | PyInstaller-Build für Windows (`.exe`) und Linux. Jedes Programm wird getestet: CLI erzeugt und prüft eine Rechnung, GUI-Selbsttest. Danach Upload als Artefakt. Bei Tags zusätzlich die vollständige CI und ein GitHub-Release. |

### EXE lokal bauen

```bash
pip install -e ".[build]"
pyinstaller packaging/autoferd.spec --noconfirm --clean
dist/autoferd-cli --version
dist/AutoFERD --selftest test.pdf   # schreibt test.pdf und test.pdf.log; Exit-Code 0 = OK
```
