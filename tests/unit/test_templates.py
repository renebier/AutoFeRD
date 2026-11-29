"""Invoice templates: create, apply, storage, import/export, migration."""

import json
from datetime import date
from decimal import Decimal as D
from typing import ClassVar

import pytest

from autoferd import templates as T  # noqa: N812 (short alias)
from autoferd.model import Invoice
from autoferd.samples import sample_at, sample_de


@pytest.fixture
def store(tmp_path):
    return T.TemplateStore(tmp_path / "templates")


@pytest.fixture
def full_invoice():
    inv = sample_de()
    inv.design.accent_color = "#00707A"
    inv.design.closing_text = "Mit freundlichen Grüßen\n{contact}"
    inv.exemption_reasons = {"E": "Steuerfrei"}
    return inv


class TestNames:
    @pytest.mark.parametrize("name,slug", [
        ("Wartung Müller", "wartung-mueller"), ("  Größe   ÄÖÜ ß ", "groesse-aeoeue-ss"),
        ("A/B: C*D?", "a-b-c-d"), ("!!!", "template"),
    ])
    def test_slugify(self, name, slug):
        assert T.slugify(name) == slug

    @pytest.mark.parametrize("bad", ["", "   ", "x" * 81])
    def test_invalid_names(self, bad):
        with pytest.raises(T.TemplateError):
            T.check_name(bad)

    def test_whitespace_normalised(self):
        assert T.check_name("  My   Name ") == "My Name"


class TestCreate:
    def test_only_selected_parts_stored(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["design", "seller"])
        assert tpl.parts == ["seller", "design"]  # fixed order
        assert set(tpl.data) == {"seller", "bank", "logo", "creditor_id", "default_vat_rate", "design"}
        assert "number" not in tpl.data and "items" not in tpl.data
        assert tpl.due_days is None  # payment not selected

    @pytest.mark.parametrize("part,fields", [(k, v[1]) for k, v in T.PARTS.items()])
    def test_part_fields(self, full_invoice, part, fields):
        tpl = T.create_template(full_invoice, "X", [part])
        assert set(tpl.data) == set(fields)

    def test_due_days_from_dates(self, full_invoice):
        full_invoice.issue_date, full_invoice.due_date = date(2026, 1, 1), date(2026, 1, 31)
        assert T.create_template(full_invoice, "X", ["payment"]).due_days == 30

    def test_no_due_date(self, full_invoice):
        full_invoice.due_date = None
        assert T.create_template(full_invoice, "X", ["payment"]).due_days is None

    def test_template_is_independent_copy(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["items"])
        full_invoice.items[0].name = "changed"
        assert tpl.data["items"][0]["name"] == "Softwarelizenz AutoFERD Pro"

    @pytest.mark.parametrize("parts,msg", [([], "at least one"), (["foo"], "Unknown parts")])
    def test_invalid_parts(self, full_invoice, parts, msg):
        with pytest.raises(T.TemplateError, match=msg):
            T.create_template(full_invoice, "X", parts)

    def test_summary(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["seller", "payment"])
        assert tpl.summary().startswith("Seller, bank account and logo, Payment terms")


