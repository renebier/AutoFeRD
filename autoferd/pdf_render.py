"""Visual part of the invoice (human-readable PDF) rendered with ReportLab.

All texts use the embedded TrueType font "Bitstream Vera" (shipped with ReportLab).
Embedded fonts are required for PDF/A. Texts are written in the invoice language
(:attr:`autoferd.model.Invoice.language`).
"""

from __future__ import annotations

import io
import os
from dataclasses import dataclass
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
from .calc import (
    TaxBreakdown,
    Totals,
    cash_discount_amount,
    compute,
    effective_rate,
    line_ac_amount,
    line_base,
    line_net,
)
from .codes import (
    COUNTRIES,
    INVOICE_TYPES,
    PAYMENT_MEANS,
    PAYMENT_MEANS_DIRECT_DEBIT,
    PAYMENT_MEANS_NEED_IBAN,
    PROFILES,
    TAX_TYPE_LABEL,
    UNITS,
    VAT_ABBREVIATIONS,
    VAT_CATEGORIES,
    VAT_SHOWN,
)
from .design import fill_placeholders, rgb, tint
from .i18n import tr
from .legal import legal_info_parts, legal_info_text, register_text
from .logo import LogoError, box_mm, logo_png
from .model import Invoice, Party
from .payment_qr import epc_payload, qr_flowable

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


# ----------------------------------------------------------------- formatting
# German: 1.234,50 € / 28.11.2026 – English: €1,234.50 / 2026-11-28 (ISO 8601)

def _group(text: str, lang: str) -> str:
    """Swap the separators of a number formatted as ``1,234.50`` for German."""
    if lang == "de":
        return text.replace(",", "X").replace(".", ",").replace("X", ".")
    return text


def _fmt_decimal(value: Decimal, decimals: int, currency: str, lang: str) -> str:
    # Round half up (like calc.q2) – Python's formatting would use banker's rounding
    q = Decimal(value).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    sign = "-" if q < 0 else ""
    text = _group(f"{abs(q):,.{decimals}f}", lang)
    if lang == "de":
        return f"{sign}{text} {'€' if currency == 'EUR' else currency}"
    return f"{sign}€{text}" if currency == "EUR" else f"{sign}{text} {currency}"


def fmt_money(value: Decimal, currency: str = "EUR", lang: str = "de") -> str:
    """Amount with two decimals, e.g. ``1.234,50 €`` (de) or ``€1,234.50`` (en)."""
    return _fmt_decimal(value, 2, currency, lang)


def fmt_price(value: Decimal, currency: str = "EUR", lang: str = "de") -> str:
    """Unit price with at least 2 decimals and all significant ones (e.g. ``0,335 €``) –
    the PDF must show the exact price that the XML carries (BT-146)."""
    exponent = Decimal(value).normalize().as_tuple().exponent
    decimals = max(-exponent if isinstance(exponent, int) else 2, 2)
    return _fmt_decimal(value, decimals, currency, lang)


def fmt_number(value: Decimal, lang: str = "de") -> str:
    text = format(value.normalize(), "f")
    whole, _, frac = text.partition(".")
    if whole.lstrip("-").isdigit():
        whole = _group(f"{int(whole):,}", lang)
    decimal_sep = "," if lang == "de" else "."
    return f"{whole}{decimal_sep}{frac}" if frac else whole


def fmt_rate(rate: Decimal | None, lang: str = "de") -> str:
    """VAT rate, e.g. ``19 %`` (``None`` is treated as 0)."""
    number = fmt_number(rate if rate is not None else Decimal(0), lang)
    return f"{number} %" if lang == "de" else f"{number}%"


def fmt_date(value: date | None, lang: str = "de") -> str:
    if not value:
        return ""
    return value.strftime("%d.%m.%Y") if lang == "de" else value.isoformat()


def fmt_iban(iban: str) -> str:
    s = iban.replace(" ", "").upper()
    return " ".join(s[i:i + 4] for i in range(0, len(s), 4))


def document_title(invoice: Invoice) -> str:
    """Translated document type, e.g. ``Rechnung`` or ``Credit note``."""
    return tr(INVOICE_TYPES.get(invoice.type_code, "Invoice"), invoice.language)


def _wrap(text: str, font: str, size: float, width: float) -> list[str]:
    """Word-wrap ``text`` to ``width``. Words that are too long are broken across lines –
    text is never truncated."""
    def fits(value: str) -> bool:
        return pdfmetrics.stringWidth(value, font, size) <= width

    out: list[str] = []
    for paragraph in text.splitlines():
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if fits(candidate):
                line = candidate
                continue
            if line:
                out.append(line)
            while len(word) > 1 and not fits(word):
                n = len(word) - 1
                while n > 1 and not fits(word[:n]):
                    n -= 1
                out.append(word[:n])
                word = word[n:]
            line = word
        if line:
            out.append(line)
    return out


