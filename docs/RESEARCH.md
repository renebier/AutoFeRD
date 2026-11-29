# ZUGFeRD and e-invoicing in Germany, Austria and the euro area

> 🇩🇪 Deutsche Fassung: [RESEARCH.de.md](RESEARCH.de.md)

**Background knowledge behind AutoFERD: what ZUGFeRD / Factur-X is, which e-invoicing rules
apply in Germany and Austria, and whether a ZUGFeRD invoice is valid across the euro area.**

> **As of:** November 2026.
> **Disclaimer:** this is research, **not legal or tax advice**. Laws, guidance of the tax
> authorities and standards change constantly. Check the linked primary sources and consult a
> tax adviser before making binding decisions. Dates and formats of other countries partly come
> from secondary sources that contradict each other; such places are marked with ⚠️.

---

## Contents

1. [Summary](#1-summary)
2. [Terms](#2-terms)
3. [ZUGFeRD in detail](#3-zugferd-in-detail)
4. [Germany: e-invoicing law](#4-germany-e-invoicing-law)
5. [Austria: e-invoicing law](#5-austria-e-invoicing-law)
6. [Germany vs. Austria](#6-germany-vs-austria)
7. [Are ZUGFeRD invoices valid in Austria?](#7-are-zugferd-invoices-valid-in-austria)
8. [ZUGFeRD in the euro area](#8-zugferd-in-the-euro-area)
9. [Practical checklist](#9-practical-checklist)
10. [Sources](#10-sources)

---

## 1. Summary

| Question | Answer (11/2026) |
|---|---|
| What is ZUGFeRD? | A **hybrid e-invoice format**: a PDF/A-3 (readable by people) with an embedded XML file (readable by machines) in the **UN/CEFACT CII D16B** syntax. Published by the Forum elektronische Rechnung Deutschland (**FeRD**). Technically identical to the French **Factur-X**. |
| Current version | **ZUGFeRD 2.5.2** (= Factur-X 1.09.2), effective since 1 Sep 2026. **ZUGFeRD 3.0** is announced for spring 2027 (alignment with EN 16931-1:2026). |
| Is ZUGFeRD an e-invoice in Germany? | **Yes**, from version 2.0.1 and in all profiles **except MINIMUM and BASIC WL**. |
| Obligation in Germany | **Receiving** since 1 Jan 2025 for all domestic businesses. **Issuing**: from 1 Jan 2027 with more than EUR 800,000 turnover in the previous year, from **1 Jan 2028 for all** domestic B2B supplies. |
| Obligation in Austria | **No general B2B obligation.** Only invoices to the **federal government** must be structured (since 1 Jan 2014, ebInterface or Peppol). No date has been set for a B2B obligation. |
| Is ZUGFeRD valid in Austria? | **B2B: yes.** Austria does not prescribe a format; electronic invoices are valid with the recipient's (even tacit) consent if the Austrian invoice requirements are met. **To the federal government: not directly** – ebInterface or Peppol BIS (UBL) is required; conversion is possible. |
| Euro area | A ZUGFeRD invoice in an EN 16931 profile complies with the **European standard EN 16931** in one of the **two syntaxes recognised EU-wide** (CII). It can therefore **be used everywhere in principle**, but not always directly: countries with a mandatory platform (e.g. IT, BE, HR, GR, FR from 09/2026) require transmission through their channel and partly another format (UBL, FatturaPA). For **intra-EU B2B supplies from 1 July 2030** (ViDA), EN 16931 is the standard – ZUGFeRD XML is aligned with it. |

---

## 2. Terms

| Term | Meaning |
|---|---|
| **E-invoice** (DE, section 14(1) UStG) | An invoice in a **structured electronic format** that allows electronic processing and complies with **EN 16931**. A plain PDF, a scan or a photo is **not** an e-invoice but an "other invoice". |
| **EN 16931** | The European standard for electronic invoicing. Part 1 contains the **semantic data model** of the core invoice with business terms (BT-x) and business groups (BG-x). **EN 16931-1:2026** is the revised edition (adopted by CEN on 13 Feb 2026), aimed at B2B and ViDA; the 2017 edition remains compliant during a transition period. |
| **Syntaxes** | Implementing Decision (EU) 2017/1870 allows exactly two syntaxes: **UBL 2.1** (ISO/IEC 19845:2015) and **UN/CEFACT CII D16B**. ZUGFeRD and Factur-X use **CII**. |
| **CIUS** | *Core Invoice Usage Specification*: a national or sectoral restriction of EN 16931 (e.g. XRechnung). |
| **Extension** | An extension beyond EN 16931 (e.g. the ZUGFeRD profile EXTENDED). |
| **ZUGFeRD** | "Zentraler User Guide des Forums elektronische Rechnung Deutschland". Hybrid format published by FeRD (at AWV) together with the French FNFE-MPE (as **Factur-X**). |
| **XRechnung** | Pure XML format (UBL or CII) and CIUS of EN 16931, published by **KoSIT**. Standard for public authorities in Germany. Currently **XRechnung 3.0.x**; **XRechnung 4.0** based on EN 16931-1:2026 is available as a pre-release since October 2026. |
| **Peppol** | European network for exchanging e-invoices. Its format **Peppol BIS Billing 3.0** is based on **UBL**. |
| **ebInterface** | Austrian XML invoice standard (AUSTRIAPRO/WKÖ), currently 6.1. **ebInterface 7.0** with a syntax binding to EN 16931 is planned. |

---

## 3. ZUGFeRD in detail

### 3.1 Structure (hybrid format)

```
┌──────────────────────────────────────────────┐
│ PDF/A-3 (archive format, human-readable)     │
│  ├─ visual part: classic invoice layout      │
│  ├─ XMP metadata: profile, version, file name│
│  └─ embedded file                            │
│      └─ factur-x.xml  (UN/CEFACT CII D16B)   │
│         or xrechnung.xml (profile XRECHNUNG) │
└──────────────────────────────────────────────┘
```

- **Container:** PDF/A-3 (part 3 allows embedded files of any type). The relationship of the XML to the PDF is stated with `AFRelationship`.
- **Data:** XML in the **CII syntax** (Cross Industry Invoice D16B), one of the two EN 16931 syntaxes.
- **XML file name:** `factur-x.xml` since ZUGFeRD 2.1, `xrechnung.xml` in the XRECHNUNG profile (historically `ZUGFeRD-invoice.xml` / `zugferd-invoice.xml`).
- **Legally relevant part (DE):** the **structured XML**. According to the second letter of the Federal Ministry of Finance (BMF, 15 Oct 2025) **all mandatory VAT information must be in the structured part**; the PDF is a reading aid and only has to be archived if it contains additional tax-relevant information.
- **Factur-X = ZUGFeRD:** both names denote the same specification, maintained jointly by FeRD and FNFE-MPE.

### 3.2 Versions

| ZUGFeRD | Factur-X | Published / effective | Highlights |
|---|---|---|---|
| 1.0 | – | 2014 | first version, **not** EN 16931 compliant – **not allowed** for the German e-invoicing obligation |
| 2.0 / **2.0.1** | 1.0 | 2019 | EN 16931 compliant, German-French harmonisation; **2.0.1 is the minimum version for German e-invoices** |
| 2.1 / 2.1.1 | 1.0.05 | 2020 | new profile **XRECHNUNG** |
| 2.2 | 1.0.06 | 2022 | maintenance, code lists |
| 2.3 / 2.3.x | 1.07 | 2024 | adjustments for the German B2B obligation |
| 2.4 | 1.08 | published 4 Dec 2025, effective 15 Jan 2026 | **sub-lines with subtotals**, new examples |
| 2.5 | 1.09 | published 10 Jun 2026, recommended from 1 Jul 2026 | mandatory EN 16931 code list updates, **new EXTENDED elements for the French B2B reform** |
| **2.5.2** | **1.09.2** | published 4 Aug 2026, **effective 1 Sep 2026** | **current version** – AutoFERD validates against its XSD and Schematron |
| 3.0 (planned) | – | announced for spring 2027 | full alignment with **EN 16931-1:2026** |

New versions are **backward compatible** according to FeRD; receivers should be able to process several versions.

### 3.3 Profiles

| Profile | Content | E-invoice under German VAT law? | Typical use |
|---|---|---|---|
| **MINIMUM** | header data and totals only (booking aid) | ❌ **no** | France for certain purposes |
| **BASIC WL** ("without lines") | header and totals, no lines | ❌ **no** | booking aid |
| **BASIC** | header and simple lines (subset of EN 16931) | ✅ yes | simple invoices |
| **EN 16931** (formerly COMFORT) | complete core invoice according to EN 16931 | ✅ yes | **recommended standard for B2B** – supported by AutoFERD |
| **EXTENDED** | EN 16931 plus extensions (several delivery places, sub-lines, industry data) | ✅ yes | complex B2B, industry, French B2B |
| **XRECHNUNG** | XRechnung (CII) as ZUGFeRD PDF | ✅ yes | **German public authorities** – supported by AutoFERD |

---

## 4. Germany: e-invoicing law

### 4.1 Legal basis

| Law / document | Content |
|---|---|
| **Growth Opportunities Act** (2024) | new **section 14 UStG**: definition of the e-invoice, obligation for domestic B2B supplies, transition rules in **section 27(38) UStG** |
| **section 33 UStDV** | small-amount invoices up to **EUR 250** gross (exempt from the obligation) |
| **section 34 UStDV** | tickets (exempt) |
| **section 34a UStDV** | small businesses (section 19 UStG) do not have to issue e-invoices |
| **1st BMF letter** of 15 Oct 2024 | basic questions (formats, receiving, transition, archiving) |
| **2nd BMF letter** of 15 Oct 2025 | amendment of the VAT application decree, **error categories** (format errors, business rule violations, content errors), small businesses |
| **3rd BMF letter** of 15 Oct 2026 | further practical questions, **description of the supply in the structured data** (construction industry), transitional solution for 2027 |
| **GoBD**, section 14b UStG, section 147 AO | storage and archiving |
| **E-Invoicing Act / ERechV** (federal) and state law | mandatory e-invoices to public authorities (B2G) |

### 4.2 Who is affected?

**Obligation:** supplies between businesses (B2B) where **both supplier and recipient are established in Germany** (registered office, management or a permanent establishment involved in the supply). **A mere German VAT registration does not establish residence.**

**Not affected:**
- supplies to **consumers** (B2C)
- supplies to businesses **established abroad** – e.g. customers in **Austria**
- **small-amount invoices** up to EUR 250 gross (section 33 UStDV)
- **tickets** (section 34 UStDV)
- certain **VAT-exempt supplies** under section 4 nos. 8 to 29 UStG
- **small businesses** (section 19 UStG; thresholds since 2025: EUR 25,000 previous year / EUR 100,000 current year) do not have to **issue** e-invoices, but must be able to **receive** them.

### 4.3 Timeline

| Period | Issuing | Receiving |
|---|---|---|
| **1 Jan 2025 – 31 Dec 2026** | e-invoice possible; other invoices still allowed (paper; PDF only with the recipient's consent) | **mandatory for all** domestic businesses – an **e-mail inbox is sufficient** |
| **1 Jan 2027 – 31 Dec 2027** | **mandatory above EUR 800,000 previous-year turnover**; below that other invoices remain allowed; EDI with consent allowed for all until end of 2027 | mandatory |
| **from 1 Jan 2028** | **e-invoice for all domestic B2B supplies** | mandatory |

### 4.4 Allowed formats

1. **XRechnung** (UBL or CII)
2. **ZUGFeRD from version 2.0.1**, all profiles except MINIMUM and BASIC WL – and therefore **Factur-X**
3. other **EN 16931 compliant** formats, e.g. **Peppol BIS Billing 3.0**
4. **other structured formats** (e.g. EDIFACT) only **by agreement**, if the data can be extracted correctly into an EN 16931 compatible format

**Transmission** is free (e-mail attachment, portal, Peppol, API). An **e-invoice needs no consent** of the recipient; **other electronic invoices** (PDF) still do.

### 4.5 Mandatory invoice content (section 14(4) UStG)

For an e-invoice this must be in the **structured part**:

1. full name and address of the **supplier** and the **recipient**
2. **tax number** or **VAT ID** of the supplier
3. **date of issue**
4. sequential, unique **invoice number**
5. **quantity and type** of goods or **scope and type** of services
6. **date** of the supply
7. **consideration** broken down by VAT rates and exemptions, plus agreed reductions (e.g. early payment discounts)
8. **VAT rate and amount** or a note on the **tax exemption**
9. note on the recipient's **retention obligation** in cases of section 14b(1) sentence 5 UStG
10. for self-billing the word **"Gutschrift"**

Special cases: for reverse charge the note **"Steuerschuldnerschaft des Leistungsempfängers"**, for intra-community supplies the **VAT IDs of both parties** (section 14a UStG).

**Small businesses (since 2025):** their turnover is **VAT exempt** under section 19(1) UStG. The invoice (section 34a UStDV) therefore needs a note on the **tax exemption**; a bare reference "section 19 UStG" is no longer sufficient. No wording is prescribed. AutoFERD's default: *"Umsatzsteuerbefreiter Kleinunternehmer gemäß § 19 UStG – es wird keine Umsatzsteuer berechnet"*.

### 4.6 Errors, corrections and sanctions

| Error type | Meaning |
|---|---|
| **format error** | the data does not match the format/schema – **no e-invoice** |
| **business rule violation** | EN 16931 / format business rules are violated – may endanger the status as e-invoice |
| **content error** | mandatory information is wrong or missing – corrected by an invoice correction (again as e-invoice) |

Issuing an "other invoice" despite the obligation is **not an administrative offence** according to the 3rd BMF letter, but the invoice does not comply with section 14 UStG and the **recipient's input tax deduction** is at risk. **Recommendation:** validate every e-invoice before sending and on receipt (KoSIT validator, EN 16931 Schematron) – AutoFERD does this automatically.

### 4.7 Archiving

- Retention period for invoices: **8 years** (since the Fourth Bureaucracy Relief Act from 2025; previously 10 years)
- the **structured part** must be kept in its **original format**: unalterable, machine-readable, GoBD compliant
- in practice the **whole PDF/A-3 file** is archived

### 4.8 Public authorities (B2G)

- **Federal government:** mandatory since **27 Nov 2020** (ERechV); direct orders up to EUR 1,000 net are exempt
- format: **XRechnung**; ZUGFeRD is accepted in the **XRECHNUNG** profile
- channels: portals **ZRE** and **OZG-RE** and **Peppol**
- the **Leitweg-ID** (BT-10, buyer reference) is mandatory
- **states and municipalities:** own rules, mostly XRechnung

---

## 5. Austria: e-invoicing law

### 5.1 Legal basis

| Law | Content |
|---|---|
| **section 11 UStG 1994** | invoice requirements; under **section 11(2)** an electronic invoice is an invoice **if the recipient consents**; authenticity, integrity and legibility must be ensured |
| **E-Rechnung-UStV** (BGBl. II No. 516/2012) | requirements for electronic invoices, e.g. internal controls with a reliable audit trail |
| **section 132 BAO** | retention **7 years** (real estate up to 22 years) |
| **IKT-Konsolidierungsgesetz** (section 5) | structured e-invoices to the **federal government** since **1 Jan 2014** |
| **BVergG 2018** | implementation of Directive 2014/55/EU |

### 5.2 B2B

- **no general obligation** for structured e-invoices (November 2026)
- **paper, PDF and structured formats are equivalent**; electronic invoices need the recipient's **consent**, which may be **tacit** (accepting and paying)
- **no specific format** is prescribed – ZUGFeRD, XRechnung, ebInterface, Peppol UBL and PDF are all allowed if the invoice requirements are met

### 5.3 B2G (federal government)

- suppliers of **federal agencies** must submit structured e-invoices since **1 Jan 2014**
- platform **e-rechnung.gv.at**, access via the **Unternehmensserviceportal (USP)** or **Peppol**
- accepted formats: **ebInterface** (4.3, 5.0, 6.0, 6.1) and **Peppol BIS Billing 3.0 (UBL)**, alternatively a web form
- **ZUGFeRD is not listed as a submission format**
- usually an **order reference** of the federal agency is required
- **ebInterface 7.0** with a syntax binding to EN 16931 is in preparation (planned for Q4 2026)

### 5.4 Invoice requirements (section 11(1) no. 3 UStG 1994)

| Invoice amount (gross) | Required information |
|---|---|
| **up to EUR 400** (small-amount invoice) | name and address of the supplier, quantity and customary description, date or period of the supply, gross amount and VAT rate, date of issue – **not** for intra-community supplies |
| **above EUR 400** | a) name and address of the supplier · b) name and address of the recipient · c) quantity and customary description · d) date or period of the supply · e) consideration and VAT rate or note on the exemption · f) VAT amount · g) date of issue · h) sequential number · i) **UID (VAT ID) of the supplier** |
| **above EUR 10,000** | additionally the **UID of the recipient** |
| reverse charge / intra-community supply | note on the transfer of the tax liability or the exemption, UIDs of **both** parties |

AutoFERD checks these thresholds automatically (rules `AT-11-i`, `AT-11-j`). Austrian small businesses (turnover up to EUR 55,000 gross since 2025, section 6(1) no. 27 UStG) usually have no UID; AutoFERD only warns in that case.

### 5.5 Outlook

- the draft **Abgabenänderungsgesetz 2026** implements the ViDA provisions applicable **from 2027**
- a **national B2B e-invoicing obligation** has **no fixed date** yet
- from **1 July 2030** at the latest, **intra-community** B2B supplies require structured EN 16931 e-invoices with digital reporting in Austria as well (see 8.1)

---

## 6. Germany vs. Austria

| Criterion | 🇩🇪 Germany | 🇦🇹 Austria |
|---|---|---|
| B2B obligation for structured e-invoices | **yes**, phased until 2028 | **no** (11/2026) |
| obligation to receive | since 1 Jan 2025 for all | no |
| recipient's consent | not needed for e-invoices, needed for PDF invoices | needed for every electronic invoice, may be tacit |
| term "e-invoice" | structured according to EN 16931 only; a PDF is not an e-invoice | any electronic invoice, including PDF |
| preferred national formats | XRechnung, ZUGFeRD | ebInterface, Peppol UBL |
| legally relevant part of a ZUGFeRD invoice | the **XML** | the invoice as a whole; the PDF can be the invoice |
| B2G obligation | federal since 27 Nov 2020, states vary | federal since 1 Jan 2014 |
| B2G platform | ZRE, OZG-RE, Peppol | e-rechnung.gv.at (USP), Peppol |
| B2G formats | XRechnung, ZUGFeRD profile XRECHNUNG | ebInterface, Peppol BIS (UBL) |
| B2G reference | Leitweg-ID | order reference |
| small-amount invoice | up to **EUR 250** | up to **EUR 400** |
| recipient's VAT ID | for intra-community supplies and reverse charge | additionally **above EUR 10,000** gross |
| retention | **8 years** | **7 years** |
| small businesses | EUR 25,000 / 100,000 net; no obligation to issue, obligation to receive | EUR 55,000 gross (since 2025) |

---

## 7. Are ZUGFeRD invoices valid in Austria?

### 7.1 Result per scenario

| # | Scenario | Valid? | Reasoning |
|---|---|---|---|
| A | 🇦🇹 business → 🇦🇹 business | ✅ **yes** | Austria prescribes no format. With the recipient's consent, ZUGFeRD is a full electronic invoice under section 11(2) UStG 1994 – the Austrian invoice requirements must be met, in particular the buyer's UID above EUR 10,000 (BT-48). |
| B | 🇩🇪 business → 🇦🇹 business | ✅ **yes** | The **German obligation does not apply** because the recipient is not established in Germany. For intra-community supplies / reverse charge the invoicing rules of the **supplier's member state** apply (Art. 219a VAT Directive), i.e. Germany. VAT IDs of both parties and the exemption / reverse-charge note are required. |
| C | 🇦🇹 business → 🇩🇪 business | ✅ **yes, and recommended** | Austrian businesses **without a German establishment** are **not obliged** to issue e-invoices, but German customers must be able to receive them and increasingly expect them. ZUGFeRD fits perfectly. |
| D | business → 🇦🇹 **federal government** | ❌ **not directly** | e-rechnung.gv.at accepts **ebInterface** or **Peppol BIS (UBL)**. CII data can be **converted** to UBL or ebInterface with little loss (on the AutoFERD roadmap). |
| E | business → 🇦🇹 states and municipalities | ⚠️ **depends** | no uniform obligation; acceptance depends on the authority |

### 7.2 Things to watch

- **Profile:** use **EN 16931** or **EXTENDED**; MINIMUM and BASIC WL lack line data
- **Consistency:** the visual PDF and the XML must be **identical in content** – in Austria the PDF can be the invoice, in Germany the XML is authoritative (AutoFERD renders both from the same data and verifies this in its test catalogue)
- **Austrian mandatory fields in the XML:** UID of the supplier (BT-31), UID of the recipient above EUR 10,000 (BT-48), sequential number (BT-1), delivery date/period (BT-72 / BG-14), exemption reason (BT-120/121)
- **Retention:** 7 years in Austria; document the **consent** to electronic invoices (terms and conditions, framework contract)

### 7.3 Conclusion

> **ZUGFeRD invoices can be used without restriction and are legally valid in Austrian B2B
> business**, provided the recipient consents to electronic invoices and the requirements of
> section 11 UStG 1994 are met. For invoices to the **Austrian federal government**, ZUGFeRD
> is **not directly** accepted; a conversion to ebInterface or Peppol UBL is required.

---

## 8. ZUGFeRD in the euro area

### 8.1 EU legal framework

| Legal act | Content |
|---|---|
| **VAT Directive 2006/112/EC**, Art. 217 ff. | invoicing; **Art. 219a** determines the applicable national law; **Art. 232** (still) ties electronic invoices to the recipient's consent; **Art. 233** requires authenticity, integrity and legibility |
| **Directive 2014/55/EU** | **public authorities throughout the EU must accept and process EN 16931 e-invoices** in **both** allowed syntaxes |
| **Implementing Decision (EU) 2017/1870** | reference of EN 16931 and the list of syntaxes: **UBL 2.1** and **UN/CEFACT CII D16B** |
| **ViDA – Directive (EU) 2025/516** | published in the Official Journal on 25 Mar 2025, see below |
| **EN 16931-1:2026** | revised standard aimed at B2B and ViDA; ZUGFeRD 3.0 and XRechnung 4.0 follow in 2027 |

**Key points of ViDA:**
- since April 2025, member states may introduce **domestic e-invoicing mandates without EU approval**
- from **1 July 2030**: **mandatory e-invoicing with digital reporting (DRR)** for **intra-EU B2B supplies**
- the standard is **EN 16931**; the e-invoice must be **structured** – a PDF no longer counts
- invoices must be issued **within 10 days**
- the recapitulative statement is replaced by the new reporting system
- existing domestic systems must be aligned with the EU model by 2035

### 8.2 Why ZUGFeRD works across Europe – and its limits

**Strengths:**
1. the XML uses **CII D16B**, one of the **two syntaxes recognised EU-wide**; the EN 16931 profile matches the **core invoice model** exactly
2. ZUGFeRD is **identical to Factur-X**, one of the three base formats of the French B2B reform
3. the **hybrid format** also works for recipients without e-invoicing software – ideal in countries without a mandate
4. in **B2G**, authorities in all EU states must accept EN 16931 invoices in CII (Directive 2014/55/EU); in practice portals vary

**Limits:**
1. **Peppol** practically transports **UBL** – Peppol countries (e.g. BE, NL, LU, AT federal, the Baltic states) need a conversion to Peppol BIS
2. **clearance / CTC countries** require transmission via government or accredited channels, partly in national formats: Italy (FatturaPA/SdI), Greece (myDATA), Croatia, Poland (KSeF)
3. **national additional fields**: SIREN in France, Leitweg-ID in Germany, UID above EUR 10,000 in Austria
4. the **PDF** has **no legal meaning** in countries with an e-invoicing mandate

### 8.3 Countries of the euro area

Since 1 Jan 2026 the euro area has **21 members** (Bulgaria joined).

Legend: ✅ directly usable · ⚠️ usable with restrictions, consent or conversion · ❌ not allowed domestically / own mandatory format

| Country | B2B mandate (11/2026) | Channel / format | ZUGFeRD |
|---|---|---|---|
| 🇩🇪 Germany | receiving since 2025, issuing 2027/2028 | free; XRechnung, ZUGFeRD, EN 16931 | ✅ native |
| 🇦🇹 Austria | none (B2G federal since 2014) | e-rechnung.gv.at: ebInterface, Peppol UBL | ✅ B2B · ❌ federal directly |
| 🇫🇷 France | **receiving for all from 1 Sep 2026**; issuing large and medium-sized companies from 1 Sep 2026, SMEs from 1 Sep 2027 | via **accredited platforms (PA)**; formats **Factur-X**, UBL, CII | ✅ technically identical to Factur-X; transmission via a PA, French fields required |
| 🇧🇪 Belgium | since 1 Jan 2026 | **Peppol BIS 3.0 (UBL)** | ⚠️ only by agreement or after conversion |
| 🇮🇹 Italy | since 2019 | **SdI / FatturaPA** | ❌ domestically; ⚠️ foreign suppliers without establishment are not obliged |
| 🇭🇷 Croatia | since 1 Jan 2026 | Fiskalizacija 2.0, EN 16931 with HR extensions (UBL 2.1) | ⚠️ not sufficient domestically |
| 🇬🇷 Greece | phased 2026 ⚠️ | myDATA via certified providers | ⚠️ |
| 🇪🇸 Spain | RD 238/2026; application depends on a ministerial order, first > EUR 8 million turnover ⚠️ | EN 16931: UBL, **CII**, Facturae, EDIFACT; plus VERI\*FACTU | ⚠️ CII basically suitable |
| 🇸🇰 Slovakia | from 1 Jan 2027 | Peppol and reporting | ⚠️ conversion to UBL |
| 🇸🇮 Slovenia | from 1 Jan 2028 ⚠️ | EN 16931 | ⚠️ |
| 🇱🇻 Latvia | from 1 Jan 2028 ⚠️ | Peppol (UBL) | ⚠️ conversion |
| 🇮🇪 Ireland | phased introduction announced from 11/2028 ⚠️ | ViDA-oriented | ⚠️ |
| 🇱🇺 Luxembourg | no B2B mandate (B2G mandate) | Peppol; UBL and **CII** are compliant | ✅ B2B with consent · ⚠️ B2G via Peppol |
| 🇳🇱 Netherlands | none | Peppol (B2G) | ✅ B2B with consent |
| 🇫🇮 Finland | buyer may demand an e-invoice | Finvoice, TEAPPS, Peppol | ⚠️ |
| 🇪🇪 Estonia | e-invoice on the recipient's request ⚠️ | EN 16931, Peppol | ⚠️ |
| 🇵🇹 Portugal | no structured B2B mandate; certified software, ATCUD/QR code ⚠️ | CIUS-PT (B2G) | ✅ B2B with consent |
| 🇱🇹 Lithuania, 🇨🇾 Cyprus, 🇲🇹 Malta, 🇧🇬 Bulgaria | no B2B mandate | B2G under Directive 2014/55/EU | ✅ B2B with consent |

### 8.4 Conclusion

> 1. **Legally:** a ZUGFeRD invoice in the **EN 16931** or **EXTENDED** profile is an
>    **EN 16931 compliant e-invoice in CII syntax** and can in principle be used as an
>    electronic invoice in **every euro-area country**, unless a **national format mandate**
>    applies and provided the recipient consents where (still) required.
> 2. **B2G:** public authorities of all EU states must accept EN 16931 invoices in CII; some
>    portals still prefer UBL / Peppol or national formats.
> 3. **Mandate systems:** France directly via a PA (Factur-X); Belgium, Slovakia, Latvia via
>    Peppol UBL; Italy FatturaPA; Croatia and Greece national channels – ZUGFeRD is either
>    usable directly or serves as the **data source for a conversion**.
> 4. **From 1 July 2030 (ViDA)** EN 16931 becomes mandatory for all **intra-EU B2B supplies**.
>    ZUGFeRD XML is a suitable basis (ZUGFeRD 3.0 on EN 16931-1:2026).

---

## 9. Practical checklist

**Creation**
- [x] use the current version **ZUGFeRD 2.5.2** / Factur-X 1.09.2 (AutoFERD does)
- [x] profile **EN 16931** as default, **XRECHNUNG** for German authorities (AutoFERD); **EXTENDED** for complex cases (roadmap)
- [x] **PDF/A-3** with embedded `factur-x.xml`, correct **XMP metadata** and `AFRelationship`
- [x] all **mandatory information in the XML**, visual PDF **identical in content**
- [x] country fields: Leitweg-ID (BT-10), buyer's UID above EUR 10,000 in Austria (BT-48), reverse-charge note
- [x] current **EN 16931 code lists** (units, VAT categories, payment means, VATEX)

**Validation**
- [x] XML against **XSD** and **Schematron** (built into AutoFERD; KoSIT via Mustang in CI)
- [x] PDF/A-3 conformance with **veraPDF** (via Mustang in CI)

**Sending and receiving**
- [ ] Germany: provide a receiving channel (an e-mail inbox is enough) and check the customers' **establishment**
- [ ] Austria and other countries: document the **consent** to electronic invoices
- [ ] Peppol and the Austrian federal government: conversion CII → UBL / ebInterface (AutoFERD roadmap)

**Archiving**
- [ ] keep the original file unalterable: **Germany 8 years**, **Austria 7 years**
- [ ] procedural documentation according to **GoBD** (DE) / a reliable audit trail (AT)

See [INVOICE-REQUIREMENTS.md](INVOICE-REQUIREMENTS.md) for a field-by-field gap analysis of what
AutoFERD covers and what is still missing.

---

## 10. Sources

The full list of primary and secondary sources (FeRD, FNFE-MPE, KoSIT, BMF, IHK, WKO, USP, RIS,
EUR-Lex, European Commission, national tax authorities) is maintained in the
[German edition](RESEARCH.de.md#10-quellen). Most important primary sources:

- FeRD – ZUGFeRD 2.5.2: https://www.ferd-net.de/en/downloads/publications/details/zugferd-252-english
- FNFE-MPE – Factur-X: https://fnfe-mpe.org/factur-x/factur-x_en/
- BMF (DE) – FAQ e-invoicing: https://www.bundesfinanzministerium.de/Content/DE/FAQ/e-rechnung.html
- WKO (AT) – questions and answers on e-invoicing: https://www.wko.at/digitalisierung/fragen-und-antworten-zur-e-rechnung
- RIS – UStG 1994 (section 11): https://www.ris.bka.gv.at/Dokumente/Bundesnormen/NOR40273699/NOR40273699.pdf
- Directive (EU) 2025/516 (ViDA): https://eur-lex.europa.eu/eli/dir/2025/516/oj/eng/pdf
- European Commission – ViDA: https://taxation-customs.ec.europa.eu/taxation/vat/vat-digital-age-vida_en
- Implementing Decision (EU) 2017/1870: https://eur-lex.europa.eu/eli/dec_impl/2017/1870/oj/eng
- Peppol BIS Billing 3.0: https://docs.peppol.eu/poacc/billing/3.0/bis
- Small businesses 2025 (DE): https://www.steuertipps.de/selbststaendigkeit/wichtige-aenderungen-fuer-kleinunternehmer-ab-2025 · https://www.etl.de/regelungen-kleinunternehmer
- Retention period 8 years (DE): https://www.haufe.de/steuern/gesetzgebung-politik/viertes-buerokratieentlastungsgesetz_168_613390.html

---

*Part of the open-source project [AutoFERD](../README.md). Corrections are welcome as an issue or
pull request.*
