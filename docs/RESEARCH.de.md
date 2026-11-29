# AutoFERD – Recherche: ZUGFeRD und E-Rechnung

> 🇬🇧 English version: [RESEARCH.md](RESEARCH.md)

**Wissensbasis zu ZUGFeRD und zur E-Rechnung in Deutschland, Österreich und dem Euro-Raum**

> **Stand:** 27. November 2026
> **Hinweis:** Diese Zusammenstellung ist eine Recherche, **keine Rechts- oder Steuerberatung**. Gesetzeslage, BMF-Schreiben und Standards ändern sich laufend. Vor verbindlichen Entscheidungen bitte die verlinkten Primärquellen prüfen und ggf. Steuerberatung hinzuziehen. Termine und Formate anderer Länder stammen teils aus Sekundärquellen, die sich widersprechen. Solche Stellen sind mit ⚠️ markiert.

---

## Inhaltsverzeichnis

1. [Kurzfassung](#1-kurzfassung)
2. [Grundbegriffe](#2-grundbegriffe)
3. [ZUGFeRD im Detail](#3-zugferd-im-detail)
4. [Deutschland: Rechtslage zur E-Rechnung](#4-deutschland-rechtslage-zur-e-rechnung)
5. [Österreich: Rechtslage zur E-Rechnung](#5-österreich-rechtslage-zur-e-rechnung)
6. [Vergleich Deutschland – Österreich](#6-vergleich-deutschland--österreich)
7. [Gelten ZUGFeRD-Rechnungen in Österreich? Der Abgleich](#7-gelten-zugferd-rechnungen-in-österreich-der-abgleich)
8. [ZUGFeRD im Euro-Handelsraum](#8-zugferd-im-euro-handelsraum)
9. [Praxis-Checkliste](#9-praxis-checkliste)
10. [Quellen](#10-quellen)

---

## 1. Kurzfassung

| Frage | Antwort (Stand 11/2026) |
|---|---|
| Was ist ZUGFeRD? | Ein **hybrides E-Rechnungsformat**: PDF/A-3 (für Menschen lesbar) mit eingebetteter XML-Datei (für Maschinen) in der Syntax **UN/CEFACT CII D16B**. Herausgeber ist das Forum elektronische Rechnung Deutschland (**FeRD**). Technisch identisch mit dem französischen **Factur-X**. |
| Aktuelle Version | **ZUGFeRD 2.5.2** (= Factur-X 1.09.2), gültig seit 01.09.2026. **ZUGFeRD 3.0** ist für Frühjahr 2027 angekündigt (Anpassung an EN 16931-1:2026). |
| Gilt ZUGFeRD als E-Rechnung in DE? | **Ja**, ab Version 2.0.1 und in allen Profilen **außer MINIMUM und BASIC WL**. |
| Pflicht in DE | **Empfang** seit 01.01.2025 für alle inländischen Unternehmen. **Ausstellung**: ab 01.01.2027 bei mehr als 800.000 € Vorjahresumsatz, ab **01.01.2028 für alle** inländischen B2B-Umsätze. |
| Pflicht in AT | **Keine allgemeine B2B-Pflicht.** Nur Rechnungen an den **Bund** müssen seit 01.01.2014 strukturiert sein (ebInterface oder Peppol). Ein Datum für eine B2B-Pflicht steht noch nicht fest. |
| Gilt ZUGFeRD in AT? | **B2B: Ja.** Österreich schreibt kein Format vor. Elektronische Rechnungen sind mit (auch stillschweigender) Zustimmung des Empfängers gültig, wenn die österreichischen Rechnungsmerkmale enthalten sind. **An den Bund: Nein**, nicht direkt. Dort ist ebInterface oder Peppol BIS (UBL) nötig, eine Konvertierung ist möglich. |
| Euro-Raum | ZUGFeRD erfüllt mit EN-16931-konformem Profil die **europäische Norm EN 16931** in einer der **zwei EU-weit anerkannten Syntaxen** (CII). Daraus folgt: **grundsätzlich überall verwendbar**, aber nicht überall direkt einsetzbar. Länder mit eigener Pflichtplattform (z. B. IT, BE, HR, GR, ab 09/2026 FR) verlangen Übermittlung über ihren Kanal und teils ein anderes Format (UBL, FatturaPA). Für **innergemeinschaftliche B2B-Umsätze ab 01.07.2030** (ViDA) ist EN 16931 der Standard, und ZUGFeRD-XML ist darauf ausgerichtet. |

---

## 2. Grundbegriffe

| Begriff | Bedeutung |
|---|---|
| **E-Rechnung** (DE, § 14 Abs. 1 UStG) | Rechnung in einem **strukturierten elektronischen Format**, das eine elektronische Verarbeitung ermöglicht und der **EN 16931** entspricht. Ein reines PDF, ein Scan oder ein Foto ist **keine** E-Rechnung, sondern eine „sonstige Rechnung“. |
| **EN 16931** | Europäische Norm für die elektronische Rechnungsstellung. Teil 1 enthält das **semantische Datenmodell** der Kernrechnung mit Business Terms (BT-x) und Business Groups (BG-x). **EN 16931-1:2026** ist die überarbeitete Fassung: von CEN am 13.02.2026 angenommen, Definitive Text vom 18.03.2026. Sie ist auf B2B und ViDA ausgerichtet. Die Fassung von 2017 gilt während einer Übergangszeit weiter als konform. |
| **Syntaxen** | Laut Durchführungsbeschluss (EU) 2017/1870 sind genau zwei Syntaxen zulässig: **UBL 2.1** (ISO/IEC 19845:2015) und **UN/CEFACT CII D16B**. ZUGFeRD und Factur-X nutzen **CII**. |
| **CIUS** | *Core Invoice Usage Specification*: nationale oder sektorale Einschränkung der EN 16931 (z. B. XRechnung). |
| **Extension** | Erweiterung über die EN 16931 hinaus (z. B. ZUGFeRD-Profil EXTENDED). |
| **ZUGFeRD** | „Zentraler User Guide des Forums elektronische Rechnung Deutschland“. Hybrides Format, herausgegeben von FeRD (bei der AWV), gemeinsam mit der französischen FNFE-MPE (dort als **Factur-X**). |
| **XRechnung** | Reines XML-Format (UBL oder CII) als CIUS der EN 16931. Herausgeber ist die **KoSIT**. Standard für öffentliche Auftraggeber in DE. Aktuell **XRechnung 3.0.x** (Bundle 3.0.2 vom 31.08.2026). **XRechnung 4.0** auf Basis der EN 16931-1:2026 liegt seit Oktober 2026 als Pre-Release vor, die finale Fassung wird für 2027 erwartet. |
| **Peppol** | Europäisches Netzwerk für den Austausch von E-Rechnungen. Das Format **Peppol BIS Billing 3.0** basiert praktisch auf **UBL**. |
| **ebInterface** | Österreichischer XML-Rechnungsstandard (AUSTRIAPRO/WKÖ), aktuell 6.1. Für **ebInterface 7.0** ist eine Syntaxbindung an EN 16931 geplant. |

---

## 3. ZUGFeRD im Detail

### 3.1 Aufbau (Hybridformat)

```
┌──────────────────────────────────────────────┐
│ PDF/A-3 (Archivformat, menschenlesbar)       │
│  ├─ Sichtteil: klassisches Rechnungslayout   │
│  ├─ XMP-Metadaten: Profil, Version, Dateiname│
│  └─ eingebettete Datei (Embedded File)       │
│      └─ factur-x.xml  (UN/CEFACT CII D16B)   │
│         bzw. xrechnung.xml (Profil XRECHNUNG)│
└──────────────────────────────────────────────┘
```

- **Container:** PDF/A-3 (Teil 3 erlaubt eingebettete Dateien beliebigen Typs). Die Beziehung der XML zum PDF wird über `AFRelationship` angegeben.
- **Datenteil:** XML in der **CII-Syntax** (Cross Industry Invoice, D16B). Das ist eine der beiden EN-16931-Syntaxen.
- **Dateiname der XML:** seit ZUGFeRD 2.1 einheitlich `factur-x.xml`, im Profil XRECHNUNG `xrechnung.xml`. Historisch hieß sie `ZUGFeRD-invoice.xml` (1.0) bzw. `zugferd-invoice.xml` (2.0).
- **Rechtlich maßgeblich (DE):** Der **strukturierte XML-Teil**. Laut zweitem BMF-Schreiben (15.10.2025) müssen **alle umsatzsteuerlichen Pflichtangaben im strukturierten Teil** stehen. Der PDF-Teil ist eine Lesehilfe. Er ist nur dann aufzubewahren, wenn er zusätzliche, steuerlich relevante Informationen enthält.
- **Factur-X = ZUGFeRD:** Beide Namen bezeichnen dieselbe Spezifikation, die FeRD und FNFE-MPE gemeinsam pflegen. Eine Factur-X-Datei ist eine gültige ZUGFeRD-Datei und umgekehrt.

### 3.2 Versionen

| ZUGFeRD | Factur-X | Veröffentlicht / gültig | Wesentliches |
|---|---|---|---|
| 1.0 | – | 2014 | Erste Fassung, **nicht** EN-16931-konform und daher für die deutsche E-Rechnungspflicht **nicht zulässig** |
| 2.0 / **2.0.1** | 1.0 | 2019 | EN-16931-konform, deutsch-französische Harmonisierung. **2.0.1 ist die Mindestversion für die deutsche E-Rechnung** |
| 2.1 / 2.1.1 | 1.0.05 | 2020 | Neues Profil **XRECHNUNG** |
| 2.2 | 1.0.06 | 2022 | Pflege, Codelisten |
| 2.3 / 2.3.x | 1.07 | 2024 | Anpassungen für die deutsche B2B-Pflicht |
| 2.4 | 1.08 | veröffentlicht 04.12.2025, gültig ab 15.01.2026 | **Unterpositionen mit Zwischensummen** (Sub-Lines), maschinenlesbares Datum in der Validierung, neue Beispiele |
| 2.5 | 1.09 | veröffentlicht 10.06.2026, empfohlen ab 01.07.2026 | Pflicht-Updates der EN-16931-Codelisten, **neue EXTENDED-Elemente für die französische B2B-Pflicht**, vorbereitende Änderungen |
| **2.5.2** | **1.09.2** | veröffentlicht 04.08.2026, **gültig ab 01.09.2026** | **aktuelle Version** |
| 3.0 (geplant) | – | angekündigt für Frühjahr 2027 | Vollständige Ausrichtung auf **EN 16931-1:2026** |

Neue Versionen sind laut FeRD **abwärtskompatibel**. Für Empfänger ist entscheidend, dass sie mehrere Versionen verarbeiten können.

### 3.3 Profile

| Profil | Inhalt | E-Rechnung nach dt. UStG? | Typischer Einsatz |
|---|---|---|---|
| **MINIMUM** | Nur Kopfdaten und Summen (Buchungshilfe) | ❌ **Nein** | In FR für bestimmte Zwecke, in DE nur ergänzend |
| **BASIC WL** („without lines“) | Kopf und Summen, keine Positionen | ❌ **Nein** | Buchungshilfe |
| **BASIC** | Kopf und einfache Positionen (Teilmenge der EN 16931) | ✅ Ja | Einfache Rechnungen |
| **EN 16931** (früher COMFORT) | Vollständige Kernrechnung nach EN 16931 | ✅ Ja | **Empfohlener Standard für B2B** |
| **EXTENDED** | EN 16931 plus Erweiterungen (z. B. mehrere Lieferorte, Unterpositionen, Branchenangaben) | ✅ Ja | Komplexe B2B-Szenarien, Industrie, FR-B2B |
| **XRECHNUNG** | XRechnung (CII) als ZUGFeRD-PDF | ✅ Ja | **Öffentliche Auftraggeber in DE** (z. B. ZRE/OZG-RE des Bundes) |

> Für Deutschland gilt: Alle Profile **ab BASIC** sind zulässig. MINIMUM und BASIC WL enthalten nicht alle Pflichtangaben im strukturierten Teil.

---

## 4. Deutschland: Rechtslage zur E-Rechnung

### 4.1 Rechtsgrundlagen

| Norm / Dokument | Inhalt |
|---|---|
| **Wachstumschancengesetz** (2024) | Neufassung von **§ 14 UStG**: Definition der E-Rechnung, Pflicht für inländische B2B-Umsätze, Übergangsregeln in **§ 27 Abs. 38 UStG** |
| **§ 33 UStDV** | Kleinbetragsrechnungen bis **250 €** brutto (von der E-Rechnungspflicht ausgenommen) |
| **§ 34 UStDV** | Fahrausweise (ausgenommen) |
| **§ 34a UStDV** | Kleinunternehmer nach § 19 UStG müssen keine E-Rechnung ausstellen |
| **1. BMF-Schreiben** vom 15.10.2024 | Grundlegende Anwendungsfragen (Formate, Empfang, Übergang, Archivierung) |
| **2. BMF-Schreiben** vom 15.10.2025 | Änderung des 1. Schreibens und **Anpassung des UStAE** (u. a. A 14.1, A 14.3 Gutschriften, A 14.4 Lesbarkeit, A 14.5 Pflichtangaben im strukturierten Teil), **Fehlerkategorien** (Formatfehler, Verstöße gegen Geschäftsregeln, inhaltliche Fehler), Klarstellung zu Kleinunternehmern |
| **3. BMF-Schreiben** vom 15.10.2026 | Weitere Praxisfragen, **Leistungsbeschreibung im strukturierten Datensatz** (besonders relevant für die Bauwirtschaft), Übergangslösung 2027, keine Ordnungswidrigkeit bei Ausstellung einer sonstigen Rechnung trotz Pflicht |
| **GoBD**, § 14b UStG, § 147 AO | Aufbewahrung und Archivierung |
| **E-Rechnungsgesetz / ERechV** (Bund) und Landesrecht | Pflicht-E-Rechnung an öffentliche Auftraggeber (B2G) |

### 4.2 Wer ist betroffen?

**Pflicht:** Umsätze zwischen Unternehmern (B2B), bei denen **sowohl der leistende Unternehmer als auch der Leistungsempfänger im Inland ansässig** sind. Ansässigkeit ergibt sich aus Sitz, Geschäftsleitung oder einer am Umsatz beteiligten Betriebsstätte. **Eine bloße deutsche USt-Registrierung begründet keine Ansässigkeit.**

**Nicht betroffen:**
- Leistungen an **Privatpersonen** (B2C)
- Leistungen an **im Ausland ansässige** Unternehmer, also auch Kunden in **Österreich**
- **Kleinbetragsrechnungen** bis 250 € brutto (§ 33 UStDV)
- **Fahrausweise** (§ 34 UStDV)
- Bestimmte **steuerfreie Leistungen** nach § 4 Nr. 8 bis 29 UStG
- **Kleinunternehmer** (§ 19 UStG; Grenzen seit 2025: 25.000 € Vorjahr / 100.000 € laufendes Jahr) müssen keine E-Rechnung **ausstellen**, aber **empfangen** können.

### 4.3 Zeitplan

| Zeitraum | Ausstellung | Empfang |
|---|---|---|
| **01.01.2025 – 31.12.2026** | E-Rechnung möglich. Sonstige Rechnungen sind weiter zulässig: Papier, andere elektronische Formate wie PDF nur mit Zustimmung des Empfängers | **Pflicht für alle** inländischen Unternehmer. Ein **E-Mail-Postfach genügt** |
| **01.01.2027 – 31.12.2027** | **Pflicht bei mehr als 800.000 € Vorjahresumsatz.** Bis 800.000 € sind sonstige Rechnungen noch zulässig. EDI-Verfahren sind mit Zustimmung bis Ende 2027 für alle zulässig | Pflicht |
| **ab 01.01.2028** | **E-Rechnung für alle inländischen B2B-Umsätze** | Pflicht |

**Nichtbeanstandung:** Bis zum 31.12.2026 ausgestellte E-Rechnungen, die den BMF-Schreiben von 2024 und 2025 entsprechen, aber nicht allen neuen Anforderungen des dritten Schreibens, werden nicht beanstandet. Das gilt auch für den Vorsteuerabzug.

**Übergangslösung 2027 (3. BMF-Schreiben):** XRechnung und ZUGFeRD bieten für einige Fälle noch keine passenden Strukturen. Für 2027 lässt das BMF deshalb zu, dass im strukturierten Teil **nach Steuersätzen aufgeschlüsselte Summen** statt einer vollständigen Einzelpositionierung stehen. Das detaillierte Leistungsverzeichnis kann ergänzend übermittelt werden, z. B. als GAEB-Datei im Bau. Wie lange diese Erleichterung gilt, ist offen.

### 4.4 Zulässige Formate

1. **XRechnung** (UBL oder CII)
2. **ZUGFeRD ab Version 2.0.1**, alle Profile außer MINIMUM und BASIC WL. Damit ist auch **Factur-X** zulässig.
3. Andere **EN-16931-konforme** Formate, z. B. **Peppol BIS Billing 3.0**
4. **Andere strukturierte Formate** (z. B. EDIFACT/EDI) nur nach **Vereinbarung** zwischen den Parteien. Voraussetzung: Die Pflichtangaben lassen sich richtig und vollständig in ein EN-16931-kompatibles Format extrahieren (§ 14 Abs. 1 Satz 6 Nr. 2 UStG).

**Übermittlung:** frei wählbar, z. B. E-Mail-Anhang, Download-Portal, Peppol oder API. Für die **E-Rechnung** braucht es **keine Zustimmung** des Empfängers. Für **sonstige Rechnungen** in elektronischer Form (PDF) ist die Zustimmung weiterhin nötig.

### 4.5 Pflichtangaben (§ 14 Abs. 4 UStG)

Bei einer E-Rechnung müssen sie im **strukturierten Teil** stehen.

1. Vollständiger Name und Anschrift des **leistenden Unternehmers** und des **Leistungsempfängers**
2. **Steuernummer** oder **USt-IdNr.** des leistenden Unternehmers
3. **Ausstellungsdatum**
4. Fortlaufende, einmalige **Rechnungsnummer**
5. **Menge und Art** der gelieferten Gegenstände bzw. **Umfang und Art** der Leistung
6. **Zeitpunkt** der Lieferung bzw. Leistung
7. **Entgelt**, nach Steuersätzen und Steuerbefreiungen aufgeschlüsselt, sowie im Voraus vereinbarte Entgeltminderungen
8. **Steuersatz und Steuerbetrag** oder Hinweis auf die **Steuerbefreiung**
9. Hinweis auf die **Aufbewahrungspflicht** des Empfängers in Fällen des § 14b Abs. 1 Satz 5 UStG
10. Bei Gutschriften die Angabe **„Gutschrift“**

Sonderfälle: Bei Reverse Charge der Hinweis **„Steuerschuldnerschaft des Leistungsempfängers“** und bei innergemeinschaftlichen Lieferungen die **USt-IdNr. beider Parteien** (§ 14a UStG).

**Kleinunternehmer (seit 2025):** Der Umsatz ist nach § 19 Abs. 1 UStG **steuerfrei**. Die Rechnung (§ 34a UStDV) muss deshalb einen Hinweis auf die **Steuerbefreiung** enthalten, der bloße Verweis „gemäß § 19 UStG“ reicht nicht mehr. Ein fester Wortlaut ist nicht vorgeschrieben. AutoFERD verwendet standardmäßig: „Umsatzsteuerbefreiter Kleinunternehmer gemäß § 19 UStG – es wird keine Umsatzsteuer berechnet“.

### 4.6 Fehler, Berichtigung und Sanktionen

Das zweite BMF-Schreiben unterscheidet drei Fehlerarten:

| Fehlerart | Bedeutung |
|---|---|
| **Formatfehler** | Der Datensatz entspricht nicht dem Format bzw. Schema. Es liegt **keine E-Rechnung** vor. |
| **Verstoß gegen Geschäftsregeln** | Die Business Rules der EN 16931 bzw. des Formats sind verletzt. Das kann die Einstufung als E-Rechnung gefährden. |
| **Inhaltlicher Fehler** | Eine Pflichtangabe ist falsch oder fehlt. Die Korrektur erfolgt über eine Rechnungsberichtigung, ebenfalls als E-Rechnung. |

- Wer trotz Pflicht eine sonstige Rechnung ausstellt, begeht laut drittem BMF-Schreiben **keine Ordnungswidrigkeit**. Die Rechnung entspricht aber nicht § 14 UStG, und der **Vorsteuerabzug des Empfängers** ist gefährdet.
- **Empfehlung:** Jede E-Rechnung vor dem Versand und beim Empfang **validieren**, z. B. mit dem KoSIT-Validator und den Schematron-Regeln der EN 16931.

### 4.7 Archivierung

- Aufbewahrungsfrist für Rechnungen: **8 Jahre** (seit dem Bürokratieentlastungsgesetz IV ab 2025; vorher 10 Jahre)
- Der **strukturierte Teil** ist im **Originalformat** aufzubewahren: unveränderbar, maschinell auswertbar und GoBD-konform. Eine Umwandlung, z. B. in ein internes Format, ersetzt das Original nicht.
- Den PDF-Sichtteil einer ZUGFeRD-Rechnung muss man nur aufbewahren, wenn er zusätzliche relevante Informationen enthält. In der Praxis wird die **gesamte PDF/A-3-Datei** archiviert.

### 4.8 Öffentliche Auftraggeber (B2G)

- **Bund:** Pflicht seit **27.11.2020** (ERechV). Ausgenommen sind Direktaufträge bis 1.000 € netto.
- Format: **XRechnung**. ZUGFeRD wird beim Bund im Profil **XRECHNUNG** angenommen.
- Kanäle: Rechnungsportale **ZRE** und **OZG-RE** sowie **Peppol**.
- Die **Leitweg-ID** (BT-10, Buyer Reference) ist Pflicht.
- **Länder und Kommunen:** eigene Regelungen und Fristen, meist XRechnung.

---

## 5. Österreich: Rechtslage zur E-Rechnung

### 5.1 Rechtsgrundlagen

| Norm | Inhalt |
|---|---|
| **§ 11 UStG 1994** | Rechnungsmerkmale. Nach **§ 11 Abs. 2** gilt eine elektronische Rechnung als Rechnung, **sofern der Empfänger zustimmt**. Echtheit der Herkunft, Unversehrtheit des Inhalts und Lesbarkeit müssen gewährleistet sein. |
| **E-Rechnung-UStV** (BGBl. II Nr. 516/2012) | Anforderungen an elektronische Rechnungen, z. B. ein innerbetriebliches Steuerungsverfahren mit verlässlichem Prüfpfad |
| **§ 132 BAO** | Aufbewahrung **7 Jahre**; bei Grundstücken bis zu 22 Jahre |
| **IKT-Konsolidierungsgesetz** (§ 5) | Pflicht zur strukturierten E-Rechnung an den **Bund** seit **01.01.2014** |
| **BVergG 2018** | Umsetzung der RL 2014/55/EU (Annahme von EN-16931-Rechnungen durch öffentliche Auftraggeber) |

### 5.2 B2B

- Es gibt **keine allgemeine Pflicht zur strukturierten E-Rechnung** (Stand November 2026).
- **Papier, PDF und strukturierte Formate sind gleichwertig.** Elektronische Rechnungen brauchen die **Zustimmung des Empfängers**, die auch **stillschweigend** erfolgen kann, etwa durch Annahme und Bezahlung.
- **Kein bestimmtes Format** ist vorgeschrieben. ZUGFeRD, XRechnung, ebInterface, Peppol-UBL und PDF sind alle zulässig, wenn die Rechnungsmerkmale erfüllt sind.

### 5.3 B2G (Bund)

- Lieferanten von **Bundesdienststellen** müssen seit **01.01.2014** strukturierte E-Rechnungen einbringen.
- Plattform: **e-rechnung.gv.at**, mit Zugang über das **Unternehmensserviceportal (USP)** oder über **Peppol**.
- Akzeptierte Formate: **ebInterface** (4.3, 5.0, 6.0, 6.1; 4.0 bis 4.2 nicht mehr seit 2022) und **Peppol BIS Billing 3.0 (UBL)**. Alternativ gibt es ein Webformular.
- **ZUGFeRD wird nicht als Einbringungsformat genannt.**
- Erforderlich ist in der Regel eine **Auftragsreferenz** (Bestellnummer der Bundesdienststelle) und gegebenenfalls eine Lieferantennummer.
- **Länder und Gemeinden:** keine bundesweit einheitliche Pflicht.
- **ebInterface 7.0** mit Syntaxbindung an EN 16931 ist in Arbeit, die Veröffentlichung war für Q4 2026 geplant. Der WKÖ-Arbeitskreis e-Billing hat im September 2026 das Delta zwischen EN 16931:2026 und ebInterface 6.1 behandelt.

### 5.4 Rechnungsmerkmale (§ 11 Abs. 1 Z 3 UStG)

| Rechnungsbetrag (brutto) | Erforderliche Angaben |
|---|---|
| **bis 400 €** (Kleinbetragsrechnung) | Name und Anschrift des Leistenden, Menge und handelsübliche Bezeichnung, Tag bzw. Zeitraum der Leistung, Bruttobetrag und Steuersatz, Ausstellungsdatum. Gilt **nicht** für innergemeinschaftliche Lieferungen. |
| **über 400 €** | a) Name und Anschrift des Leistenden · b) Name und Anschrift des Empfängers · c) Menge und handelsübliche Bezeichnung · d) Tag bzw. Zeitraum der Lieferung oder Leistung · e) Entgelt und Steuersatz bzw. Hinweis auf die Steuerbefreiung · f) Steuerbetrag · g) Ausstellungsdatum · h) fortlaufende Nummer · i) **UID des Leistenden** |
| **über 10.000 €** | zusätzlich die **UID des Leistungsempfängers** |
| Reverse Charge / innergemeinschaftliche Lieferung | Hinweis auf den Übergang der Steuerschuld bzw. die Steuerfreiheit sowie die UID **beider** Parteien |

### 5.5 Ausblick Österreich

- **ViDA-Umsetzung:** Der Begutachtungsentwurf zum **Abgabenänderungsgesetz 2026** (Begutachtungsfrist bis 03.11.2026) setzt die ViDA-Bestimmungen um, die **ab 2027** anzuwenden sind.
- Eine **nationale B2B-E-Rechnungspflicht** hat noch **keinen festgelegten Stichtag**.
- Die **WKÖ** fordert, kein „Gold Plating“ und keine zusätzlichen Meldepflichten einzuführen. Sie weist darauf hin, dass Österreich die Zustimmung des Empfängers für inländische E-Rechnungen beibehalten kann.
- Spätestens ab **01.07.2030** gilt für **innergemeinschaftliche** B2B-Umsätze auch in Österreich die strukturierte E-Rechnung nach EN 16931 mit digitaler Meldung (siehe Kapitel 8.1).

---

## 6. Vergleich Deutschland – Österreich

| Kriterium | 🇩🇪 Deutschland | 🇦🇹 Österreich |
|---|---|---|
| B2B-Pflicht zur strukturierten E-Rechnung | **Ja**, gestaffelt bis 2028 | **Nein** (Stand 11/2026) |
| Empfangspflicht | Seit 01.01.2025 für alle | Nein |
| Zustimmung des Empfängers | Für E-Rechnungen nicht nötig, für PDF-Rechnungen schon | Für jede elektronische Rechnung nötig, auch stillschweigend |
| Begriff „E-Rechnung“ | Nur strukturiert nach EN 16931. Ein PDF ist keine E-Rechnung | Jede elektronische Rechnung, auch ein PDF |
| Bevorzugte nationale Formate | XRechnung, ZUGFeRD | ebInterface, Peppol-UBL |
| Rechtlich maßgeblicher Teil bei ZUGFeRD | Der **XML-Teil** | Die Rechnung als Ganzes. Auch der PDF-Teil kann die Rechnung sein |
| B2G-Pflicht | Bund seit 27.11.2020, Länder unterschiedlich | Bund seit 01.01.2014 |
| B2G-Plattform | ZRE, OZG-RE, Peppol | e-rechnung.gv.at (USP), Peppol |
| B2G-Formate | XRechnung, ZUGFeRD im Profil XRECHNUNG | ebInterface, Peppol BIS (UBL) |
| B2G-Pflichtreferenz | Leitweg-ID | Auftragsreferenz bzw. Bestellnummer |
| Kleinbetragsrechnung | bis **250 €** | bis **400 €** |
| UID des Empfängers | Bei innergemeinschaftlichen Lieferungen und Reverse Charge | Zusätzlich **bei mehr als 10.000 €** brutto |
| Aufbewahrung | **8 Jahre** | **7 Jahre** (Grundstücke bis 22 Jahre) |
| Kleinunternehmer | 25.000 € / 100.000 € netto. Keine Ausstellungspflicht, aber Empfangspflicht | 55.000 € brutto (seit 2025) |
| Syntax-Basis | UBL und CII | ebInterface (eigenes XML), UBL |
| ViDA-Umsetzung | Nationale Pflicht seit 2025 bereits in Kraft | AbgÄG 2026 in Begutachtung |

---

## 7. Gelten ZUGFeRD-Rechnungen in Österreich? Der Abgleich

### 7.1 Ergebnis je Szenario

| # | Szenario | Gültig? | Begründung und Hinweise |
|---|---|---|---|
| A | 🇦🇹 Unternehmen → 🇦🇹 Unternehmen (Inland B2B) | ✅ **Ja** | Österreich schreibt kein Format vor. Mit Zustimmung des Empfängers ist ZUGFeRD eine vollwertige elektronische Rechnung nach § 11 Abs. 2 UStG. Die **österreichischen Rechnungsmerkmale** müssen enthalten sein, insbesondere die UID des Empfängers bei mehr als 10.000 € (BT-48). |
| B | 🇩🇪 Unternehmen → 🇦🇹 Unternehmen | ✅ **Ja** | Die **deutsche E-Rechnungspflicht greift nicht**, weil der Empfänger nicht in Deutschland ansässig ist. Bei innergemeinschaftlicher Lieferung oder Reverse Charge gelten nach Art. 219a MwStSystRL die **Rechnungsregeln des Ansässigkeitsstaats des Leistenden**, also Deutschland. ZUGFeRD ist zulässig, der Empfänger muss der elektronischen Rechnung zustimmen. Nötig sind die USt-IdNr. beider Parteien und der Hinweis auf Steuerfreiheit bzw. die Steuerschuldnerschaft des Leistungsempfängers. |
| C | 🇦🇹 Unternehmen → 🇩🇪 Unternehmen | ✅ **Ja, und empfehlenswert** | Österreichische Unternehmen **ohne deutsche Betriebsstätte** sind **nicht verpflichtet**, E-Rechnungen auszustellen (WKO). Deutsche Kunden müssen aber E-Rechnungen empfangen können und erwarten sie zunehmend. ZUGFeRD passt hier gut: Der deutsche Kunde kann den XML-Teil automatisch verarbeiten, für den österreichischen Absender ist das PDF lesbar. Bei Reverse Charge gelten die österreichischen Rechnungsregeln. |
| D | Unternehmen → 🇦🇹 **Bund** | ❌ **Nicht direkt** | e-rechnung.gv.at nimmt **ebInterface** oder **Peppol BIS (UBL)** an. ZUGFeRD-PDFs werden nicht als Einbringungsformat genannt. Die CII-Daten lassen sich aber verlustarm nach UBL (Peppol) oder ebInterface **konvertieren**. Die aktuelle Formatliste auf e-rechnung.gv.at vor der Einbringung prüfen. |
| E | Unternehmen → 🇦🇹 Länder und Gemeinden | ⚠️ **Je nach Stelle** | Es gibt keine einheitliche Pflicht. Die Annahme von ZUGFeRD hängt von der jeweiligen Stelle ab. |

### 7.2 Darauf achten bei ZUGFeRD in Österreich

- **Profil:** **EN 16931** oder **EXTENDED** verwenden. Bei MINIMUM und BASIC WL fehlen Positionsdaten im XML. In Österreich wäre zwar der PDF-Teil als Rechnung ausreichend, für deutsche Empfänger ist das aber keine E-Rechnung.
- **Konsistenz:** Der PDF-Sichtteil und das XML müssen **inhaltlich identisch** sein. In Österreich kann der PDF-Teil die Rechnung sein, in Deutschland ist das XML maßgeblich. Abweichungen führen zu Rechtsunsicherheit auf beiden Seiten.
- **Österreichische Pflichtfelder im XML:**
  - UID des Leistenden (BT-31)
  - UID des Empfängers bei mehr als 10.000 € (BT-48)
  - fortlaufende Nummer (BT-1)
  - Leistungsdatum bzw. -zeitraum (BT-72 bzw. BG-14)
  - Steuerbefreiungsgrund (BT-120/121)
- **Kleinbetragsgrenzen** unterscheiden sich (DE 250 €, AT 400 €).
- **Aufbewahrung:** in Österreich 7 Jahre. Echtheit, Unversehrtheit und Lesbarkeit über ein innerbetriebliches Steuerungsverfahren sicherstellen. Die Originaldatei archivieren.
- **Zustimmung** zur elektronischen Rechnung dokumentieren, z. B. in AGB, im Rahmenvertrag oder in den Stammdaten.

### 7.3 Fazit Österreich

> **ZUGFeRD-Rechnungen sind in Österreich im B2B-Verkehr uneingeschränkt verwendbar und rechtsgültig**, sofern der Empfänger der elektronischen Rechnung zustimmt und die Rechnungsmerkmale nach § 11 UStG 1994 enthalten sind. Für Rechnungen an den **österreichischen Bund** ist ZUGFeRD **nicht direkt** zulässig. Dort ist eine Konvertierung nach ebInterface oder Peppol-UBL nötig. Spätestens mit ViDA (2030) nähern sich beide Länder über EN 16931 an. ZUGFeRD-XML (CII) ist bereits heute EN-16931-konform.

---

## 8. ZUGFeRD im Euro-Handelsraum

### 8.1 EU-Rechtsrahmen

| Rechtsakt | Inhalt |
|---|---|
| **MwStSystRL 2006/112/EG**, Art. 217 ff. | Rechnungsstellung. **Art. 219a** regelt, welches Landesrecht gilt. **Art. 232** knüpft elektronische Rechnungen (noch) an die Zustimmung des Empfängers. **Art. 233** fordert Echtheit, Unversehrtheit und Lesbarkeit. |
| **RL 2014/55/EU** | **Öffentliche Auftraggeber in der gesamten EU müssen EN-16931-konforme E-Rechnungen annehmen und verarbeiten**, und zwar in **beiden** zulässigen Syntaxen. |
| **Durchführungsbeschluss (EU) 2017/1870** | Fundstelle der EN 16931 und Liste der Syntaxen: **UBL 2.1** und **UN/CEFACT CII D16B** |
| **ViDA – RL (EU) 2025/516** | Veröffentlicht im Amtsblatt am 25.03.2025, in Kraft seit 14.04.2025. Siehe die Punkte unter dieser Tabelle. |
| **EN 16931-1:2026** | Überarbeitete Norm, auf B2B und ViDA ausgerichtet. Nachfolgende Standards wie ZUGFeRD 3.0 und XRechnung 4.0 werden 2027 angepasst. |

**Wichtigste Punkte aus ViDA:**
- Seit April 2025 dürfen Mitgliedstaaten **nationale E-Rechnungspflichten ohne EU-Genehmigung** einführen.
- Ab **01.07.2030** gilt eine **verpflichtende E-Rechnung mit digitaler Echtzeitmeldung (DRR)** für **innergemeinschaftliche B2B-Umsätze**.
- **Standard ist EN 16931.** Eine E-Rechnung muss dann **strukturiert** sein. Ein PDF zählt nicht mehr.
- Die Rechnung ist **binnen 10 Tagen** auszustellen.
- Die Zusammenfassende Meldung wird durch das neue Meldesystem abgelöst.
- Die Umsetzungsfrist für die Mitgliedstaaten endet für die ersten Teile am **31.12.2026**.

### 8.2 Warum ZUGFeRD europaweit funktioniert und wo die Grenzen liegen

**Stärken:**
1. Der XML-Teil nutzt **CII D16B**, eine der **beiden EU-weit anerkannten Syntaxen**. Das Profil EN 16931 entspricht genau dem **Kernrechnungsmodell der Norm**.
2. ZUGFeRD ist **identisch mit Factur-X**, einem der drei Basisformate der französischen B2B-Reform.
3. Das **Hybridformat** funktioniert auch beim Empfänger ohne E-Rechnungs-Software, der das PDF liest. Das ist ideal in Ländern ohne Pflicht.
4. Im **B2G-Bereich** müssen Behörden in allen EU-Staaten EN-16931-Rechnungen in CII grundsätzlich annehmen (RL 2014/55/EU). In der Praxis variieren die Portale, z. B. Österreich mit ebInterface/UBL.

**Grenzen:**
1. **Peppol** transportiert praktisch **UBL**. Für Peppol-Länder (z. B. BE, NL, LU, AT-Bund, die baltischen Staaten) muss nach Peppol BIS konvertiert werden.
2. **Clearance-/CTC-Länder** verlangen Übermittlung über staatliche bzw. zugelassene Kanäle, teils in eigenen Formaten. Beispiele: Italien (FatturaPA/SdI), Griechenland (myDATA), Kroatien, Polen (KSeF).
3. **Nationale Zusatzpflichtfelder** kommen hinzu, z. B. SIREN in Frankreich, Leitweg-ID in Deutschland, UID über 10.000 € in Österreich.
4. Der **PDF-Teil** hat in Ländern mit E-Rechnungspflicht **keine rechtliche Bedeutung**.

### 8.3 Länderübersicht Euro-Raum

Der Euro-Raum hat seit 01.01.2026 **21 Mitglieder**, Bulgarien ist neu dabei.

Legende: ✅ direkt verwendbar · ⚠️ verwendbar mit Einschränkungen, Zustimmung oder Konvertierung · ❌ für das Inland nicht zulässig bzw. eigenes Pflichtformat

| Land | B2B-Pflicht (Stand 11/2026) | Kanal / Format | ZUGFeRD |
|---|---|---|---|
| 🇩🇪 Deutschland | Empfang seit 2025, Ausstellung 2027/2028 | frei; XRechnung, ZUGFeRD, EN 16931 | ✅ nativ |
| 🇦🇹 Österreich | keine (B2G Bund seit 2014) | e-rechnung.gv.at: ebInterface, Peppol-UBL | ✅ B2B · ❌ Bund direkt |
| 🇫🇷 Frankreich | **Empfang alle ab 01.09.2026**; Ausstellung große und mittlere Unternehmen ab 01.09.2026, KMU und Kleinstunternehmen ab 01.09.2027 | Über **Plateformes Agréées (PA)**, das öffentliche Portal PPF wurde aufgegeben. Formate: **Factur-X**, UBL, CII | ✅ technisch identisch mit Factur-X; Übermittlung über eine PA, französische Pflichtfelder beachten |
| 🇧🇪 Belgien | seit 01.01.2026 (Sanktionen seit 04/2026) | **Peppol BIS 3.0 (UBL)** | ⚠️ nur mit Vereinbarung oder nach Konvertierung |
| 🇮🇹 Italien | seit 2019 (Sondergenehmigung bis Ende 2027) | **SdI / FatturaPA** | ❌ im Inland. ⚠️ Ausländische Lieferanten ohne Niederlassung sind nicht SdI-pflichtig, der italienische Empfänger meldet den Bezug über SdI |
| 🇭🇷 Kroatien | seit 01.01.2026 (USt-Pflichtige), weitere ab 2027 | Fiskalizacija 2.0, EN 16931 mit HR-Erweiterungen (UBL 2.1) | ⚠️ für das Inland nicht ausreichend |
| 🇬🇷 Griechenland | gestaffelt 2026, Übergang bis Anfang 2027 ⚠️ | myDATA über zertifizierte Provider | ⚠️ |
| 🇪🇸 Spanien | RD 238/2026 (BOE 31.03.2026, in Kraft 20.04.2026). Anwendung abhängig von einer Ministerialverordnung: zuerst Unternehmen mit mehr als 8 Mio. € Umsatz, die übrigen 24 Monate später ⚠️ | EN 16931: UBL, **CII**, Facturae, EDIFACT; zusätzlich VERI\*FACTU | ⚠️ CII-XML grundsätzlich passend |
| 🇸🇰 Slowakei | ab 01.01.2027 | Peppol und Meldung an die Steuerverwaltung | ⚠️ Konvertierung nach UBL |
| 🇸🇮 Slowenien | ab 01.01.2028 (ZIERDED) ⚠️ | EN 16931 | ⚠️ |
| 🇱🇻 Lettland | ab 01.01.2028 (verschoben von 2026) ⚠️ | Peppol (UBL) | ⚠️ Konvertierung |
| 🇮🇪 Irland | gestaffelte Einführung ab 11/2028 angekündigt ⚠️ | ViDA-orientiert | ⚠️ |
| 🇱🇺 Luxemburg | keine B2B-Pflicht (B2G-Pflicht) | Peppol; als konform gelten UBL und **CII** | ✅ B2B mit Zustimmung · ⚠️ B2G über Peppol |
| 🇳🇱 Niederlande | keine | Peppol (B2G) | ✅ B2B mit Zustimmung |
| 🇫🇮 Finnland | Recht des Käufers, eine E-Rechnung zu verlangen (seit 2020) | Finvoice, TEAPPS, Peppol | ⚠️ |
| 🇪🇪 Estland | E-Rechnung auf Verlangen des Empfängers (seit 07/2025) ⚠️ | EN 16931, Peppol | ⚠️ |
| 🇵🇹 Portugal | keine strukturierte B2B-Pflicht; zertifizierte Rechnungssoftware, ATCUD/QR-Code ⚠️ | CIUS-PT (B2G) | ✅ B2B mit Zustimmung |
| 🇱🇹 Litauen, 🇨🇾 Zypern, 🇲🇹 Malta, 🇧🇬 Bulgarien | keine B2B-Pflicht | B2G nach RL 2014/55/EU | ✅ B2B mit Zustimmung |

*Zum Vergleich außerhalb des Euro-Raums:* 🇵🇱 Polen nutzt das **KSeF** (Pflicht seit 01.02. bzw. 01.04.2026, eigenes Format). ZUGFeRD ist dort für das Inland nicht zulässig.

### 8.4 Fazit Euro-Raum

> 1. **Rechtlich:** Eine ZUGFeRD-Rechnung im Profil **EN 16931** oder **EXTENDED** ist eine **EN-16931-konforme E-Rechnung in CII-Syntax**. Damit ist sie in **jedem Euro-Land** als elektronische Rechnung grundsätzlich zulässig, sofern **keine nationale Formatpflicht** greift und der Empfänger zustimmt, wo das (noch) nötig ist.
> 2. **B2G:** Öffentliche Auftraggeber aller EU-Staaten müssen EN-16931-Rechnungen in CII annehmen. Einige Portale bevorzugen trotzdem UBL bzw. Peppol oder nationale Formate.
> 3. **Pflichtsysteme:** In Ländern mit eigener Plattform oder Clearance gilt Folgendes:
>    - **Frankreich:** direkt über eine PA (Factur-X)
>    - **Belgien, Slowakei, Lettland:** Peppol-UBL
>    - **Italien:** FatturaPA
>    - **Kroatien, Griechenland:** nationale Kanäle
>
>    ZUGFeRD ist dort entweder direkt nutzbar (FR) oder dient als **Datenquelle für eine Konvertierung**.
> 4. **Ab 01.07.2030 (ViDA)** wird EN 16931 für alle **innergemeinschaftlichen B2B-Umsätze** Pflicht. ZUGFeRD-XML ist dafür eine passende Grundlage, mit ZUGFeRD 3.0 auf Basis der EN 16931-1:2026. Der PDF-Teil ist dann nur noch eine Lesehilfe.

---

## 9. Praxis-Checkliste

**Erstellung**
- [ ] Aktuelle Version **ZUGFeRD 2.5.2** bzw. Factur-X 1.09.2 verwenden. ZUGFeRD 3.0 (2027) beobachten.
- [ ] Profil **EN 16931** als Standard wählen. **EXTENDED** bei komplexen Fällen (z. B. Unterpositionen, Frankreich-B2B). **XRECHNUNG** für deutsche Behörden.
- [ ] **PDF/A-3** mit eingebetteter `factur-x.xml`, korrekten **XMP-Metadaten** (Profil, Version) und `AFRelationship` gemäß Spezifikation erzeugen.
- [ ] Alle **Pflichtangaben im XML** abbilden, mit einem PDF-Sichtteil, der **inhaltlich identisch** ist.
- [ ] Länderfelder ergänzen:
  - Deutschland: Leitweg-ID (BT-10) bei B2G
  - Österreich: UID des Empfängers bei mehr als 10.000 € (BT-48)
  - Frankreich: SIREN
  - Reverse-Charge-Hinweis
- [ ] Aktuelle **EN-16931-Codelisten** verwenden, z. B. für Einheiten, Steuerkategorien und Zahlungsarten.

**Validierung**
- [ ] XML gegen das **XSD** und das **Schematron** (EN 16931 CII, ggf. XRechnung) prüfen, z. B. mit dem **KoSIT-Validator**.
- [ ] PDF/A-3-Konformität prüfen, z. B. mit **veraPDF**.
- [ ] Bewährte Bibliotheken nutzen, z. B. **Mustangproject** (Java) oder **factur-x** (Python).

**Versand und Empfang**
- [ ] Deutschland: Empfangskanal bereitstellen (E-Mail-Postfach genügt) und die **Ansässigkeit** der Kunden prüfen.
- [ ] Österreich und andere Länder: **Zustimmung** zur elektronischen Rechnung dokumentieren.
- [ ] Für **Peppol** und den **österreichischen Bund** eine Konvertierung CII → UBL bzw. ebInterface vorsehen.

**Archivierung**
- [ ] Originaldatei unveränderbar archivieren: **Deutschland 8 Jahre**, **Österreich 7 Jahre**.
- [ ] Verfahrensdokumentation nach **GoBD** (DE) bzw. einen verlässlichen Prüfpfad (AT) führen.

---

## 10. Quellen

### ZUGFeRD / Factur-X / XRechnung
- FeRD – ZUGFeRD 2.5.2: https://www.ferd-net.de/en/downloads/publications/details/zugferd-252-english
- FeRD – ZUGFeRD 2.4: https://www.ferd-net.de/en/downloads/publications/details/zugferd-24-english
- FeRD-Pressemitteilung ZUGFeRD 2.5 / Factur-X 1.09 (10.06.2026): https://www.ferd-net.de/fileadmin/user_upload/FeRD/f%C3%BCr_FeRD-Meldungen/20260610_ZUGFeRD_2_5_Factur-X_1_09_Press_Release_DE.pdf
- FNFE-MPE – Meldung ZUGFeRD 2.4 / Factur-X 1.08 (04.12.2025): https://fnfe-mpe.org/wp-content/uploads/2025/12/2025-12-04_ZUGFeRD_2.4_Factur-X_1.08_Meldung_DE.pdf
- FNFE-MPE – Factur-X: https://fnfe-mpe.org/factur-x/factur-x_en/
- VATupdate – ZUGFeRD 2.5 ab 01.07.2026: https://www.vatupdate.com/2026/07/09/zugferd-2-5-factur-x-1-09-published-use-from-1-july-2026/
- VATupdate – XRechnung 4.0 Pre-Release: https://www.vatupdate.com/2026/10/04/kosit-releases-xrechnung-4-0-pre-release-with-major-billing-updates/
- Projektron – XRechnung (06/2026): https://www.projektron.de/en/blog/details/xrechnung-3512/
- E-Rechnung Bund – FAQ Formate: https://e-rechnung-bund.de/en/faq_category/xrechnung/

### Deutschland
- BMF – FAQ E-Rechnung: https://www.bundesfinanzministerium.de/Content/DE/FAQ/e-rechnung.html
- IHK Hannover – zweites BMF-Schreiben: https://www.ihk.de/hannover/hauptnavigation/recht/aktuell3/bmf-veroeffentlicht-zweites-anwendungsschreiben-zur-e-rechnung-6797148
- Ebner Stolz – zweites BMF-Schreiben: https://www.ebnerstolz.de/de/unser-angebot/leistungen/steuerberatung/umsatzsteuer/zweites-bmf-schreiben-e-rechnung-96456.html
- EY – weiteres Anwendungsschreiben: https://www.ey.com/de_de/technical/steuernachrichten/e-rechnung-bmf-mit-weiterem-anwendungsschreiben
- KPMG – BMF-Schreiben E-Rechnung (10/2025): https://kpmg.com/de/de/home/themen/2025/10/bmf-ust-e-rechnung-neu.html
- DIHK – drittes BMF-Schreiben: https://www.dihk.de/de/newsroom/drittes-bmf-schreiben-zur-e-rechnung-188996
- Ebner Stolz – drittes BMF-Schreiben: https://www.ebnerstolz.de/de/unser-angebot/leistungen/steuerberatung/umsatzsteuer/drittes-bmf-schreiben-e-rechnung-114492.html
- PwC – drittes BMF-Schreiben: https://blogs.pwc.de/de/steuern-und-recht/article/257709/drittes-schreiben-des-bundesfinanzministeriums-zur-elektronischen-rechnung/
- IHK München – E-Rechnung: https://www.ihk-muenchen.de/e-rechnung/
- MTR Legal – Pflichten und BMF-Regelungen: https://www.mtrlegal.com/e-rechnung-seit-2025-pflichten-und-bmf-regelungen/
- ETL – E-Rechnung international / Ansässigkeit: https://www.etl.de/e-rechnung/international/

### Österreich
- WKO – Fragen und Antworten zur E-Rechnung: https://www.wko.at/digitalisierung/fragen-und-antworten-zur-e-rechnung
- WKO – E-Rechnungspflicht in Deutschland (Sicht österreichischer Unternehmen): https://www.wko.at/steuern/e-rechnung-deutschland
- WKO – E-Rechnung im Umsatzsteuerrecht (31.03.2026): https://www.wko.at/oe/news/e-rechnung-umsatzsteuer-detailinfos-31-3-2026.pdf
- WKO – Protokoll AK e-Billing (02.09.2026): https://www.wko.at/oe/netzwerke/protokoll-ak-e-billing-20260902.pdf
- WKO – Was ist ebInterface: https://www.wko.at/service/netzwerke/was-ist-ebinterface.html
- USP – Kleinbetragsrechnungen: https://www.usp.gv.at/themen/steuern-finanzen/umsatzsteuer-ueberblick/weitere-informationen-zur-umsatzsteuer/vorsteuerabzug-und-rechnung/kleinbetragsrechnungen.html
- RIS – UStG 1994 (§ 11): https://www.ris.bka.gv.at/Dokumente/Bundesnormen/NOR40273699/NOR40273699.pdf
- BMF Österreich – in Begutachtung (AbgÄG 2026): https://www.bmf.gv.at/rechtsnews/steuern-rechtsnews/in-begutachtung.html
- RKP – Begutachtungsentwurf AbgÄG 2026: https://www.rkp.at/aktuelles/begutachtungsentwurf-zum-abgabenaenderungsgesetz-2026-veroeffentlicht/
- KPMG Österreich – ViDA: https://kpmg.com/at/de/media/newsletter/tax-news/2025/04/tn-vida-e-rechnung-als-zukunftsmodell-in-oesterreich.html
- EY Österreich – E-Rechnung: https://www.ey.com/de_at/services/tax/tax-technology/e-rechnung
- EU-Kommission – eInvoicing in Austria: https://ec.europa.eu/digital-building-blocks/sites/spaces/DIGITAL/pages/467108876/eInvoicing+in+Austria

### EU / Euro-Raum
- RL (EU) 2025/516 (ViDA): https://eur-lex.europa.eu/eli/dir/2025/516/oj/eng/pdf
- EU-Kommission – ViDA: https://taxation-customs.ec.europa.eu/taxation/vat/vat-digital-age-vida_en
- Durchführungsbeschluss (EU) 2017/1870: https://eur-lex.europa.eu/eli/dec_impl/2017/1870/oj/eng
- EU-Kommission – Required syntaxes: https://ec.europa.eu/digital-building-blocks/sites/display/DIGITAL/Required+syntaxes
- VATupdate – CEN genehmigt EN 16931-1:2026: https://www.vatupdate.com/2026/04/02/cen-approves-en-16931-12026-updating-the-european-einvoicing-standard-for-vida
- Revenue Irland – ViDA / E-Invoicing: https://www.revenue.ie/en/vat/vida-vat-modernisation/einvoicing-and-digital-reporting-changes.aspx
- Luxemburg – konforme E-Rechnungen: https://guichet.public.lu/en/citoyens/support/glossaire/f/facture-electronique-conforme.html
- Luxemburg – Ende des Supports für XRechnung 2.2 und 2.3.1: https://efacturation.public.lu/en/actualites/fin-support-xrechnung-22-et-231.html
- Frankreich – service-public (Facturation électronique): https://entreprendre.service-public.gouv.fr/actualites/A17450
- Spanien – AEAT (Facturación electrónica obligatoria): https://sede.agenciatributaria.gob.es/Sede/todas-noticias/2026/marzo/31/facturacion-electronica-obligatoria.html
- Spanien – BOE, RD 238/2026: https://www.boe.es/eli/es/rd/2026/03/25/238
- Peppol BIS Billing 3.0: https://docs.peppol.eu/poacc/billing/3.0/bis
- Länderübersicht (Sekundärquelle): https://www.taxually.com/blog/e-invoicing-mandates-by-country-2026
- Länderübersicht (Sekundärquelle): https://validatefin.com/en/e-invoicing/mandates

---

*Erstellt im Rahmen des Projekts **AutoFERD**. Rückmeldungen und Korrekturen gerne als Issue oder Pull Request.*
