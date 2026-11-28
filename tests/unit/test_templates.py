"""Rechnungsvorlagen: Erstellen, Anwenden, Ablage, Import/Export, Migration."""

import json
from datetime import date
from decimal import Decimal as D

import pytest

from autoferd import templates as T  # noqa: N812 (kurzer Alias)
from autoferd.model import Invoice
from autoferd.samples import sample_at, sample_de


@pytest.fixture
def store(tmp_path):
    return T.TemplateStore(tmp_path / "vorlagen")


@pytest.fixture
def full_invoice():
    inv = sample_de()
    inv.design.accent_color = "#00707A"
    inv.design.closing_text = "Mit freundlichen Grüßen\n{ansprechpartner}"
    inv.exemption_reasons = {"E": "Steuerfrei"}
    return inv


class TestNames:
    @pytest.mark.parametrize("name,slug", [
        ("Wartung Müller", "wartung-mueller"), ("  Größe   ÄÖÜ ß ", "groesse-aeoeue-ss"),
        ("A/B: C*D?", "a-b-c-d"), ("!!!", "vorlage"),
    ])
    def test_slugify(self, name, slug):
        assert T.slugify(name) == slug

    @pytest.mark.parametrize("bad", ["", "   ", "x" * 81])
    def test_invalid_names(self, bad):
        with pytest.raises(T.TemplateError):
            T.check_name(bad)

    def test_whitespace_normalised(self):
        assert T.check_name("  Mein   Name ") == "Mein Name"


class TestCreate:
    def test_only_selected_parts_stored(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["gestaltung", "absender"])
        assert tpl.parts == ["absender", "gestaltung"]  # feste Reihenfolge
        assert set(tpl.data) == {"seller", "bank", "logo", "design"}
        assert "number" not in tpl.data and "items" not in tpl.data
        assert tpl.due_days is None  # Zahlung nicht gewählt

    @pytest.mark.parametrize("part,fields", [(k, v[1]) for k, v in T.PARTS.items()])
    def test_part_fields(self, full_invoice, part, fields):
        tpl = T.create_template(full_invoice, "X", [part])
        assert set(tpl.data) == set(fields)

    def test_due_days_from_dates(self, full_invoice):
        full_invoice.issue_date, full_invoice.due_date = date(2026, 1, 1), date(2026, 1, 31)
        assert T.create_template(full_invoice, "X", ["zahlung"]).due_days == 30

    def test_no_due_date(self, full_invoice):
        full_invoice.due_date = None
        assert T.create_template(full_invoice, "X", ["zahlung"]).due_days is None

    def test_template_is_independent_copy(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["positionen"])
        full_invoice.items[0].name = "geändert"
        assert tpl.data["items"][0]["name"] == "Softwarelizenz AutoFERD Pro"

    @pytest.mark.parametrize("parts,msg", [([], "mindestens"), (["foo"], "Unbekannte")])
    def test_invalid_parts(self, full_invoice, parts, msg):
        with pytest.raises(T.TemplateError, match=msg):
            T.create_template(full_invoice, "X", parts)

    def test_summary(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["absender", "zahlung"])
        assert tpl.summary().startswith("Absender, Bankverbindung und Logo, Zahlung")


