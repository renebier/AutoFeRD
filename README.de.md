# AutoFERD – E-Rechnungen nach ZUGFeRD, Factur-X und XRechnung kostenlos erstellen

[![CI](https://github.com/renebier/AutoFeRD/actions/workflows/ci.yml/badge.svg)](https://github.com/renebier/AutoFeRD/actions/workflows/ci.yml)
[![Build EXE](https://github.com/renebier/AutoFeRD/actions/workflows/build-exe.yml/badge.svg)](https://github.com/renebier/AutoFeRD/actions/workflows/build-exe.yml)
[![Lizenz: MIT](https://img.shields.io/badge/Lizenz-MIT-blue.svg)](LICENSE)

🇬🇧 **[English README](README.md)**

**AutoFERD ist ein kostenloses Open-Source-Programm für E-Rechnungen.** Man trägt die
Rechnungsdaten in ein Formular ein und erhält eine **ZUGFeRD-PDF**: ein PDF/A-3-Dokument mit
lesbarem Rechnungslayout und eingebetteter XML-Datei (`factur-x.xml`) nach **EN 16931**.
Damit erfüllt die Rechnung die **E-Rechnungspflicht** in Deutschland (Empfang seit 2025,
Versand ab 2027/2028), eignet sich als **XRechnung** für Behörden und wird in Österreich und
im übrigen Euro-Raum angenommen.

- ✅ **ZUGFeRD 2.5.2 = Factur-X 1.09.2**, Profile **EN 16931** und **XRECHNUNG 3.0**
- ✅ **Prüfung vor dem Export**: Pflichtangaben (Deutschland, Österreich, XRechnung), XSD und EN-16931-Schematron
- ✅ **PDF/A-3b** mit veraPDF geprüft, XML mit den KoSIT-Regeln – 0 Fehler, 0 Warnungen bei 42 Testrechnungen
- ✅ läuft **offline** unter Windows, macOS und Linux – ohne Konto, ohne Cloud
- ✅ Oberfläche auf Deutsch und Englisch, Rechnungen auf Deutsch oder Englisch
- ✅ [MIT-Lizenz](LICENSE) – auch für die gewerbliche Nutzung kostenlos

![AutoFERD – Positionserfassung mit Live-Summen](docs/img/de/gui-allowances.png)

## Funktionen

- **Rechnungsarten:** Rechnung, Teilrechnung, Anzahlungsrechnung, Korrekturrechnung und Gutschrift/Storno mit Bezug auf die ursprüngliche Rechnung
- **Schlussrechnung mit Anzahlungen:** Anzahlungs-/Abschlagsrechnungen mit Datum, Zahlungsdatum, Netto und USt eintragen – sie werden abgezogen, als „Geleistete Anzahlungen“ aufgeführt und im XML referenziert
- **Preis je Basismenge** (z. B. 25 % einer Vertragssumme: Menge 25, Einheit Prozent, Preis je 100)
- **Alle USt-Kategorien:** S (Normal-/ermäßigter Satz), Z (Nullsatz), E (z. B. **Kleinunternehmer § 19 UStG**), AE (**Reverse Charge**), K (innergemeinschaftliche Lieferung), G (Ausfuhr), O (nicht steuerbar) – mit den vorgeschriebenen Hinweisen und VATEX-Codes
- **Steuerausweis exakt nach XML:** Umsatzsteuer erscheint nur bei den Kategorien S und Z, sonst nur der Pflichthinweis
- **Nachlässe und Zuschläge je Position** (z. B. „10 % Mengenrabatt“, prozentual oder als Betrag) und **auf Belegebene** (Rabatt, Versand, Verpackung) mit korrekter USt-Aufteilung
- **Standard-Steuersatz** (z. B. 7 % für Bücher) für neue Positionen, per Klick auf alle Positionen anwendbar und in Vorlagen gespeichert
- **Skonto** in der strukturierten XRechnung-Syntax `#SKONTO#`
- **Zahlungsarten:** SEPA-Überweisung mit **GiroCode** (QR-Code für Banking-Apps), **SEPA-Lastschrift** mit Mandatsreferenz und Gläubiger-ID, bar, Karte
- **Firmenangaben nach Gesellschaftsrecht:** Geschäftsführung bzw. Vorstand, Registergericht, Aufsichtsratsvorsitz – in der Fußzeile oder per Häkchen als Block oben, auch im XML (BT-33); Warnung, wenn sie bei GmbH, UG, AG, KG, e.K. … fehlen
- **Nichts wird abgeschnitten:** lange Namen, Adressen, Referenzen und Fußzeilen werden umbrochen, die Fußzeile wächst mit
- **Abweichende Lieferanschrift**, Leistungsdatum oder -zeitraum, Bestell-, Vertrags- und Käuferreferenz (Leitweg-ID), Anzahlungen
- **Rechnungssprache Deutsch oder Englisch**, unabhängig von der Sprache der Oberfläche
- **Vorlagen** für wiederkehrende Rechnungen, **Standardvorlage**, Import/Export
- **Firmenlogo** und **Gestaltung** (Akzentfarbe, Einleitung, Schlusstext, Fußzeile, Platzhalter wie `{customer}`)
- **Dreistufige Prüfung** mit verständlichen Meldungen; Doppelklick springt zum Feld. Auch fremde ZUGFeRD-PDFs lassen sich prüfen.
- **Kommandozeile** für Automatisierung

| Rechnung (Sichtteil der PDF) | Prüfung |
|---|---|
| ![Beispielrechnung](docs/img/de/sample-invoice.png) | ![Prüfung](docs/img/de/gui-check.png) |

| Schlussrechnung mit Anzahlungen | Anzahlungen im Formular |
|---|---|
| ![Schlussrechnung](docs/img/de/sample-final-invoice.png) | ![Anzahlungen](docs/img/de/gui-final-invoice.png) |

## Herunterladen

Ohne Python: Die GitHub Action **Build EXE** erzeugt bei jedem Push `AutoFERD.exe` (Oberfläche) und `autoferd-cli.exe` (Kommandozeile) und testet beide. Download unter *Actions → Build EXE → letzter erfolgreicher Lauf → Artifacts*, für Versionen unter **Releases**. Die EXE ist nicht signiert; Windows SmartScreen kann beim ersten Start warnen (*Weitere Informationen → Trotzdem ausführen*).

## Installation aus dem Quellcode

```bash
git clone https://github.com/renebier/AutoFeRD.git
cd AutoFERD
python -m venv .venv
# Windows: .venv\Scripts\activate   ·   macOS/Linux: source .venv/bin/activate
pip install -e ".[schematron]"
autoferd
```

Die Oberfläche startet in der Systemsprache. Umschalten unter **Einstellungen → Sprache der Oberfläche** oder mit `AUTOFERD_LANG=de`.

## Erste Schritte

1. **Rechnungssteller:** eigene Firmen- und Bankdaten, optional ein Logo. Einmal *Als Vorlage speichern…* mit *Für neue Rechnungen als Standard verwenden* – dann ist alles bei jeder neuen Rechnung vorbefüllt.
2. **Empfänger:** Kundendaten, bei Behörden die **Leitweg-ID**, bei Lastschrift das Mandat, ggf. eine abweichende Lieferanschrift.
3. **Rechnung:** Nummer, Datum, Leistungsdatum, Profil, Rechnungssprache, Zahlungsbedingungen, Skonto.
4. **Positionen:** Standard-Steuersatz wählen, dann Menge, Einheit, Preis, USt-Kategorie; Nachlass/Zuschlag je Position (Spalte *Nachlass/Zuschlag*) und auf Belegebene. Die Summen erscheinen live.
5. **Gestaltung:** Farbe, Texte, GiroCode; *PDF-Vorschau* (Strg+P).
6. **Prüfen & Export:** *Prüfen* (F5), dann *ZUGFeRD-PDF erstellen…* (Strg+E).

## Kommandozeile

```bash
autoferd --lang de sample 0 -o rechnung.json
autoferd build rechnung.json -o rechnung.pdf
autoferd validate rechnung.pdf
autoferd template save rechnung.json "Wartung" --parts seller,buyer,items,payment --default
autoferd template apply "Wartung" -o neue-rechnung.json --number RE-2027-0001
```

Die deutschen Befehle der Vorabversion (`autoferd vorlage liste|speichern|anwenden …`) funktionieren weiterhin.

## Grenzen

- nur **EUR**
- Profile EN 16931 und XRECHNUNG (noch nicht EXTENDED)
- für den **österreichischen Bund** (e-rechnung.gv.at) ist ebInterface oder Peppol-UBL nötig – Export geplant, siehe [Roadmap](docs/ROADMAP.md)
- Versand, GoBD-Archivierung und Buchhaltung übernimmt AutoFERD nicht
- **keine Steuer- oder Rechtsberatung**

## Weitere Dokumentation

- [docs/RESEARCH.de.md](docs/RESEARCH.de.md) – Recherche: ZUGFeRD, Rechtslage Deutschland und Österreich, Euro-Raum
- [docs/INVOICE-REQUIREMENTS.md](docs/INVOICE-REQUIREMENTS.md) – Pflichtangaben und Abdeckung (Englisch)
- [CONTRIBUTING.md](CONTRIBUTING.md) – Mitmachen (Englisch); Übersetzungen in [`autoferd/locale_de.py`](autoferd/locale_de.py)

## Lizenz

[MIT](LICENSE). Mitgelieferte Fremdkomponenten: [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
AutoFERD ist ein unabhängiges Projekt und steht in keiner Verbindung zu FeRD, FNFE-MPE oder KoSIT.