def _shrink_to_fit(text: str, font: str, size: float, width: float, min_size: float) -> float:
    """Font size at which ``text`` fits on one line, but not below ``min_size``."""
    while size > min_size and pdfmetrics.stringWidth(text, font, size) > width:
        size = round(size - 0.25, 2)
    return size


def _p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(text).replace("\n", "<br/>"), style)


# ----------------------------------------------------------------- rendering

def render_pdf(invoice: Invoice, totals: Totals | None = None) -> bytes:
    """Render the visual invoice as PDF bytes (before the PDF/A-3 conversion)."""
    _register_fonts()
    totals = totals or compute(invoice)
    lang = invoice.language

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    buf = io.BytesIO()
    accent_rgb = rgb(invoice.design.accent_color)
    accent = colors.Color(*accent_rgb)

    styles = {
        # design colours (letterhead, table, footer)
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

    title = document_title(invoice)
    header = _header_layout(invoice)
    footer = _footer_layout(invoice)
    later_head_size = _shrink_to_fit(f"{invoice.seller.name} · {title} {invoice.number}",
                                     FONT, 8, PAGE_W - LEFT - RIGHT, 6.5)
    later_head = _wrap(f"{invoice.seller.name} · {title} {invoice.number}", FONT,
                       later_head_size, PAGE_W - LEFT - RIGHT)
    later_top = max(20 * mm, 13 * mm + len(later_head) * 3.2 * mm + 3 * mm)
    doc = BaseDocTemplate(
        buf, pagesize=A4, leftMargin=LEFT, rightMargin=RIGHT, topMargin=later_top,
        bottomMargin=footer.bottom_margin, title=f"{title} {invoice.number}",
        author=invoice.seller.name, creator=f"{APP_NAME} {__version__}",
        # the default would be Helvetica (not embedded) – not allowed in PDF/A
        initialFontName=FONT, initialFontSize=9,
    )
    width = PAGE_W - LEFT - RIGHT
    first_frame = Frame(LEFT, doc.bottomMargin, width,
                        PAGE_H - header.content_top - doc.bottomMargin,
                        id="first", leftPadding=0, rightPadding=0, topPadding=0)
    later_frame = Frame(LEFT, doc.bottomMargin, width, PAGE_H - later_top - doc.bottomMargin,
                        id="later", leftPadding=0, rightPadding=0, topPadding=0)

    def on_first(canvas, _doc):
        _draw_letterhead(canvas, invoice, header, styles)
        _draw_footer(canvas, invoice, footer, styles)

    def on_later(canvas, _doc):
        canvas.setFont(FONT, later_head_size)
        canvas.setFillColor(GREY)
        for i, line in enumerate(later_head):
            canvas.drawString(LEFT, PAGE_H - 13 * mm - i * 3.2 * mm, line)
        _draw_footer(canvas, invoice, footer, styles)

    doc.addPageTemplates([
        PageTemplate(id="First", frames=[first_frame], onPage=on_first,
                     autoNextPageTemplate="Later"),
        PageTemplate(id="Later", frames=[later_frame], onPage=on_later),
    ])

    story = []
    story.append(_p(t("{title} no. {number}", title=title, number=invoice.number),
                    styles["title"]))
    story.append(Spacer(1, 4 * mm))
    intro = fill_placeholders(invoice.design.intro_text.strip(), invoice, totals.due_payable)
    if intro:
        story.append(_p(intro, styles["body"]))
        story.append(Spacer(1, 4 * mm))
    if invoice.note.strip():
        story.append(_p(invoice.note.strip(), styles["body"]))
        story.append(Spacer(1, 4 * mm))
    if invoice.preceding_invoice.strip():
        ref = t("Reference: invoice no. {number}", number=invoice.preceding_invoice.strip())
        if invoice.preceding_invoice_date:
            ref += " " + t("of {date}", date=fmt_date(invoice.preceding_invoice_date, lang))
        story.append(_p(ref, styles["body"]))
        story.append(Spacer(1, 3 * mm))
    if not invoice.ship_to.is_empty:
        story.append(_p(t("Delivery address: {address}",
                          address=", ".join(_party_lines(invoice.ship_to, invoice))),
                        styles["body"]))
        story.append(Spacer(1, 3 * mm))

    story.append(_items_table(invoice, totals, styles, width))
    story.append(Spacer(1, 3 * mm))
    story.append(KeepTogether(_totals_table(invoice, totals, styles, width)))
    story.append(Spacer(1, 6 * mm))
    if totals.prepayments:
        story.append(_prepayment_table(invoice, totals, styles, width))
        story.append(Spacer(1, 6 * mm))

    has_vat = any(b.category in VAT_SHOWN for b in totals.breakdown)
    for b in totals.breakdown:
        if b.exemption_reason:
            if has_vat:
                abbreviation = t(VAT_ABBREVIATIONS.get(b.category, b.category))
                prefix = t("Note ({category})", category=abbreviation)
            else:
                prefix = t("Note")
            story.append(_p(f"{prefix}: {b.exemption_reason}", styles["bold"]))
    if any(b.exemption_reason for b in totals.breakdown):
        story.append(Spacer(1, 3 * mm))

    story.extend(_payment_block(invoice, totals, styles))
    closing = fill_placeholders(invoice.design.closing_text.strip(), invoice, totals.due_payable)
    if closing:
        story.append(Spacer(1, 6 * mm))
        story.append(_p(closing, styles["body"]))
    # Closing block: VAT summary only if the XML states VAT (categories S/Z)
    if has_vat:
        story.append(Spacer(1, 5 * mm))
        story.append(_tax_summary(invoice, totals, styles, width))
    doc.build(story)
    return buf.getvalue()


LOGO_TOP = 12 * mm


def _logo_placement(invoice: Invoice) -> tuple[bytes, float, float, float] | None:
    """(PNG, x, width, height) in points, or ``None`` if there is no usable logo."""
    if not invoice.logo.present:
        return None
    try:
        png = logo_png(invoice.logo)
        w_mm, h_mm = box_mm(invoice.logo, png)
    except LogoError:
        return None  # an invalid logo is left out (validation reports a warning)
    w, h = float(w_mm) * mm, float(h_mm) * mm
    x = LEFT if invoice.logo.position == "left" else PAGE_W - RIGHT - w
    return png, x, w, h


def _country_name(code: str, lang: str) -> str:
    return tr(COUNTRIES.get(code, code), lang)


def _party_lines(party: Party, invoice: Invoice) -> list[str]:
    a = party.address
    lines = [party.name, a.line1, a.line2, f"{a.postcode} {a.city}".strip()]
    if a.country and a.country != invoice.seller.address.country:
        lines.append(_country_name(a.country, invoice.language))
    return [x for x in lines if x]


def _address_lines(invoice: Invoice) -> list[str]:
    s, b = invoice.seller, invoice.buyer
    attn = b.contact_name and tr("Attn. {name}", invoice.language, name=b.contact_name)
    addr = [b.name, attn, b.address.line1, b.address.line2,
            f"{b.address.postcode} {b.address.city}".strip()]
    if b.address.country and b.address.country != s.address.country:
        addr.append(_country_name(b.address.country, invoice.language).upper())
    return [x for x in addr if x]


def _info_rows(invoice: Invoice) -> list[tuple[str, str]]:
    b = invoice.buyer
    lang = invoice.language

    def t(text: str) -> str:
        return tr(text, lang)

    info = [(t("Invoice number"), invoice.number),
            (t("Invoice date"), fmt_date(invoice.issue_date, lang))]
    if invoice.delivery_date:
        info.append((t("Delivery date"), fmt_date(invoice.delivery_date, lang)))
    if invoice.period_start and invoice.period_end:
        info.append((t("Service period"), f"{fmt_date(invoice.period_start, lang)} – "
                                          f"{fmt_date(invoice.period_end, lang)}"))
    if invoice.due_date:
        info.append((t("Due date"), fmt_date(invoice.due_date, lang)))
    if invoice.order_reference:
        info.append((t("Your order"), invoice.order_reference))
    if invoice.contract_reference:
        info.append((t("Contract"), invoice.contract_reference))
    if invoice.buyer_reference:
        label = "Leitweg-ID" if invoice.profile == "XRECHNUNG" else t("Your reference")
        info.append((label, invoice.buyer_reference))
    if b.party_id:
        info.append((t("Customer number"), b.party_id))
    if b.vat_id:
        info.append((t("Your VAT ID"), b.vat_id))
    return info


@dataclass
class _Text:
    """A line of text on the page (letterhead or footer)."""

    x: float
    y: float
    text: str
    font: str = FONT
    size: float = 8.5
    color: object = GREY
    align: str = "left"           # "left", "right" or "center"


@dataclass
class _Header:
    texts: list[_Text]
    logo: tuple[bytes, float, float, float] | None
    rule_y: float                 # line under the sender line of the address field
    content_top: float            # distance of the content from the top of page 1


ADDRESS_X, ADDRESS_W = 20 * mm, 85 * mm   # DIN 5008 address field
INFO_X = 120 * mm
TOP_BLOCK_W = 80 * mm                     # right-hand sender block (address, company details)


def _header_layout(invoice: Invoice) -> _Header:
    """Positions of all texts on top of page 1. Long texts wrap; nothing is truncated."""
    s = invoice.seller
    lang = invoice.language
    right_edge = PAGE_W - RIGHT
    texts: list[_Text] = []
    name_size, name_y, line_y, line_step = 16.0, PAGE_H - 22 * mm, PAGE_H - 27 * mm, 3.8 * mm
    name_max_width = PAGE_W - LEFT - RIGHT

    logo = _logo_placement(invoice)
    if logo is not None:
        _png, x, w, h = logo
        if invoice.logo.position == "left":
            name_max_width = right_edge - (x + w + 6 * mm)
        else:
            # the sender block moves below the logo
            name_size = 11.0
            name_y = PAGE_H - LOGO_TOP - h - 5 * mm
            line_y = name_y - 4.2 * mm
            line_step = 3.5 * mm

    # company name top right: shrunk (not below 9 pt) and wrapped if it is still too long
    name_size = _shrink_to_fit(s.name, FONT_BOLD, name_size, name_max_width, 9)
    name_lines = _wrap(s.name, FONT_BOLD, name_size, name_max_width)
    for i, line in enumerate(name_lines):
        texts.append(_Text(right_edge, name_y - i * name_size * 1.2, line, FONT_BOLD,
                           name_size, "accent", "right"))
    y = line_y - max(len(name_lines) - 1, 0) * name_size * 1.2
    block_w = min(name_max_width, TOP_BLOCK_W)
    lines = [s.address.line1, s.address.line2,
             f"{s.address.postcode} {s.address.city}".strip(),
             _country_name(s.address.country, lang)]
    for line in [x for x in lines if x]:
        for part in _wrap(line, FONT, 8.5, block_w):
            texts.append(_Text(right_edge, y, part, FONT, 8.5, GREY, "right"))
            y -= line_step
    if invoice.design.legal_info_top:
        y -= 1 * mm
        for statement in legal_info_parts(s, lang):
            for part in _wrap(statement, FONT, 7.5, block_w):
                texts.append(_Text(right_edge, y, part, FONT, 7.5, GREY, "right"))
                y -= 3.3 * mm
    sender_bottom = y + line_step   # baseline of the last line of the sender block

    # address field (DIN 5008 form B: 45 mm from the top, 20 mm from the left)
    top = PAGE_H - 45 * mm
    sender = " · ".join(x for x in [s.name, s.address.line1,
                                    f"{s.address.postcode} {s.address.city}".strip()] if x)
    sender_size = _shrink_to_fit(sender, FONT, 7, ADDRESS_W, 5.5)
    sender_lines = _wrap(sender, FONT, sender_size, ADDRESS_W)
    for i, line in enumerate(reversed(sender_lines)):     # extra lines go upwards
        texts.append(_Text(ADDRESS_X, top - 5 * mm + i * sender_size * 1.2, line, FONT,
                           sender_size))
    y = top - 11 * mm
    for i, line in enumerate(_address_lines(invoice)):
        font = FONT_BOLD if i == 0 else FONT
        for part in _wrap(line, font, 10, ADDRESS_W):
            texts.append(_Text(ADDRESS_X, y, part, font, 10, colors.black))
            y -= 4.6 * mm
    address_bottom = y + 4.6 * mm

    # information block on the right, below the sender block if that reaches down here
    y = min(top - 6 * mm, sender_bottom - 6 * mm)
    for label, value in _info_rows(invoice):
        label_w = pdfmetrics.stringWidth(label, FONT, 8.5)
        texts.append(_Text(INFO_X, y, label, FONT, 8.5, GREY))
        value_w = right_edge - INFO_X - label_w - 3 * mm
        for part in _wrap(value, FONT, 8.5, value_w) or [""]:
            texts.append(_Text(right_edge, y, part, FONT, 8.5, colors.black, "right"))
            y -= 4.4 * mm
    info_bottom = y + 4.4 * mm

    depth = PAGE_H - min(address_bottom, info_bottom) + 3 * mm
    return _Header(texts, logo, top - 6 * mm, max(depth, 85 * mm) + 8 * mm)


def _content_top(invoice: Invoice) -> float:
    """Top of the content on page 1: below the address field and info block (min. 85 mm)."""
    return _header_layout(invoice).content_top


def _draw_texts(canvas, texts: list[_Text], accent) -> None:
    for item in texts:
        canvas.setFont(item.font, item.size)
        canvas.setFillColor(accent if item.color == "accent" else item.color)
        if item.align == "right":
            canvas.drawRightString(item.x, item.y, item.text)
        elif item.align == "center":
            canvas.drawCentredString(item.x, item.y, item.text)
        else:
            canvas.drawString(item.x, item.y, item.text)


def _draw_letterhead(canvas, invoice: Invoice, header: _Header, styles) -> None:
    if header.logo is not None:
        png, x, w, h = header.logo
        canvas.drawImage(ImageReader(io.BytesIO(png)), x, PAGE_H - LOGO_TOP - h,
                         width=w, height=h)
    _draw_texts(canvas, header.texts, styles["accent_color"])
    canvas.setStrokeColor(GREY)
    canvas.setLineWidth(0.3)
    canvas.line(ADDRESS_X, header.rule_y, ADDRESS_X + ADDRESS_W, header.rule_y)


FOOTER_SIZE, FOOTER_STEP = 6.8, 3.2 * mm
NOTICE_SIZE, NOTICE_STEP = 6.5, 2.9 * mm


@dataclass
class _Footer:
    texts: list[_Text]
    rule_y: float                 # accent line above the footer columns
    bottom_margin: float          # the content ends above this height


def _footer_layout(invoice: Invoice) -> _Footer:
    """Footer of every page. It grows upwards with its content; nothing is truncated."""
    s, bank = invoice.seller, invoice.bank
    lang = invoice.language

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    total_w = PAGE_W - LEFT - RIGHT
    texts: list[_Text] = []
    profile = PROFILES[invoice.profile]["xmp_level"]
    notice = _wrap(t("E-invoice according to ZUGFeRD 2.5 / Factur-X 1.09 (profile "
                     "{profile}). The embedded structured data is authoritative.",
                     profile=profile), FONT_ITALIC, NOTICE_SIZE, total_w - 22 * mm)
    top = 9 * mm + (len(notice) - 1) * NOTICE_STEP
    for i, line in enumerate(notice):
        texts.append(_Text(LEFT, top - i * NOTICE_STEP, line, FONT_ITALIC, NOTICE_SIZE))
    cursor = top + 4 * mm

    # full-width lines, from the bottom up: footer note, company law details
    blocks = [fill_placeholders(invoice.design.footer_note.strip(), invoice)]
    if not invoice.design.legal_info_top:
        blocks.insert(0, legal_info_text(s, lang))
    for block in reversed(blocks):
        lines = _wrap(block, FONT, FOOTER_SIZE, total_w)
        top = cursor + (len(lines) - 1) * FOOTER_STEP
        for i, line in enumerate(lines):
            texts.append(_Text(LEFT + total_w / 2, top - i * FOOTER_STEP, line, FONT,
                               FOOTER_SIZE, GREY, "center"))
        if lines:
            cursor = top + FOOTER_STEP

    # the register number moves to the company law details if a register court is given
    cols = [
        [s.name, s.address.line1, f"{s.address.postcode} {s.address.city}".strip()],
        [s.contact_name, s.phone and t("Tel. {phone}", phone=s.phone), s.email],
        [s.vat_id and t("VAT ID: {vat_id}", vat_id=s.vat_id),
         s.tax_number and t("Tax no.: {number}", number=s.tax_number),
         "" if register_text(s) else s.legal_id],
        [bank.bank_name, bank.iban and f"IBAN: {fmt_iban(bank.iban)}",
         bank.bic and f"BIC: {bank.bic}"],
    ]
    shares = [0.22, 0.26, 0.22, 0.30]
    wrapped: list[list[tuple[str, float]]] = []
    for share, col in zip(shares, cols, strict=True):
        col_w = share * total_w - 2 * mm
        lines = []
        for entry in [e for e in col if e]:
            # shrink a little first (e.g. long e-mail addresses), wrap only if still too long
            size = _shrink_to_fit(entry, FONT, FOOTER_SIZE, col_w, 5.4)
            lines.extend((part, size) for part in _wrap(entry, FONT, size, col_w))
        wrapped.append(lines)
    rows = max(3, *(len(col) for col in wrapped))
    col_top = max(16.1 * mm, cursor) + (rows - 1) * FOOTER_STEP
    x = LEFT
    for share, col in zip(shares, wrapped, strict=True):
        for i, (line, size) in enumerate(col):
            texts.append(_Text(x, col_top - i * FOOTER_STEP, line, FONT, size))
        x += share * total_w
    rule_y = col_top + 3.5 * mm
    return _Footer(texts, rule_y, max(32 * mm, rule_y + 6 * mm))


def _draw_footer(canvas, invoice: Invoice, footer: _Footer, styles) -> None:
    canvas.setStrokeColor(styles["accent_color"])
    canvas.setLineWidth(0.6)
    canvas.line(LEFT, footer.rule_y, PAGE_W - RIGHT, footer.rule_y)
    _draw_texts(canvas, footer.texts, styles["accent_color"])
    canvas.setFont(FONT_ITALIC, NOTICE_SIZE)
    canvas.setFillColor(GREY)
    canvas.drawRightString(PAGE_W - RIGHT, 9 * mm,
                           tr("Page {n}", invoice.language, n=canvas.getPageNumber()))


def _items_table(invoice: Invoice, totals: Totals, st, width: float) -> Table:
    lang = invoice.language

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    show_vat = any(i.vat_category in VAT_SHOWN for i in invoice.items)
    head = [_p(t("Pos."), st["head"]), _p(t("Description"), st["head"]),
            _p(t("Qty"), st["head_r"]), _p(t("Unit"), st["head"]),
            _p(t("Unit price"), st["head_r"]), _p(t("VAT"), st["head_r"]),
            _p(t("Amount"), st["head_r"])]
    rows = [head]
    for idx, item in enumerate(invoice.items, start=1):
        desc = [_p(item.name, st["cell"])]
        extra = " · ".join(x for x in [item.item_id and t("Item no. {id}", id=item.item_id),
                                       item.description] if x)
        if extra:
            desc.append(_p(extra, st["cell_desc"]))
        if item.base_quantity != 1:
            desc.append(_p(t("Base quantity: {quantity}",
                             quantity=fmt_number(item.base_quantity, lang)), st["cell_desc"]))
        base = line_base(item)
        for ac in item.allowances_charges:
            amount = line_ac_amount(ac, base)
            label = t("Charge") if ac.is_charge else t("Allowance")
            if ac.percent:
                label += f" {fmt_rate(ac.percent, lang)}"
            if ac.reason.strip():
                label += f": {ac.reason.strip()}"
            signed = amount if ac.is_charge else -amount
            desc.append(_p(f"{label} ({fmt_money(signed, invoice.currency, lang)})",
                           st["cell_desc"]))
        if item.vat_category in VAT_SHOWN:
            vat = fmt_rate(effective_rate(item), lang)
        else:
            vat = t(VAT_ABBREVIATIONS.get(item.vat_category, item.vat_category))
        rows.append([
            _p(str(idx), st["cell"]), desc, _p(fmt_number(item.quantity, lang), st["cell_r"]),
            _p(t(UNITS[item.unit]) if item.unit in UNITS else item.unit, st["cell"]),
            _p(fmt_price(item.unit_price, invoice.currency, lang), st["cell_r"]),
            _p(vat, st["cell_r"]),
            _p(fmt_money(line_net(item), invoice.currency, lang), st["cell_r"]),
        ])
    col = [13 * mm, None, 16 * mm, 22 * mm, 23 * mm, 14 * mm, 25 * mm]
    # widen the quantity, price and amount columns for large numbers (no line breaks)
    padding = 14  # left and right cell padding (6 pt each) plus a little air
    for index, texts in ((2, [fmt_number(i.quantity, lang) for i in invoice.items]),
                         (4, [fmt_price(i.unit_price, invoice.currency, lang)
                              for i in invoice.items]),
                         (6, [fmt_money(line_net(i), invoice.currency, lang)
                              for i in invoice.items])):
        needed = max((pdfmetrics.stringWidth(x, FONT, 9) for x in texts), default=0) + padding
        col[index] = max(col[index], needed)
    if not show_vat:  # no VAT in the XML → no VAT column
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


def _tax_label(b: TaxBreakdown, lang: str) -> str:
    """Label of a VAT row (categories S/Z only), e.g. ``USt 19 %`` / ``VAT 19%``."""
    return f"{tr('VAT', lang)} {fmt_rate(b.rate, lang)}"


def _tax_summary(invoice: Invoice, totals: Totals, st, width: float) -> KeepTogether:
    """Closing block "Tax type: value added tax (VAT)" with one row per category/rate."""
    cur = invoice.currency
    lang = invoice.language

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    head_style = ParagraphStyle("taxhead", parent=st["head"], fontSize=7.5, leading=9)
    head_r = ParagraphStyle("taxhead_r", parent=head_style, alignment=TA_RIGHT)
    cell = ParagraphStyle("taxcell", parent=st["cell"], fontSize=7.8, leading=9.5)
    cell_r = ParagraphStyle("taxcell_r", parent=cell, alignment=TA_RIGHT)
    rows = [[_p(t("Tax type"), head_style), _p(t("Category"), head_style),
             _p(t("Rate"), head_r), _p(t("Net amount"), head_r), _p(t("Tax amount"), head_r),
             _p(t("Gross amount"), head_r)]]
    for b in totals.breakdown:
        meta = VAT_CATEGORIES.get(b.category, {})
        shown = b.category in VAT_SHOWN
        rows.append([
            _p(t("VAT") if shown else "–", cell),
            _p(f"{b.category} – {t(meta.get('short', ''))}", cell),
            _p(fmt_rate(b.rate, lang) if shown else "–", cell_r),
            _p(fmt_money(b.basis, cur, lang), cell_r),
            _p(fmt_money(b.tax, cur, lang) if shown else "–", cell_r),
            _p(fmt_money(b.basis + b.tax, cur, lang), cell_r),
        ])
    bold_r = ParagraphStyle("taxsum_r", parent=cell_r, fontName=FONT_BOLD)
    rows.append([_p(t("Total"), ParagraphStyle("taxsum", parent=cell, fontName=FONT_BOLD)),
                 "", "",
                 _p(fmt_money(totals.tax_basis_total, cur, lang), bold_r),
                 _p(fmt_money(totals.tax_total, cur, lang), bold_r),
                 _p(fmt_money(totals.grand_total, cur, lang), bold_r)])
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
    return KeepTogether([_p(t("Tax type: {label}", label=t(TAX_TYPE_LABEL)), title),
                         Spacer(1, 1 * mm), table])


def _totals_table(invoice: Invoice, totals: Totals, st, width: float) -> Table:
    cur = invoice.currency
    lang = invoice.language

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    def money(value: Decimal) -> str:
        return fmt_money(value, cur, lang)

    vat_groups = [b for b in totals.breakdown if b.category in VAT_SHOWN]
    rows: list = []
    if invoice.allowances_charges:
        rows.append([t("Total of lines"), money(totals.line_total)])
        for ac in invoice.allowances_charges:
            label = t("Charge") if ac.is_charge else t("Allowance")
            if ac.reason.strip():
                label = f"{label}: {ac.reason.strip()}"
            rows.append([label, money(ac.amount if ac.is_charge else -ac.amount)])
    if vat_groups:  # VAT is only stated if the XML states it (S/Z)
        rows.append([t("Net total"), money(totals.tax_basis_total)])
        for b in vat_groups:
            rows.append([t("{label} on {amount}", label=_tax_label(b, lang),
                           amount=money(b.basis)), money(b.tax)])
    grand_row = len(rows)
    rows.append([t("Total amount"), money(totals.grand_total)])
    info_rows = []   # informational rows (prepayment details), printed in grey
    if totals.prepayments:
        info_rows.append(len(rows))
        rows.append([t("Prepayments (net)"), money(totals.prepayment_net)])
        for rate, tax in _prepayment_taxes(totals).items():
            info_rows.append(len(rows))
            rows.append([t("Prepayments ({label})",
                           label=f"{t('VAT')} {fmt_rate(rate, lang)}"), money(tax)])
    if totals.prepaid:
        rows.append([t("Already paid"), money(-totals.prepaid)])
        rows.append([t("Amount due"), money(totals.due_payable)])
    last = len(rows) - 1

    def cell(text: str, row: int) -> Paragraph:
        # paragraphs wrap long labels (e.g. allowance reasons) instead of overflowing
        style = ParagraphStyle(
            "total", fontName=FONT_BOLD if row in (grand_row, last) else FONT, fontSize=9,
            leading=11, alignment=TA_RIGHT,
            textColor=GREY if row in info_rows else colors.black)
        return _p(text, style)

    rows = [[cell(text, r) for text in row] for r, row in enumerate(rows)]
    table = Table(rows, colWidths=[width - 40 * mm, 40 * mm], hAlign="RIGHT")
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEABOVE", (0, grand_row), (-1, grand_row), 0.6, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return table


def _payment_block(invoice: Invoice, totals: Totals, st) -> list:
    lang = invoice.language
    cur = invoice.currency

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    out = []
    if invoice.payment_terms.strip():
        out.append(_p(t("Payment terms: {terms}", terms=invoice.payment_terms.strip()),
                      st["body"]))
    discount = cash_discount_amount(invoice, totals)
    if discount:
        out.append(_p(t("If paid within {days} days of the invoice date, a {percent} early "
                        "payment discount ({amount}) may be deducted; amount to pay: {net}.",
                        days=invoice.cash_discount_days,
                        percent=fmt_rate(invoice.cash_discount_percent, lang),
                        amount=fmt_money(discount, cur, lang),
                        net=fmt_money(totals.due_payable - discount, cur, lang)), st["body"]))
    bank = invoice.bank
    reference = (t("Payment reference: {reference}", reference=invoice.payment_reference)
                 if invoice.payment_reference else "")
    if invoice.payment_means in PAYMENT_MEANS_NEED_IBAN and bank.iban:
        account = f"IBAN {fmt_iban(bank.iban)}" + (f", BIC {bank.bic}" if bank.bic else "")
        if bank.bank_name:
            account += f" ({bank.bank_name})"
        if invoice.due_date:
            text = t("Please transfer {amount} by {date} to the following account: {account}.",
                     amount=fmt_money(totals.due_payable, cur, lang),
                     date=fmt_date(invoice.due_date, lang), account=account)
        else:
            text = t("Please transfer {amount} to the following account: {account}.",
                     amount=fmt_money(totals.due_payable, cur, lang), account=account)
        if reference:
            text += f" {reference}."
        out.append(Spacer(1, 2 * mm))
        payload = epc_payload(invoice, totals.due_payable) if invoice.design.payment_qr else None
        if payload:
            out.append(_with_qr(_p(text, st["body"]), payload, t("Scan to pay"), st))
        else:
            out.append(_p(text, st["body"]))
    elif invoice.payment_means in PAYMENT_MEANS_DIRECT_DEBIT:
        amount = fmt_money(totals.due_payable, cur, lang)
        if invoice.due_date:
            text = t("The amount of {amount} will be collected by SEPA direct debit from your "
                     "account {iban} on or after {date}.", amount=amount,
                     iban=fmt_iban(invoice.debtor_iban), date=fmt_date(invoice.due_date, lang))
        else:
            text = t("The amount of {amount} will be collected by SEPA direct debit from your "
                     "account {iban}.", amount=amount, iban=fmt_iban(invoice.debtor_iban))
        text += " " + t("Mandate reference: {mandate}, creditor ID: {creditor}.",
                        mandate=invoice.mandate_reference, creditor=invoice.creditor_id)
        if reference:
            text += f" {reference}."
        out.append(Spacer(1, 2 * mm))
        out.append(_p(text, st["body"]))
    elif invoice.payment_means:
        means = t(PAYMENT_MEANS.get(invoice.payment_means, ""))
        out.append(_p(t("Payment method: {means}", means=means), st["body"]))
    return out


QR_SIZE = 24 * mm


def _with_qr(paragraph: Paragraph, payload: str, caption: str, st) -> Table:
    """Payment text with the GiroCode (EPC QR code) on its right."""
    caption_style = ParagraphStyle("qrcaption", parent=st["small"], alignment=1, fontSize=6.5,
                                   leading=8)
    width = PAGE_W - LEFT - RIGHT
    table = Table([[paragraph, [qr_flowable(payload, QR_SIZE), _p(caption, caption_style)]]],
                  colWidths=[width - QR_SIZE - 6 * mm, QR_SIZE + 6 * mm])
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ("FONTNAME", (0, 0), (-1, -1), FONT),   # the default would be Helvetica
    ]))
    return KeepTogether([table])