class TestApply:
    def test_new_invoice_from_template(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", list(T.PARTS))
        inv = T.apply_template(tpl, today=date(2027, 3, 1))
        assert inv.issue_date == date(2027, 3, 1) and inv.number == ""
        assert inv.due_date == date(2027, 3, 15)  # 14 Tage Zahlungsziel
        assert inv.seller == full_invoice.seller and inv.buyer == full_invoice.buyer
        assert inv.items == full_invoice.items and inv.logo == full_invoice.logo
        assert inv.design == full_invoice.design
        assert inv.exemption_reasons == {"E": "Steuerfrei"}

    def test_apply_keeps_number_dates_and_other_fields(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["gestaltung"])
        base = sample_at()
        result = T.apply_template(tpl, base)
        assert result.design == full_invoice.design
        assert result.number == base.number and result.issue_date == base.issue_date
        assert result.seller == base.seller and result.items == base.items
        assert result.due_date == base.due_date  # Zahlung nicht in der Vorlage

    def test_due_date_recomputed_on_existing_invoice(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["zahlung"])
        base = sample_at()
        base.issue_date = date(2026, 6, 10)
        assert T.apply_template(tpl, base).due_date == date(2026, 6, 24)

    def test_apply_does_not_mutate_template(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["positionen"])
        inv = T.apply_template(tpl)
        inv.items[0].name = "anders"
        assert tpl.data["items"][0]["name"] == "Softwarelizenz AutoFERD Pro"

    def test_blank_invoice_defaults(self):
        inv = T.blank_invoice(date(2026, 5, 1))
        assert inv.delivery_date == date(2026, 5, 1) and inv.due_date == date(2026, 5, 15)
        assert "14 Tagen" in inv.payment_terms


class TestStore:
    def test_save_load_list(self, store, full_invoice):
        tpl = T.create_template(full_invoice, "Wartung Müller", ["absender"], "Beschreibung")
        path = store.save(tpl)
        assert path.name == "wartung-mueller.vorlage.json"
        loaded = store.load("Wartung Müller")
        assert loaded.data == tpl.data and loaded.description == "Beschreibung"
        assert loaded.created and loaded.modified
        assert store.names() == ["Wartung Müller"] and store.exists("wartung müller")

    def test_empty_store(self, store):
        assert store.list() == [] and store.default_name() is None
        assert store.default_template() is None

    def test_no_overwrite_without_flag(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["absender"]))
        with pytest.raises(T.TemplateExistsError):
            store.save(T.create_template(full_invoice, "A", ["zahlung"]))
        store.save(T.create_template(full_invoice, "A", ["zahlung"]), overwrite=True)
        assert store.load("A").parts == ["zahlung"]

    def test_overwrite_keeps_created(self, store, full_invoice):
        first = T.create_template(full_invoice, "A", ["absender"])
        first.created = "2020-01-01T00:00:00"
        store.save(first)
        store.save(T.create_template(full_invoice, "A", ["zahlung"]), overwrite=True)
        assert store.load("A").created == "2020-01-01T00:00:00"

    def test_list_sorted_and_skips_broken(self, store, full_invoice):
        for name in ("beta", "Alpha", "gamma"):
            store.save(T.create_template(full_invoice, name, ["absender"]))
        (store.directory / "kaputt.vorlage.json").write_text("{kein json", encoding="utf-8")
        assert store.names() == ["Alpha", "beta", "gamma"]

    def test_load_missing(self, store):
        with pytest.raises(T.TemplateError, match="nicht gefunden"):
            store.load("fehlt")

    def test_delete(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["absender"]))
        store.set_default("A")
        store.delete("A")
        assert store.names() == [] and store.default_name() is None
        with pytest.raises(T.TemplateError):
            store.delete("A")

    def test_rename_keeps_default(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "Alt", ["absender"]))
        store.set_default("Alt")
        store.rename("Alt", "Neu")
        assert store.names() == ["Neu"] and store.default_name() == "Neu"

    def test_rename_conflict(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["absender"]))
        store.save(T.create_template(full_invoice, "B", ["absender"]))
        with pytest.raises(T.TemplateExistsError):
            store.rename("A", "B")

    def test_rename_case_only(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "wartung", ["absender"]))
        store.rename("wartung", "Wartung")
        assert store.names() == ["Wartung"]

    def test_default(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["absender"]))
        store.set_default("a")  # Groß-/Kleinschreibung egal, gespeichert wird der echte Name
        assert store.default_name() == "A" and store.default_template().name == "A"
        store.set_default(None)
        assert store.default_name() is None
        with pytest.raises(T.TemplateError):
            store.set_default("fehlt")

    def test_export_import(self, store, full_invoice, tmp_path):
        store.save(T.create_template(full_invoice, "A", ["absender", "gestaltung"]))
        target = store.export("A", tmp_path / "a.vorlage.json")
        other = T.TemplateStore(tmp_path / "anderer-rechner")
        tpl = other.import_file(target)
        assert tpl.name == "A" and other.load("A").data == store.load("A").data
        with pytest.raises(T.TemplateExistsError):
            other.import_file(target)
        other.import_file(target, overwrite=True)

    @pytest.mark.parametrize("content,msg", [
        ("{kein json", "nicht gelesen"),
        (json.dumps({"format": "etwas anderes"}), "keine AutoFERD-Vorlage"),
        (json.dumps({"format": T.FORMAT, "version": 99, "name": "X", "parts": ["absender"]}),
         "neueren"),
        (json.dumps({"format": T.FORMAT, "version": 1, "name": "X", "parts": ["foo"]}),
         "keine bekannten"),
        (json.dumps({"format": T.FORMAT, "version": 1, "name": "X", "parts": ["positionen"],
                     "data": {"items": [{"quantity": "viel"}]}}), "ungültige Daten"),
    ])
    def test_import_rejects_invalid(self, store, tmp_path, content, msg):
        path = tmp_path / "x.json"
        path.write_text(content, encoding="utf-8")
        with pytest.raises(T.TemplateError, match=msg):
            store.import_file(path)

    def test_import_ignores_foreign_fields(self, store, tmp_path, full_invoice):
        tpl = T.create_template(full_invoice, "A", ["gestaltung"])
        raw = tpl.to_dict()
        raw["data"]["number"] = "SOLL-NICHT-ÜBERNOMMEN-WERDEN"
        path = tmp_path / "a.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        assert "number" not in store.import_file(path).data

    def test_env_override(self, tmp_path, monkeypatch):
        monkeypatch.setenv("AUTOFERD_VORLAGEN", str(tmp_path / "x"))
        assert T.default_template_dir() == tmp_path / "x"
        assert T.TemplateStore().directory == tmp_path / "x"

    def test_platform_default_dir(self, monkeypatch):
        monkeypatch.delenv("AUTOFERD_VORLAGEN", raising=False)
        assert T.default_template_dir().name == "Vorlagen"


