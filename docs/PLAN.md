# AutoFERD – Projektplan

**Ziel:** Ein Python-Programm mit grafischer Oberfläche. Man trägt dort Rechnungsdaten ein, und das Programm erzeugt daraus eine **ZUGFeRD-konforme PDF**: PDF/A-3 mit eingebettetem XML in UN/CEFACT CII. Der fachliche Hintergrund steht in [RECHERCHE.md](RECHERCHE.md).

## Technische Entscheidungen

| Thema | Entscheidung | Begründung |
|---|---|---|
| Sprache | Python ≥ 3.10 | Vorgabe |
| GUI | **PySide6 (Qt 6)** | Läuft unter Windows, macOS und Linux und ist per `pip` installierbar. Gute Formular- und Tabellen-Widgets. Läuft headless (`offscreen`), damit sich die GUI testen lässt. |
| PDF-Sichtteil | **ReportLab** mit eingebetteter TrueType-Schrift (Bitstream Vera, wird mit ReportLab ausgeliefert) | PDF/A verlangt eingebettete Schriften. Die Schrift enthält €, Umlaute und §. |
| PDF/A-3 und Einbettung | **pikepdf**, eigene Implementierung | Volle Kontrolle über XMP inkl. Factur-X-Extension-Schema, OutputIntent (sRGB), `/AF` und `AFRelationship` |
| XML | eigener Generator mit **lxml** | Transparent und prüfbar. Profile: **EN 16931** (Standard) und **XRECHNUNG** |
| Schemas | XSD und Schematron aus dem Paket **factur-x** (Factur-X 1.09.2 = ZUGFeRD 2.5.2) | Offizielle, aktuelle Prüfartefakte |
| Schematron | **saxonche** (XSLT 2/3), optional | Prüft die EN-16931-Geschäftsregeln (BR-…) direkt in Python |
| Beträge | `decimal.Decimal`, kaufmännisch gerundet (ROUND_HALF_UP) | Keine Gleitkommafehler, Rundung nach EN 16931 |
| Datenablage | Rechnungen als JSON-Datei, Absenderdaten als Vorlage im Benutzerprofil | Einfach, versionierbar |

## Architektur

```
autoferd/
├── __main__.py      Start: GUI (Standard) oder CLI (build / validate)
├── model.py         Datenmodell (Dataclasses), JSON laden/speichern
├── codes.py         Codelisten: Einheiten, USt-Kategorien, Zahlungsarten, Länder …
├── calc.py          Summenberechnung nach EN 16931 (Positionen, USt-Aufschlüsselung)
├── cii.py           XML-Erzeugung (CII D16B) für EN 16931 / XRECHNUNG
├── pdf_render.py    Sichtteil der Rechnung (ReportLab)
├── pdfa.py          PDF/A-3b, XMP-Metadaten, Einbettung factur-x.xml
├── validate.py      Pflichtfelder (DE/AT), XSD, Schematron
├── builder.py       Gesamtablauf: Modell → XML → PDF → ZUGFeRD-PDF
└── gui/             PySide6-Oberfläche
tests/               pytest (Berechnung, XML, PDF, GUI headless)
```

**Ablauf:** GUI-Formular → `Invoice`-Modell → Prüfung → `cii.py` (XML) → XSD/Schematron → `pdf_render.py` (PDF) → `pdfa.py` (PDF/A-3 + XML) → Datei.

## GUI-Aufbau

Hauptfenster mit Registerkarten:

1. **Rechnungssteller:** Firma, Ansprechpartner, Anschrift, Land, USt-IdNr./UID, Steuernummer, E-Mail, Telefon, Bankverbindung (IBAN, BIC). Lässt sich als Vorlage speichern.
2. **Empfänger:** Firma, Anschrift, Land, USt-IdNr./UID, E-Mail, Käuferreferenz bzw. Leitweg-ID, Bestellnummer.
3. **Rechnung:** Nummer, Art (Rechnung, Gutschrift, Korrektur), Rechnungsdatum, Leistungsdatum oder -zeitraum, Fälligkeit, Währung, Zahlungsbedingungen, Bemerkung, **Profil** (EN 16931 / XRECHNUNG).
4. **Positionen:** Tabelle mit Bezeichnung, Menge, Einheit, Einzelpreis netto, USt-Kategorie und Satz. Der Nettobetrag wird berechnet. Positionen lassen sich hinzufügen, löschen und verschieben. Bei Befreiung oder Reverse Charge gibt es ein Feld für den Befreiungsgrund.
5. **Prüfen & Export:** Prüfergebnis als Liste (Fehler und Warnungen), Buttons „Prüfen“, „ZUGFeRD-PDF erstellen“ und „XML exportieren“.