class TestApply:
    def test_new_invoice_from_template(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", list(T.PARTS))
        inv = T.apply_template(tpl, today=date(2027, 3, 1))
        assert inv.issue_date == date(2027, 3, 1) and inv.number == ""
        assert inv.due_date == date(2027, 3, 15)  # 14 days payment period
        assert inv.seller == full_invoice.seller and inv.buyer == full_invoice.buyer
        assert inv.items == full_invoice.items and inv.logo == full_invoice.logo
        assert inv.design == full_invoice.design
        assert inv.exemption_reasons == {"E": "Steuerfrei"}

    def test_apply_keeps_number_dates_and_other_fields(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["design"])
        base = sample_at()
        result = T.apply_template(tpl, base)
        assert result.design == full_invoice.design
        assert result.number == base.number and result.issue_date == base.issue_date
        assert result.seller == base.seller and result.items == base.items
        assert result.due_date == base.due_date  # payment not in the template

    def test_due_date_recomputed_on_existing_invoice(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["payment"])
        base = sample_at()
        base.issue_date = date(2026, 6, 10)
        assert T.apply_template(tpl, base).due_date == date(2026, 6, 24)

    def test_apply_does_not_mutate_template(self, full_invoice):
        tpl = T.create_template(full_invoice, "X", ["items"])
        inv = T.apply_template(tpl)
        inv.items[0].name = "different"
        assert tpl.data["items"][0]["name"] == "Softwarelizenz AutoFERD Pro"

    def test_blank_invoice_defaults(self):
        inv = T.blank_invoice(date(2026, 5, 1))
        assert inv.delivery_date == date(2026, 5, 1) and inv.due_date == date(2026, 5, 15)
        assert inv.language == "en" and "14 days" in inv.payment_terms

    def test_blank_invoice_follows_ui_language(self, german_ui):
        inv = T.blank_invoice(date(2026, 5, 1))
        assert inv.language == "de" and "14 Tagen" in inv.payment_terms

    def test_blank_invoice_explicit_language(self):
        assert T.blank_invoice(language="de").payment_terms.startswith("Zahlbar")

    def test_new_fields_in_parts(self, full_invoice):
        from autoferd.model import AllowanceCharge

        full_invoice.allowances_charges = [AllowanceCharge(True, D("5"), "Versand")]
        full_invoice.cash_discount_percent, full_invoice.cash_discount_days = D("2"), 10
        full_invoice.language = "en"
        tpl = T.create_template(full_invoice, "X", ["items", "payment", "settings"])
        inv = T.apply_template(tpl, today=date(2027, 1, 1))
        assert inv.allowances_charges == full_invoice.allowances_charges
        assert inv.cash_discount_percent == D("2") and inv.cash_discount_days == 10
        assert inv.language == "en"


class TestStore:
    def test_save_load_list(self, store, full_invoice):
        tpl = T.create_template(full_invoice, "Wartung Müller", ["seller"], "Description")
        path = store.save(tpl)
        assert path.name == "wartung-mueller.template.json"
        loaded = store.load("Wartung Müller")
        assert loaded.data == tpl.data and loaded.description == "Description"
        assert loaded.created and loaded.modified
        assert store.names() == ["Wartung Müller"] and store.exists("wartung müller")

    def test_empty_store(self, store):
        assert store.list() == [] and store.default_name() is None
        assert store.default_template() is None

    def test_no_overwrite_without_flag(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["seller"]))
        with pytest.raises(T.TemplateExistsError):
            store.save(T.create_template(full_invoice, "A", ["payment"]))
        store.save(T.create_template(full_invoice, "A", ["payment"]), overwrite=True)
        assert store.load("A").parts == ["payment"]

    def test_overwrite_keeps_created(self, store, full_invoice):
        first = T.create_template(full_invoice, "A", ["seller"])
        first.created = "2020-01-01T00:00:00"
        store.save(first)
        store.save(T.create_template(full_invoice, "A", ["payment"]), overwrite=True)
        assert store.load("A").created == "2020-01-01T00:00:00"

    def test_list_sorted_and_skips_broken(self, store, full_invoice):
        for name in ("beta", "Alpha", "gamma"):
            store.save(T.create_template(full_invoice, name, ["seller"]))
        (store.directory / "broken.template.json").write_text("{no json", encoding="utf-8")
        assert store.names() == ["Alpha", "beta", "gamma"]

    def test_load_missing(self, store):
        with pytest.raises(T.TemplateError, match="not found"):
            store.load("missing")

    def test_delete(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["seller"]))
        store.set_default("A")
        store.delete("A")
        assert store.names() == [] and store.default_name() is None
        with pytest.raises(T.TemplateError):
            store.delete("A")

    def test_rename_keeps_default(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "Old", ["seller"]))
        store.set_default("Old")
        store.rename("Old", "New")
        assert store.names() == ["New"] and store.default_name() == "New"

    def test_rename_conflict(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["seller"]))
        store.save(T.create_template(full_invoice, "B", ["seller"]))
        with pytest.raises(T.TemplateExistsError):
            store.rename("A", "B")

    def test_rename_case_only(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "wartung", ["seller"]))
        store.rename("wartung", "Wartung")
        assert store.names() == ["Wartung"]

    def test_default(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["seller"]))
        store.set_default("a")  # case does not matter, the real name is stored
        assert store.default_name() == "A" and store.default_template().name == "A"
        store.set_default(None)
        assert store.default_name() is None
        with pytest.raises(T.TemplateError):
            store.set_default("missing")

    def test_export_import(self, store, full_invoice, tmp_path):
        store.save(T.create_template(full_invoice, "A", ["seller", "design"]))
        target = store.export("A", tmp_path / "a.template.json")
        other = T.TemplateStore(tmp_path / "other-computer")
        tpl = other.import_file(target)
        assert tpl.name == "A" and other.load("A").data == store.load("A").data
        with pytest.raises(T.TemplateExistsError):
            other.import_file(target)
        other.import_file(target, overwrite=True)

    @pytest.mark.parametrize("content,msg", [
        ("{no json", "cannot be read"),
        (json.dumps({"format": "something else"}), "not an AutoFERD template"),
        (json.dumps({"format": T.FORMAT, "version": "x", "name": "X", "parts": ["seller"]}),
         "not an AutoFERD template"),
        (json.dumps({"format": T.FORMAT, "version": 1, "name": "X", "parts": "seller"}),
         "no known parts"),
        (json.dumps({"format": T.FORMAT, "version": 1, "name": "X", "parts": ["payment"],
                     "due_days": "soon"}), "invalid data"),
        (json.dumps({"format": T.FORMAT, "version": 99, "name": "X", "parts": ["seller"]}),
         "newer"),
        (json.dumps({"format": T.FORMAT, "version": 1, "name": "X", "parts": ["foo"]}),
         "no known parts"),
        (json.dumps({"format": T.FORMAT, "version": 1, "name": "X", "parts": ["items"],
                     "data": {"items": [{"quantity": "lots"}]}}), "invalid data"),
    ])
    def test_import_rejects_invalid(self, store, tmp_path, content, msg):
        path = tmp_path / "x.json"
        path.write_text(content, encoding="utf-8")
        with pytest.raises(T.TemplateError, match=msg):
            store.import_file(path)

    def test_import_ignores_foreign_fields(self, store, tmp_path, full_invoice):
        tpl = T.create_template(full_invoice, "A", ["design"])
        raw = tpl.to_dict()
        raw["data"]["number"] = "MUST-NOT-BE-COPIED"
        path = tmp_path / "a.json"
        path.write_text(json.dumps(raw), encoding="utf-8")
        assert "number" not in store.import_file(path).data

    def test_env_override(self, tmp_path, monkeypatch):
        monkeypatch.setenv("AUTOFERD_TEMPLATES", str(tmp_path / "x"))
        assert T.default_template_dir() == tmp_path / "x"
        assert T.TemplateStore().directory == tmp_path / "x"

    def test_legacy_env_override(self, tmp_path, monkeypatch):
        monkeypatch.delenv("AUTOFERD_TEMPLATES", raising=False)
        monkeypatch.setenv("AUTOFERD_VORLAGEN", str(tmp_path / "y"))
        assert T.default_template_dir() == tmp_path / "y"

    def test_platform_default_dir(self, tmp_path, monkeypatch):
        monkeypatch.delenv("AUTOFERD_TEMPLATES", raising=False)
        monkeypatch.setattr(T, "_config_base", lambda: tmp_path / "cfg")
        assert T.default_template_dir() == tmp_path / "cfg" / "templates"

    def test_legacy_default_dir_is_kept(self, tmp_path, monkeypatch):
        monkeypatch.delenv("AUTOFERD_TEMPLATES", raising=False)
        monkeypatch.setattr(T, "_config_base", lambda: tmp_path / "cfg")
        (tmp_path / "cfg" / "Vorlagen").mkdir(parents=True)
        assert T.default_template_dir() == tmp_path / "cfg" / "Vorlagen"
        (tmp_path / "cfg" / "templates").mkdir()
        assert T.default_template_dir() == tmp_path / "cfg" / "templates"

    def test_config_base_per_platform(self, monkeypatch, tmp_path):
        monkeypatch.setenv("APPDATA", str(tmp_path / "roaming"))
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
        monkeypatch.setattr(T.sys, "platform", "win32")
        assert T._config_base() == tmp_path / "roaming" / "AutoFERD"
        monkeypatch.setattr(T.sys, "platform", "linux")
        assert T._config_base() == tmp_path / "xdg" / "autoferd"
        monkeypatch.setattr(T.sys, "platform", "darwin")
        assert T._config_base().parts[-3:] == ("Library", "Application Support", "AutoFERD")


