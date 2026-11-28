"""Sichtteil der Rechnung (menschenlesbares PDF) mit ReportLab.

Alle Texte verwenden die eingebettete TrueType-Schrift „Bitstream Vera“ (wird mit
ReportLab ausgeliefert). Eingebettete Schriften sind Voraussetzung für PDF/A.
"""

from __future__ import annotations

import io
import os
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from . import APP_NAME, __version__
from .calc import TaxBreakdown, Totals, compute, effective_rate, line_net
from .codes import (
    COUNTRIES,
    INVOICE_TYPES,
    PAYMENT_MEANS,
    PROFILES,
    TAX_TYPE_LABEL,
    UNITS,
    VAT_ABBREVIATIONS,
    VAT_CATEGORIES,
    VAT_SHOWN,
)
from .design import fill_placeholders, rgb, tint
from .logo import LogoError, box_mm, logo_png
from .model import Invoice

FONT = "AutoFERD-Sans"
FONT_BOLD = "AutoFERD-Sans-Bold"
FONT_ITALIC = "AutoFERD-Sans-Italic"

GREY = colors.Color(0.38, 0.38, 0.38)

PAGE_W, PAGE_H = A4
LEFT = 25 * mm
RIGHT = 20 * mm


def _register_fonts() -> None:
    if FONT in pdfmetrics.getRegisteredFontNames():
        return
    font_dir = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    pdfmetrics.registerFont(TTFont(FONT, os.path.join(font_dir, "Vera.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_BOLD, os.path.join(font_dir, "VeraBd.ttf")))
    pdfmetrics.registerFont(TTFont(FONT_ITALIC, os.path.join(font_dir, "VeraIt.ttf")))
    pdfmetrics.registerFont(TTFont(FONT + "-BoldItalic", os.path.join(font_dir, "VeraBI.ttf")))
    pdfmetrics.registerFontFamily(FONT, normal=FONT, bold=FONT_BOLD, italic=FONT_ITALIC,
                                  boldItalic=FONT + "-BoldItalic")


# ----------------------------------------------------------------- Formatierung

def _fmt_decimal(value: Decimal, decimals: int, currency: str) -> str:
    # Kaufmännisch runden (wie calc.q2) – Pythons Format würde "Banker's Rounding" nutzen
    q = Decimal(value).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    sign = "-" if q < 0 else ""
    text = f"{abs(q):,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    symbol = "€" if currency == "EUR" else currency
    return f"{sign}{text} {symbol}"


def fmt_money(value: Decimal, currency: str = "EUR") -> str:
    """Geldbetrag mit 2 Nachkommastellen, z. B. ``1.234,50 €``."""
    return _fmt_decimal(value, 2, currency)


def fmt_price(value: Decimal, currency: str = "EUR") -> str:
    """Einzelpreis: mindestens 2, höchstens 4 Nachkommastellen (z. B. ``0,335 €``)."""
    exponent = Decimal(value).normalize().as_tuple().exponent
    decimals = min(max(-exponent if isinstance(exponent, int) else 2, 2), 4)
    return _fmt_decimal(value, decimals, currency)


def fmt_number(value: Decimal) -> str:
    text = format(value.normalize(), "f")
    if "." in text:
        whole, frac = text.split(".")
    else:
        whole, frac = text, ""
    whole = f"{int(whole):,}".replace(",", ".") if whole.lstrip("-").isdigit() else whole
    return f"{whole},{frac}" if frac else whole


def fmt_rate(rate: Decimal | None) -> str:
    """Steuersatz, z. B. ``19 %`` oder ``0 %`` (None wird als 0 behandelt)."""
    return f"{fmt_number(rate if rate is not None else Decimal(0))} %"


def fmt_date(value: date | None) -> str:
    return value.strftime("%d.%m.%Y") if value else ""


def fmt_iban(iban: str) -> str:
    s = iban.replace(" ", "").upper()
    return " ".join(s[i:i + 4] for i in range(0, len(s), 4))


def _fit_string(canvas, x: float, y: float, text: str, max_width: float,
                font: str = FONT, size: float = 6.8, min_size: float = 5.4) -> None:
    """Schreibt Text in eine Spalte; verkleinert die Schrift und kürzt notfalls."""
    while size > min_size and pdfmetrics.stringWidth(text, font, size) > max_width:
        size -= 0.2
    while text and pdfmetrics.stringWidth(text, font, size) > max_width:
        text = text[:-2] + "…"
    canvas.setFont(font, size)
    canvas.drawString(x, y, text)


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


# ----------------------------------------------------------------- Rendering

def render_pdf(invoice: Invoice, totals: Totals | None = None) -> bytes:
    """Erzeugt den Sichtteil als PDF-Bytes (noch ohne PDF/A-3-Anpassungen)."""
    _register_fonts()
    totals = totals or compute(invoice)
    buf = io.BytesIO()
    accent_rgb = rgb(invoice.design.accent_color)
    accent = colors.Color(*accent_rgb)

    styles = {
        # Farben der Gestaltung (für Briefkopf, Tabelle und Fußzeile)
        "accent_color": accent,
        "light_color": colors.Color(*tint(accent_rgb, 0.92)),
        "body": ParagraphStyle("body", fontName=FONT, fontSize=9.5, leading=13),
        "small": ParagraphStyle("small", fontName=FONT, fontSize=7.5, leading=9.5,
                                textColor=GREY),
        "cell": ParagraphStyle("cell", fontName=FONT, fontSize=9, leading=11.5),
        "cell_desc": ParagraphStyle("cell_desc", fontName=FONT, fontSize=8, leading=10,
                                    textColor=GREY),
        "cell_r": ParagraphStyle("cell_r", fontName=FONT, fontSize=9, leading=11.5,
                                 alignment=TA_RIGHT),
        "head": ParagraphStyle("head", fontName=FONT_BOLD, fontSize=8.5, leading=11,
                               textColor=colors.white),
        "head_r": ParagraphStyle("head_r", fontName=FONT_BOLD, fontSize=8.5, leading=11,
                                 textColor=colors.white, alignment=TA_RIGHT),
        "title": ParagraphStyle("title", fontName=FONT_BOLD, fontSize=15, leading=19,
                                textColor=accent),
        "bold": ParagraphStyle("bold", fontName=FONT_BOLD, fontSize=9.5, leading=13),
    }

    doc = BaseDocTemplate(
        buf, pagesize=A4, leftMargin=LEFT, rightMargin=RIGHT, topMargin=20 * mm,
        bottomMargin=32 * mm,
        title=f"{INVOICE_TYPES.get(invoice.type_code, 'Rechnung')} {invoice.number}",
        author=invoice.seller.name, creator=f"{APP_NAME} {__version__}",
        # Standard wäre Helvetica (nicht eingebettet) – für PDF/A unzulässig
        initialFontName=FONT, initialFontSize=9,
    )
    width = PAGE_W - LEFT - RIGHT
    first_frame = Frame(LEFT, doc.bottomMargin, width,
                        PAGE_H - _content_top(invoice) - doc.bottomMargin,
                        id="first", leftPadding=0, rightPadding=0, topPadding=0)
    later_frame = Frame(LEFT, doc.bottomMargin, width, PAGE_H - 20 * mm - doc.bottomMargin,
                        id="later", leftPadding=0, rightPadding=0, topPadding=0)

    def on_first(canvas, _doc):
        _draw_letterhead(canvas, invoice, styles)
        _draw_footer(canvas, invoice, styles)

    def on_later(canvas, _doc):
        canvas.setFont(FONT, 8)
        canvas.setFillColor(GREY)
        canvas.drawString(LEFT, PAGE_H - 13 * mm,
                          f"{invoice.seller.name} · Rechnung {invoice.number}")
        _draw_footer(canvas, invoice, styles)

    doc.addPageTemplates([
        PageTemplate(id="First", frames=[first_frame], onPage=on_first,
                     autoNextPageTemplate="Later"),
        PageTemplate(id="Later", frames=[later_frame], onPage=on_later),
    ])

    story = []
    type_label = INVOICE_TYPES.get(invoice.type_code, "Rechnung").split(" (")[0]
    story.append(_p(f"{type_label} Nr. {invoice.number}", styles["title"]))
    story.append(Spacer(1, 4 * mm))
    intro = fill_placeholders(invoice.design.intro_text.strip(), invoice, totals.due_payable)
    if intro:
        story.append(_p(intro, styles["body"]))
        story.append(Spacer(1, 4 * mm))
    if invoice.note.strip():
        story.append(_p(invoice.note.strip(), styles["body"]))
        story.append(Spacer(1, 4 * mm))
    if invoice.preceding_invoice.strip():
        ref = f"Bezug: Rechnung Nr. {invoice.preceding_invoice.strip()}"
        if invoice.preceding_invoice_date:
            ref += f" vom {fmt_date(invoice.preceding_invoice_date)}"
        story.append(_p(ref, styles["body"]))
        story.append(Spacer(1, 3 * mm))

    story.append(_items_table(invoice, totals, styles, width))
    story.append(Spacer(1, 3 * mm))
    story.append(KeepTogether(_totals_table(invoice, totals, styles, width)))
    story.append(Spacer(1, 6 * mm))

    has_vat = any(b.category in VAT_SHOWN for b in totals.breakdown)
    for b in totals.breakdown:
        if b.exemption_reason:
            prefix = (f"Hinweis ({VAT_ABBREVIATIONS.get(b.category, b.category)})" if has_vat
                      else "Hinweis")
            story.append(_p(f"{prefix}: {b.exemption_reason}", styles["bold"]))
    if any(b.exemption_reason for b in totals.breakdown):
        story.append(Spacer(1, 3 * mm))

    story.extend(_payment_block(invoice, totals, styles))
    closing = fill_placeholders(invoice.design.closing_text.strip(), invoice, totals.due_payable)
    if closing:
        story.append(Spacer(1, 6 * mm))
        story.append(_p(closing, styles["body"]))
    # Abschluss: USt-Aufstellung nur, wenn im XML Umsatzsteuer ausgewiesen wird (S/Z)
    if has_vat:
        story.append(Spacer(1, 5 * mm))
        story.append(_tax_summary(invoice, totals, styles, width))
    doc.build(story)
    return buf.getvalue()


LOGO_TOP = 12 * mm


def _logo_placement(invoice: Invoice) -> tuple[bytes, float, float, float] | None:
    """(PNG, x, Breite, Höhe) in Punkten oder None, wenn kein/ungültiges Logo."""
    if not invoice.logo.present:
        return None
    try:
        png = logo_png(invoice.logo)
        w_mm, h_mm = box_mm(invoice.logo, png)
    except LogoError:
        return None  # ungültiges Logo wird weggelassen (Prüfung meldet eine Warnung)
    w, h = float(w_mm) * mm, float(h_mm) * mm
    x = LEFT if invoice.logo.position == "left" else PAGE_W - RIGHT - w
    return png, x, w, h


def _address_lines(invoice: Invoice) -> list[str]:
    s, b = invoice.seller, invoice.buyer
    addr = [b.name, b.contact_name and f"z. Hd. {b.contact_name}", b.address.line1,
            b.address.line2, f"{b.address.postcode} {b.address.city}".strip()]
    if b.address.country and b.address.country != s.address.country:
        addr.append(COUNTRIES.get(b.address.country, b.address.country).upper())
    return [x for x in addr if x]


def _info_rows(invoice: Invoice) -> list[tuple[str, str]]:
    b = invoice.buyer
    info = [("Rechnungsnummer", invoice.number),
            ("Rechnungsdatum", fmt_date(invoice.issue_date))]
    if invoice.delivery_date:
        info.append(("Leistungsdatum", fmt_date(invoice.delivery_date)))
    if invoice.period_start and invoice.period_end:
        info.append(("Leistungszeitraum",
                     f"{fmt_date(invoice.period_start)} – {fmt_date(invoice.period_end)}"))
    if invoice.due_date:
        info.append(("Fällig am", fmt_date(invoice.due_date)))
    if invoice.order_reference:
        info.append(("Ihre Bestellung", invoice.order_reference))
    if invoice.buyer_reference:
        label = "Leitweg-ID" if invoice.profile == "XRECHNUNG" else "Ihre Referenz"
        info.append((label, invoice.buyer_reference))
    if b.party_id:
        info.append(("Kundennummer", b.party_id))
    if b.vat_id:
        info.append(("Ihre USt-IdNr.", b.vat_id))
    return info


def _content_top(invoice: Invoice) -> float:
    """Oberkante des Inhalts auf Seite 1: unter Anschriftenfeld und Infoblock (min. 85 mm)."""
    address_bottom = (45 + 11 + 4.6 * (len(_address_lines(invoice)) - 1) + 3) * mm
    info_bottom = (45 + 6 + 4.4 * (len(_info_rows(invoice)) - 1) + 3) * mm
    return max(address_bottom, info_bottom, 85 * mm) + 8 * mm


def _draw_letterhead(canvas, invoice: Invoice, styles) -> None:
    s = invoice.seller
    right_edge = PAGE_W - RIGHT
    name_size, name_y, line_y, line_step = 16, PAGE_H - 22 * mm, PAGE_H - 27 * mm, 3.8 * mm
    name_max_width = PAGE_W - LEFT - RIGHT

    logo = _logo_placement(invoice)
    if logo is not None:
        png, x, w, h = logo
        canvas.drawImage(ImageReader(io.BytesIO(png)), x, PAGE_H - LOGO_TOP - h,
                         width=w, height=h)
        if invoice.logo.position == "left":
            name_max_width = right_edge - (x + w + 6 * mm)
        else:
            # Absenderblock rückt unter das Logo
            name_size = 11
            name_y = PAGE_H - LOGO_TOP - h - 5 * mm
            line_y = name_y - 4.2 * mm
            line_step = 3.5 * mm

    # Firmenname rechts oben (bei Bedarf verkleinert, damit er das Logo nicht überdeckt)
    while name_size > 9 and pdfmetrics.stringWidth(s.name, FONT_BOLD, name_size) > name_max_width:
        name_size -= 0.5
    canvas.setFillColor(styles["accent_color"])
    canvas.setFont(FONT_BOLD, name_size)
    canvas.drawRightString(right_edge, name_y, s.name)
    canvas.setFillColor(GREY)
    canvas.setFont(FONT, 8.5)
    lines = [s.address.line1, s.address.line2,
             f"{s.address.postcode} {s.address.city}".strip(),
             COUNTRIES.get(s.address.country, s.address.country)]
    y = line_y
    for line in [x for x in lines if x]:
        canvas.drawRightString(right_edge, y, line)
        y -= line_step

    # Anschriftenfeld (DIN 5008 Form B: 45 mm von oben, 20 mm links)
    top = PAGE_H - 45 * mm
    sender = " · ".join(x for x in [s.name, s.address.line1,
                                    f"{s.address.postcode} {s.address.city}".strip()] if x)
    canvas.setFont(FONT, 7)
    canvas.setFillColor(GREY)
    canvas.drawString(20 * mm, top - 5 * mm, sender[:95])
    canvas.setStrokeColor(GREY)
    canvas.setLineWidth(0.3)
    canvas.line(20 * mm, top - 6 * mm, 105 * mm, top - 6 * mm)

    canvas.setFillColor(colors.black)
    y = top - 11 * mm
    for i, line in enumerate(_address_lines(invoice)):
        canvas.setFont(FONT_BOLD if i == 0 else FONT, 10)
        canvas.drawString(20 * mm, y, line[:60])
        y -= 4.6 * mm

    # Informationsblock rechts
    info = _info_rows(invoice)
    x_label, x_value = 120 * mm, PAGE_W - RIGHT
    y = top - 6 * mm
    for label, value in info:
        canvas.setFont(FONT, 8.5)
        canvas.setFillColor(GREY)
        canvas.drawString(x_label, y, label)
        canvas.setFillColor(colors.black)
        canvas.drawRightString(x_value, y, value)
        y -= 4.4 * mm


def _draw_footer(canvas, invoice: Invoice, styles) -> None:
    s, bank = invoice.seller, invoice.bank
    cols = [
        [s.name, s.address.line1, f"{s.address.postcode} {s.address.city}".strip()],
        [s.contact_name, s.phone and f"Tel. {s.phone}", s.email],
        [s.vat_id and f"USt-IdNr.: {s.vat_id}", s.tax_number and f"St.-Nr.: {s.tax_number}",
         s.legal_id],
        [bank.bank_name, bank.iban and f"IBAN: {fmt_iban(bank.iban)}",
         bank.bic and f"BIC: {bank.bic}"],
    ]
    canvas.setStrokeColor(styles["accent_color"])
    canvas.setLineWidth(0.6)
    canvas.line(LEFT, 26 * mm, PAGE_W - RIGHT, 26 * mm)
    total_w = PAGE_W - LEFT - RIGHT
    shares = [0.22, 0.26, 0.22, 0.30]
    canvas.setFillColor(GREY)
    x = LEFT
    for share, col in zip(shares, cols, strict=True):
        y = 22.5 * mm
        for line in [x for x in col if x]:
            _fit_string(canvas, x, y, line, share * total_w - 2 * mm)
            y -= 3.2 * mm
        x += share * total_w
    note = fill_placeholders(invoice.design.footer_note.strip(), invoice)
    if note:
        canvas.setFillColor(GREY)
        canvas.setFont(FONT, 6.8)
        while note and pdfmetrics.stringWidth(note, FONT, 6.8) > total_w:
            note = note[:-2] + "…"
        canvas.drawCentredString(LEFT + total_w / 2, 13 * mm, note.replace("\n", " "))
    profile = PROFILES[invoice.profile]["xmp_level"]
    canvas.setFont(FONT_ITALIC, 6.5)
    canvas.drawString(LEFT, 9 * mm,
                      f"E-Rechnung nach ZUGFeRD 2.5 / Factur-X 1.09 (Profil {profile}). "
                      f"Maßgeblich sind die eingebetteten strukturierten Daten.")
    canvas.drawRightString(PAGE_W - RIGHT, 9 * mm, f"Seite {canvas.getPageNumber()}")


def _items_table(invoice: Invoice, totals: Totals, st, width: float) -> Table:
    show_vat = any(i.vat_category in VAT_SHOWN for i in invoice.items)
    head = [_p("Pos", st["head"]), _p("Bezeichnung", st["head"]), _p("Menge", st["head_r"]),
            _p("Einheit", st["head"]), _p("Einzelpreis", st["head_r"]), _p("USt", st["head_r"]),
            _p("Betrag", st["head_r"])]
    rows = [head]
    for idx, item in enumerate(invoice.items, start=1):
        desc = [_p(item.name, st["cell"])]
        extra = " · ".join(x for x in [item.item_id and f"Art.-Nr. {item.item_id}",
                                       item.description] if x)
        if extra:
            desc.append(_p(extra, st["cell_desc"]))
        if item.vat_category in VAT_SHOWN:
            vat = fmt_rate(effective_rate(item))
        else:
            vat = VAT_ABBREVIATIONS.get(item.vat_category, item.vat_category)
        rows.append([
            _p(str(idx), st["cell"]), desc, _p(fmt_number(item.quantity), st["cell_r"]),
            _p(UNITS.get(item.unit, item.unit), st["cell"]),
            _p(fmt_price(item.unit_price, invoice.currency), st["cell_r"]),
            _p(vat, st["cell_r"]),
            _p(fmt_money(line_net(item), invoice.currency), st["cell_r"]),
        ])
    col = [11 * mm, None, 16 * mm, 22 * mm, 23 * mm, 14 * mm, 25 * mm]
    if not show_vat:  # keine Umsatzsteuer im XML → keine USt-Spalte
        rows = [row[:5] + row[6:] for row in rows]
        col = col[:5] + col[6:]
    fixed = sum(c for c in col if c)
    col[1] = width - fixed
    table = Table(rows, colWidths=col, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), st["accent_color"]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, st["light_color"]]),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, st["accent_color"]),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("FONTNAME", (0, 0), (-1, -1), FONT),
    ]))
    return table


