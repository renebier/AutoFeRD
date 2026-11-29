"""GiroCode / EPC QR code for SEPA credit transfers (EPC069-12, version 002).

Banking apps in the euro area read the code and pre-fill the transfer (recipient,
IBAN, amount, remittance information). The code is printed on the visual invoice only;
it is not part of the XML.
"""

from __future__ import annotations

from decimal import Decimal

from .model import Invoice

MAX_AMOUNT = Decimal("999999999.99")
MAX_BYTES = 331


def _clean(text: str, limit: int) -> str:
    return " ".join((text or "").split())[:limit]


def epc_payload(invoice: Invoice, amount: Decimal) -> str | None:
    """EPC QR payload, or ``None`` if a code cannot be created for this invoice.

    A code is only created for SEPA credit transfers (payment means 58) in EUR with a
    valid amount, an IBAN and an account holder or seller name.
    """
    if invoice.payment_means != "58" or invoice.currency != "EUR":
        return None
    iban = invoice.bank.iban.replace(" ", "").upper()
    name = _clean(invoice.bank.account_name or invoice.seller.name, 70)
    if not iban or not name or not (Decimal("0.01") <= amount <= MAX_AMOUNT):
        return None
    reference = _clean(invoice.payment_reference or invoice.number, 140)
    lines = [
        "BCD",                                      # service tag
        "002",                                      # version (BIC optional in the EEA)
        "1",                                        # character set UTF-8
        "SCT",                                      # SEPA credit transfer
        invoice.bank.bic.replace(" ", "").upper(),
        name,
        iban,
        f"EUR{amount.quantize(Decimal('0.01'))}",
        "",                                         # purpose code
        "",                                         # structured creditor reference (RF…)
        reference,                                  # unstructured remittance information
    ]
    payload = "\n".join(lines)
    return payload if len(payload.encode("utf-8")) <= MAX_BYTES else None


def qr_modules(payload: str) -> list[list[bool]]:
    """QR code matrix (error correction level M) for the payload."""
    from reportlab.graphics.barcode.qr import QrCodeWidget

    widget = QrCodeWidget(payload, barLevel="M")
    widget.qr.make()
    return [[bool(cell) for cell in row] for row in widget.qr.modules]


def qr_flowable(payload: str, size: float, quiet_zone: int = 2):
    """Platypus flowable that draws the QR code as plain filled rectangles.

    The modules are drawn directly on the canvas (no ReportLab ``Drawing``), so no
    font state is touched – a ``Drawing`` would select the non-embedded Helvetica,
    which is not allowed in PDF/A.
    """
    from reportlab.platypus import Flowable

    modules = qr_modules(payload)

    class QrFlowable(Flowable):
        def wrap(self, avail_width, avail_height):
            return size, size

        def draw(self):
            canvas = self.canv
            count = len(modules) + 2 * quiet_zone
            box = size / count
            canvas.saveState()
            canvas.setFillColorRGB(0, 0, 0)
            for r, row in enumerate(modules):
                y = size - (r + quiet_zone + 1) * box
                c = 0
                while c < len(row):
                    if not row[c]:
                        c += 1
                        continue
                    start = c
                    while c < len(row) and row[c]:
                        c += 1
                    canvas.rect((start + quiet_zone) * box, y, (c - start) * box, box,
                                stroke=0, fill=1)
            canvas.restoreState()

    flowable = QrFlowable()
    flowable.width = flowable.height = size
    return flowable