class TestLegacyFiles:
    """Templates written by the AutoFERD pre-release (German part names, *.vorlage.json, standard.txt)."""

    LEGACY: ClassVar[dict] = {"format": "autoferd-vorlage", "version": 1, "name": "Alt",
              "parts": ["absender", "zahlung"], "due_days": 30,
              "data": {"seller": {"name": "Alt GmbH"}, "bank": {"iban": "DE02120300000000202051"},
                       "logo": {}, "payment_terms": "30 Tage netto", "payment_means": "58"}}

    def write_legacy(self, store):
        store.directory.mkdir(parents=True, exist_ok=True)
        (store.directory / "alt.vorlage.json").write_text(json.dumps(self.LEGACY),
                                                          encoding="utf-8")
        (store.directory / "standard.txt").write_text("Alt", encoding="utf-8")

    def test_read_and_apply(self, store):
        self.write_legacy(store)
        tpl = store.load("Alt")
        assert tpl.parts == ["seller", "payment"] and store.default_name() == "Alt"
        inv = T.apply_template(tpl, today=date(2026, 1, 1))
        assert inv.seller.name == "Alt GmbH" and inv.due_date == date(2026, 1, 31)

    def test_saving_migrates_to_new_format(self, store):
        self.write_legacy(store)
        store.save(store.load("Alt"), overwrite=True)
        assert not (store.directory / "alt.vorlage.json").exists()
        raw = json.loads((store.directory / "alt.template.json").read_text(encoding="utf-8"))
        assert raw["format"] == T.FORMAT and raw["parts"] == ["seller", "payment"]

    def test_set_default_replaces_legacy_marker(self, store):
        self.write_legacy(store)
        store.set_default("Alt")
        assert not (store.directory / "standard.txt").exists()
        assert (store.directory / T.DEFAULT_FILE).read_text(encoding="utf-8") == "Alt"

    def test_delete_and_rename_legacy(self, store):
        self.write_legacy(store)
        store.rename("Alt", "Neu")
        assert store.names() == ["Neu"] and store.default_name() == "Neu"
        store.delete("Neu")
        assert list(store.directory.glob("*.json")) == []

    def test_new_file_wins_over_legacy_file(self, store, full_invoice):
        self.write_legacy(store)
        (store.directory / "standard.txt").unlink()
        new = T.create_template(full_invoice, "Alt", ["design"])
        (store.directory / "alt.template.json").write_text(json.dumps(new.to_dict()),
                                                           encoding="utf-8")
        assert [t.parts for t in store.list()] == [["design"]]

    def test_create_accepts_legacy_part_names(self, full_invoice):
        assert T.create_template(full_invoice, "X", ["gestaltung"]).parts == ["design"]


