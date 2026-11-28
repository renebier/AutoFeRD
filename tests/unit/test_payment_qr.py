"""GiroCode / EPC QR code on the visual invoice."""

import io
from decimal import Decimal as D

import pikepdf
import pytest
from pypdf import PdfReader

from autoferd.calc import compute
from autoferd.payment_qr import epc_payload, qr_flowable, qr_modules
from autoferd.pdf_render import render_pdf
from autoferd.samples import sample_direct_debit, sample_small_business


def test_payload_fields(invoice):
    payload = epc_payload(invoice, D("1665.12"))
    assert payload.split("\n") == [
        "BCD", "002", "1", "SCT", "BYLADEM1001", "Muster Software GmbH",
        "DE02120300000000202051", "EUR1665.12", "", "", "RE-2026-0001"]


def test_payload_uses_payment_reference_and_seller_name(invoice):
    invoice.bank.account_name = ""
    invoice.bank.iban = "de02 1203 0000 0000 2020 51"
    invoice.payment_reference = "Kunde 4711   Rechnung 1"
    lines = epc_payload(invoice, D("10")).split("\n")
    assert lines[5] == "Muster Software GmbH" and lines[6] == "DE02120300000000202051"
    assert lines[10] == "Kunde 4711 Rechnung 1"


@pytest.mark.parametrize("change", [
    lambda i: setattr(i, "payment_means", "10"),
    lambda i: setattr(i, "currency", "CHF"),
    lambda i: setattr(i.bank, "iban", ""),
    lambda i: (setattr(i.bank, "account_name", ""), setattr(i.seller, "name", "")),
])
def test_no_payload(invoice, change):
    change(invoice)
    assert epc_payload(invoice, D("10")) is None


@pytest.mark.parametrize("amount", ["0", "-5", "1000000000"])
def test_amount_limits(invoice, amount):
    assert epc_payload(invoice, D(amount)) is None


def test_too_long_payload_rejected(invoice):
    invoice.seller.name = invoice.bank.account_name = "Ä" * 70
    invoice.payment_reference = "Ü" * 140
    assert epc_payload(invoice, D("1")) is None


def test_flowable_size_and_matrix():
    payload = "BCD\n002\n1\nSCT\n\nX\nDE02120300000000202051\nEUR1.00"
    assert qr_flowable(payload, 60).wrap(500, 500) == (60, 60)
    modules = qr_modules(payload)
    assert len(modules) >= 21 and all(len(row) == len(modules) for row in modules)
    assert modules[0][:7] == [True] * 7          # finder pattern


def _vector_ops(data: bytes) -> int:
    with pikepdf.open(io.BytesIO(data)) as pdf:
        return sum(1 for op in pikepdf.parse_content_stream(pdf.pages[0]) if str(op[1]) == "re")


class TestInPdf:
    def test_qr_printed_with_caption(self, invoice):
        text = PdfReader(io.BytesIO(render_pdf(invoice))).pages[0].extract_text()
        assert "Scannen und zahlen" in text

    def test_qr_can_be_switched_off(self, invoice):
        with_qr = render_pdf(invoice)
        invoice.design.payment_qr = False
        without = render_pdf(invoice)
        assert "Scannen und zahlen" not in PdfReader(io.BytesIO(without)).pages[0].extract_text()
        assert _vector_ops(with_qr) > _vector_ops(without) + 100   # QR modules as rectangles

    def test_no_qr_for_direct_debit(self):
        text = PdfReader(io.BytesIO(render_pdf(sample_direct_debit()))).pages[0].extract_text()
        assert "Scannen und zahlen" not in text

    def test_english_caption(self, invoice):
        invoice.language = "en"
        assert "Scan to pay" in PdfReader(io.BytesIO(render_pdf(invoice))).pages[0].extract_text()

    def test_amount_is_amount_due(self):
        inv = sample_small_business()
        inv.prepaid_amount = D("50")
        assert epc_payload(inv, compute(inv).due_payable).split("\n")[7] == "EUR600.00"