def _tax_label(b: TaxBreakdown) -> str:
    """Bezeichnung einer USt-Zeile (nur Kategorien S/Z), z. B. ``USt 19 %``."""
    return f"USt {fmt_rate(b.rate)}"


def _tax_summary(invoice: Invoice, totals: Totals, st, width: float) -> KeepTogether:
    """Abschlussblock „Steuerart: Umsatzsteuer (USt)“ mit Aufstellung je Kategorie/Satz."""
    cur = invoice.currency
    head_style = ParagraphStyle("taxhead", parent=st["head"], fontSize=7.5, leading=9)
    head_r = ParagraphStyle("taxhead_r", parent=head_style, alignment=TA_RIGHT)
    cell = ParagraphStyle("taxcell", parent=st["cell"], fontSize=7.8, leading=9.5)
    cell_r = ParagraphStyle("taxcell_r", parent=cell, alignment=TA_RIGHT)
    rows = [[_p("Steuerart", head_style), _p("Kategorie", head_style),
             _p("Steuersatz", head_r), _p("Nettobetrag", head_r), _p("Steuerbetrag", head_r),
             _p("Bruttobetrag", head_r)]]
    for b in totals.breakdown:
        meta = VAT_CATEGORIES.get(b.category, {})
        shown = b.category in VAT_SHOWN
        rows.append([
            _p("USt" if shown else "–", cell),
            _p(f"{b.category} – {meta.get('short', '')}", cell),
            _p(fmt_rate(b.rate) if shown else "–", cell_r),
            _p(fmt_money(b.basis, cur), cell_r),
            _p(fmt_money(b.tax, cur) if shown else "–", cell_r),
            _p(fmt_money(b.basis + b.tax, cur), cell_r),
        ])
    bold_r = ParagraphStyle("taxsum_r", parent=cell_r, fontName=FONT_BOLD)
    rows.append([_p("Summe", ParagraphStyle("taxsum", parent=cell, fontName=FONT_BOLD)), "", "",
                 _p(fmt_money(totals.tax_basis_total, cur), bold_r),
                 _p(fmt_money(totals.tax_total, cur), bold_r),
                 _p(fmt_money(totals.grand_total, cur), bold_r)])
    col = [22 * mm, None, 23 * mm, 26 * mm, 26 * mm, 26 * mm]
    col[1] = width - sum(c for c in col if c)
    table = Table(rows, colWidths=col)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), st["accent_color"]),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, st["light_color"]]),
        ("LINEABOVE", (0, -1), (-1, -1), 0.6, st["accent_color"]),
        ("BOX", (0, 0), (-1, -1), 0.4, st["accent_color"]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("FONTNAME", (0, 0), (-1, -1), FONT),
    ]))
    title = ParagraphStyle("taxtitle", parent=st["bold"], fontSize=9, leading=11,
                           textColor=st["accent_color"])
    return KeepTogether([_p(f"Steuerart: {TAX_TYPE_LABEL}", title), Spacer(1, 1 * mm), table])