def prepayment_note(invoice: Invoice, totals: Totals) -> str:
    """Plain-text list of the deducted prepayments (invoice note BT-22 in the XML)."""
    lang = invoice.language
    cur = invoice.currency

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    def money(value: Decimal) -> str:
        return fmt_money(value, cur, lang)

    lines = [t("Prepayments made (deducted):")]
    for p in totals.prepayments:
        ref = p.prepayment.number.strip()
        if p.prepayment.issue_date:
            ref += " " + t("of {date}", date=fmt_date(p.prepayment.issue_date, lang))
        lines.append(t("{reference}: net {net}, VAT {rate} {tax}, gross {gross}",
                       reference=ref, net=money(p.net),
                       rate=fmt_rate(p.prepayment.vat_rate if p.prepayment.vat_category
                                     in VAT_SHOWN else Decimal(0), lang),
                       tax=money(p.tax), gross=money(p.gross)))
    lines.append(t("Total: net {net}, VAT {tax}, gross {gross}", net=money(totals.prepayment_net),
                   tax=money(totals.prepayment_tax), gross=money(totals.prepayment_gross)))
    return "\n".join(lines)


def _prepayment_taxes(totals: Totals) -> dict[Decimal, Decimal]:
    """VAT of the prepayment invoices grouped by rate (only rates with VAT)."""
    out: dict[Decimal, Decimal] = {}
    for p in totals.prepayments:
        if p.prepayment.vat_category in VAT_SHOWN and p.tax:
            rate = p.prepayment.vat_rate
            out[rate] = out.get(rate, Decimal("0")) + p.tax
    return out