class TestMigration:
    def test_legacy_absender_template(self, store):
        inv = sample_at()
        legacy = json.dumps({"seller": inv.to_dict()["seller"], "bank": inv.to_dict()["bank"],
                             "logo": inv.to_dict()["logo"], "payment_terms": "30 Tage netto",
                             "payment_means": "58"})
        tpl = T.migrate_legacy(legacy, store)
        assert tpl is not None and store.default_name() == T.LEGACY_NAME
        new = T.apply_template(store.default_template())
        assert new.seller == inv.seller and new.logo == inv.logo
        assert new.payment_terms == "30 Tage netto"

    def test_no_migration_if_templates_exist(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["absender"]))
        assert T.migrate_legacy(json.dumps({"seller": {}, "bank": {}}), store) is None

    @pytest.mark.parametrize("payload", ["", "{kaputt", json.dumps({"bank": {}})])
    def test_invalid_legacy_ignored(self, store, payload):
        assert T.migrate_legacy(payload, store) is None and store.list() == []


def test_roundtrip_through_json(full_invoice):
    tpl = T.create_template(full_invoice, "A", list(T.PARTS), "B")
    again = T.InvoiceTemplate.from_dict(json.loads(json.dumps(tpl.to_dict())))
    assert again == tpl


def test_preview(full_invoice):
    tpl = T.create_template(full_invoice, "A", ["positionen"])
    assert isinstance(tpl.preview(), Invoice) and tpl.preview().items[0].unit_price == D("199.00")