def _totals_table(invoice: Invoice, totals: Totals, st, width: float) -> Table:
    cur = invoice.currency
    vat_groups = [b for b in totals.breakdown if b.category in VAT_SHOWN]
    rows = []
    if vat_groups:  # Umsatzsteuer nur ausweisen, wenn das XML sie ausweist (S/Z)
        rows.append(["Summe netto", fmt_money(totals.line_total, cur)])
        for b in vat_groups:
            rows.append([f"{_tax_label(b)} auf {fmt_money(b.basis, cur)}",
                         fmt_money(b.tax, cur)])
    rows.append(["Gesamtbetrag", fmt_money(totals.grand_total, cur)])
    if totals.prepaid:
        rows.append(["Bereits gezahlt", fmt_money(-totals.prepaid, cur)])
        rows.append(["Zahlbetrag", fmt_money(totals.due_payable, cur)])
    table = Table(rows, colWidths=[width - 40 * mm, 40 * mm], hAlign="RIGHT")
    last = len(rows) - 1
    grand_row = rows.index(["Gesamtbetrag", fmt_money(totals.grand_total, cur)])
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (0, grand_row), (-1, grand_row), FONT_BOLD),
        ("FONTNAME", (0, last), (-1, last), FONT_BOLD),
        ("LINEABOVE", (0, grand_row), (-1, grand_row), 0.6, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return table


def _payment_block(invoice: Invoice, totals: Totals, st) -> list:
    out = []
    if invoice.payment_terms.strip():
        out.append(_p(f"Zahlungsbedingungen: {invoice.payment_terms.strip()}", st["body"]))
    bank = invoice.bank
    if invoice.payment_means in ("58", "30") and bank.iban:
        text = (f"Bitte überweisen Sie {fmt_money(totals.due_payable, invoice.currency)}"
                + (f" bis zum {fmt_date(invoice.due_date)}" if invoice.due_date else "")
                + f" auf folgendes Konto: IBAN {fmt_iban(bank.iban)}"
                + (f", BIC {bank.bic}" if bank.bic else "")
                + (f" ({bank.bank_name})" if bank.bank_name else "")
                + (f". Verwendungszweck: {invoice.payment_reference}"
                   if invoice.payment_reference else "") + ".")
        out.append(Spacer(1, 2 * mm))
        out.append(_p(text, st["body"]))
    elif invoice.payment_means:
        out.append(_p(f"Zahlungsart: {PAYMENT_MEANS.get(invoice.payment_means, '')}", st["body"]))
    return out