Unten werden Netto, USt und Brutto live angezeigt. Das Menü enthält Neu, Öffnen, Speichern (JSON), Vorlagen (speichern, anwenden, verwalten) und Beispielrechnung laden. Eine sechste Registerkarte „Gestaltung“ steuert Farbe und Texte.

## Phasen

### Phase 1 – MVP (Version 0.1)
- [x] Recherche und Plan
- [x] Datenmodell, Codelisten und Berechnung
- [x] CII-XML für **EN 16931** und **XRECHNUNG** (XRechnung 3.0)
- [x] USt-Kategorien S, Z, E, AE (Reverse Charge), K (innergemeinschaftlich), G (Export), O (nicht steuerbar). Kleinunternehmer über E mit Befreiungsgrund.
- [x] PDF-Sichtteil und PDF/A-3b mit `factur-x.xml` bzw. `xrechnung.xml`
- [x] Prüfung: Pflichtfelder (DE und AT, z. B. UID des Empfängers über 10.000 €), XSD, EN-16931-Schematron
- [x] GUI mit allen Registerkarten, JSON speichern und laden, Absender-Vorlage
- [x] CLI: `autoferd build rechnung.json -o rechnung.pdf`, `autoferd validate datei.pdf`
- [x] Test-Suite (rund 650 Tests: unit, gui, integration; etwa 94 % Abdeckung)
- [x] Prüfkatalog mit 24 Varianten: intern (XSD, Schematron, Konsistenz PDF↔XML) und extern (Mustang/veraPDF, 0 Fehler/0 Warnungen)
- [x] Steuerausweis im Sichtteil exakt nach USt-Kategorie des XML (USt nur bei S/Z)
- [x] Überarbeitete Oberfläche (Kopfbanner, Karten, Symbole, App-Icon)
- [x] Gegenprüfung mit dem externen Validator **Mustang 2.26.0**: PDF/A-3b über veraPDF konform, XML und Schematron (inkl. XRechnung/BR-DE) gültig
- [x] GitHub Actions: CI (Lint, Tests auf Linux/Windows/macOS, Mustang) und EXE-Build (PyInstaller, getestete Artefakte, Release bei Tags)

### Phase 2 – Ausbau
- Nachlässe und Zuschläge auf Beleg- und Positionsebene (BG-20/21, BG-27/28)
- Gutschrift und Korrekturrechnung mit Bezug auf die Vorrechnung (BT-25)
- Profil **EXTENDED**, Unterpositionen (ZUGFeRD 2.4+)
- [x] Eigenes Firmenlogo im Briefkopf (links/rechts, Breite, PDF/A-taugliche Umwandlung, Vorlage, CLI `--logo`)
- [x] Rechnungsvorlagen (Bausteine, Standardvorlage, Import/Export, CLI) und Gestaltung (Akzentfarbe, Einleitung, Schlusstext, Fußzeile, Platzhalter)
- Kunden- und Artikelstamm (automatische Rechnungsnummern-Vorschläge sind vorhanden)
- Rechnungsbegründende Anlagen (BG-24)
- Import bestehender ZUGFeRD- und XRechnung-Dateien
- Export als XRechnung-UBL bzw. Peppol BIS und als ebInterface (österreichischer Bund)

### Phase 3 – Verteilung
- [x] Einzeldatei-EXE (PyInstaller) für Windows und Linux über GitHub Actions
- Code-Signatur der EXE, Installer (MSI), macOS-App-Bundle
- Mehrsprachigkeit (DE/EN)
- Umstellung auf ZUGFeRD 3.0 und EN 16931-1:2026, sobald veröffentlicht (geplant 2027)
