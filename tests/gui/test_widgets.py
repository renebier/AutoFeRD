"""Form widgets (PartyForm, BankForm, OptionalDate, DeliveryAddressForm)."""

from datetime import date

from autoferd.samples import sample_at, sample_de


def test_party_form_roundtrip_seller(qapp):
    from autoferd.gui.widgets import PartyForm

    form = PartyForm("Steller", seller=True)
    party = sample_de().seller
    form.set_value(party)
    assert form.value() == party


def test_party_form_buyer_has_no_tax_number_or_phone(qapp):
    from autoferd.gui.widgets import PartyForm

    form = PartyForm("Buyer", seller=False)
    assert "tax_number" not in form.fields and "phone" not in form.fields
    party = sample_at().buyer
    form.set_value(party)
    assert form.value() == party


def test_party_form_emits_changed(qapp):
    from autoferd.gui.widgets import PartyForm

    form = PartyForm("Steller", seller=True)
    calls = []
    form.changed.connect(lambda *a: calls.append(a))
    form.fields["name"].setText("Neu")
    form.fields["address.country"].setCurrentIndex(1)
    assert len(calls) >= 2


def test_country_combo_unknown_code_keeps_selection(qapp):
    from autoferd.gui.widgets import PartyForm

    form = PartyForm("Steller", seller=True)
    party = sample_de().seller
    party.address.country = "ZZ"
    form.set_value(party)
    assert form.value().address.country == "DE"


def test_bank_form_roundtrip(qapp):
    from autoferd.gui.widgets import BankForm

    form = BankForm()
    bank = sample_de().bank
    form.set_value(bank)
    assert form.value() == bank


def test_optional_date(qapp):
    from autoferd.gui.widgets import OptionalDate

    w = OptionalDate()
    assert w.value() is None and not w.edit.isEnabled()
    w.set_value(date(2026, 5, 4))
    assert w.value() == date(2026, 5, 4) and w.edit.isEnabled()
    w.set_value(None)
    assert w.value() is None


def test_qdate_conversion(qapp):
    from autoferd.gui.widgets import from_qdate, to_qdate

    assert from_qdate(to_qdate(date(2026, 2, 28))) == date(2026, 2, 28)


def test_delivery_address_form(qapp):
    from autoferd.gui.widgets import DeliveryAddressForm
    from autoferd.model import Address, Party

    form = DeliveryAddressForm()
    assert not form.isChecked() and form.value().is_empty
    party = Party(name="Lager", address=Address("Hafen 1", "", "20457", "Hamburg", "DE"))
    form.set_value(party)
    assert form.isChecked() and form.value() == party
    form.set_value(Party())
    assert not form.isChecked() and form.value().is_empty


def test_combo_labels_translated(qapp):
    from autoferd.codes import UNITS
    from autoferd.gui.widgets import make_combo

    combo = make_combo(UNITS)
    assert combo.itemText(0) == "C62 – Stück"