class TestMigration:
    def test_legacy_seller_template(self, store):
        inv = sample_at()
        legacy = json.dumps({"seller": inv.to_dict()["seller"], "bank": inv.to_dict()["bank"],
                             "logo": inv.to_dict()["logo"], "payment_terms": "30 days net",
                             "payment_means": "58"})
        tpl = T.migrate_legacy(legacy, store)
        assert tpl is not None and store.default_name() == "Default seller"
        new = T.apply_template(store.default_template())
        assert new.seller == inv.seller and new.logo == inv.logo
        assert new.payment_terms == "30 days net"

    def test_no_migration_if_templates_exist(self, store, full_invoice):
        store.save(T.create_template(full_invoice, "A", ["seller"]))
        assert T.migrate_legacy(json.dumps({"seller": {}, "bank": {}}), store) is None

    @pytest.mark.parametrize("payload", ["", "{broken", json.dumps({"bank": {}})])
    def test_invalid_legacy_ignored(self, store, payload):
        assert T.migrate_legacy(payload, store) is None and store.list() == []


def test_roundtrip_through_json(full_invoice):
    tpl = T.create_template(full_invoice, "A", list(T.PARTS), "B")
    again = T.InvoiceTemplate.from_dict(json.loads(json.dumps(tpl.to_dict())))
    assert again == tpl


def test_preview(full_invoice):
    tpl = T.create_template(full_invoice, "A", ["items"])
    assert isinstance(tpl.preview(), Invoice) and tpl.preview().items[0].unit_price == D("199.00")