def _prepayment_table(invoice: Invoice, totals: Totals, st, width: float) -> KeepTogether:
    """Block "Prepayments made" with one row per deducted prepayment invoice."""
    cur = invoice.currency
    lang = invoice.language

    def t(text: str, **values) -> str:
        return tr(text, lang, **values)

    def money(value: Decimal) -> str:
        return fmt_money(value, cur, lang)

    head = ParagraphStyle("pphead", parent=st["cell"], fontSize=7.8, leading=9.5,
                          textColor=GREY)
    head_r = ParagraphStyle("pphead_r", parent=head, alignment=TA_RIGHT)
    cell = ParagraphStyle("ppcell", parent=st["cell"], fontSize=7.8, leading=9.5)
    cell_r = ParagraphStyle("ppcell_r", parent=cell, alignment=TA_RIGHT)
    bold = ParagraphStyle("ppbold", parent=cell, fontName=FONT_BOLD)
    bold_r = ParagraphStyle("ppbold_r", parent=cell_r, fontName=FONT_BOLD)
    rows = [[_p(t("Invoice no."), head), _p(t("Invoice date"), head),
             _p(t("Payment date"), head), _p(t("Net"), head_r), _p(t("VAT"), head_r),
             _p(t("Gross"), head_r)]]
    for p in totals.prepayments:
        pre = p.prepayment
        rate = pre.vat_rate if pre.vat_category in VAT_SHOWN else Decimal("0")
        rows.append([_p(pre.number, cell), _p(fmt_date(pre.issue_date, lang), cell),
                     _p(fmt_date(pre.payment_date, lang), cell), _p(money(p.net), cell_r),
                     _p(f"{money(p.tax)} ({fmt_rate(rate, lang)})", cell_r),
                     _p(money(p.gross), cell_r)])
    rows.append([_p(t("Total"), bold), "", "", _p(money(totals.prepayment_net), bold_r),
                 _p(money(totals.prepayment_tax), bold_r),
                 _p(money(totals.prepayment_gross), bold_r)])
    col = [None, 28 * mm, 28 * mm, 25 * mm, 30 * mm, 25 * mm]
    col[0] = width - sum(c for c in col if c)
    table = Table(rows, colWidths=col, repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), FONT),       # the default would be Helvetica
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEABOVE", (0, -1), (-1, -1), 0.6, st["accent_color"]),
        ("TOPPADDING", (0, 0), (-1, -1), 1.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
        ("LEFTPADDING", (0, 0), (0, -1), 0),
    ]))
    title = ParagraphStyle("pptitle", parent=st["bold"], fontSize=9, leading=11)
    return KeepTogether([_p(t("Prepayments made"), title), Spacer(1, 1 * mm), table])
