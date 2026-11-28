"""Gesamtablauf (builder) und Kommandozeile."""

import json
from datetime import datetime, timezone

import facturx
import pytest

from autoferd import __version__
from autoferd.__main__ import build_parser, cli, main
from autoferd.builder import InvoiceInvalidError, build, build_to_file
from autoferd.samples import SAMPLES, sample_at, sample_xrechnung


class TestBuilder:
    def test_result_fields(self, invoice):
        result = build(invoice, created=datetime(2026, 1, 1, tzinfo=timezone.utc))
        assert result.xml_filename == "factur-x.xml"
        assert result.pdf.startswith(b"%PDF-1.7")
        assert not result.report.has_errors
        name, xml = facturx.get_xml_from_pdf(result.pdf, check_xsd=True)
        assert name == "factur-x.xml" and xml == result.xml

    def test_xrechnung_filename(self):
        assert build(sample_xrechnung()).xml_filename == "xrechnung.xml"

    def test_strict_raises_with_report(self, invoice):
        invoice.number = ""
        with pytest.raises(InvoiceInvalidError) as exc:
            build(invoice)
        assert any(f.code == "BT-1" for f in exc.value.report.errors)
        assert "BT-1" in str(exc.value)

    def test_non_strict_returns_report(self, invoice):
        invoice.number = ""
        result = build(invoice, strict=False, schematron=False)
        assert result.report.has_errors and result.pdf

    def test_build_to_file(self, invoice, tmp_path):
        out = tmp_path / "r.pdf"
        result = build_to_file(invoice, out)
        assert out.read_bytes() == result.pdf

    def test_deterministic_with_fixed_timestamp(self, invoice):
        ts = datetime(2026, 1, 1, tzinfo=timezone.utc)
        assert build(invoice, created=ts).xml == build(invoice, created=ts).xml


class TestCli:
    def test_version(self, capsys):
        with pytest.raises(SystemExit) as exc:
            cli(["--version"])
        assert exc.value.code == 0
        assert __version__ in capsys.readouterr().out

    def test_no_command_prints_help(self, capsys):
        assert cli([]) == 0
        assert "usage" in capsys.readouterr().out.lower()

    def test_sample_list(self, capsys):
        assert cli(["sample"]) == 0
        out = capsys.readouterr().out
        assert all(name in out for name in SAMPLES)

    def test_sample_stdout_json(self, capsys):
        assert cli(["sample", "1"]) == 0
        assert json.loads(capsys.readouterr().out)["number"] == sample_at().number

    def test_sample_out_of_range(self, capsys):
        assert cli(["sample", "99"]) == 2
        assert "Unbekanntes Beispiel" in capsys.readouterr().err

    def test_build_and_validate(self, tmp_path, capsys):
        js, pdf, xml = tmp_path / "r.json", tmp_path / "r.pdf", tmp_path / "r.xml"
        assert cli(["sample", "0", "-o", str(js)]) == 0
        assert cli(["build", str(js), "-o", str(pdf), "--xml", str(xml)]) == 0
        assert pdf.exists() and xml.read_bytes().startswith(b"<?xml")
        assert "ZUGFeRD-PDF erstellt" in capsys.readouterr().out
        assert cli(["validate", str(pdf)]) == 0
        assert cli(["validate", str(js)]) == 0

    def test_build_default_output_name(self, tmp_path):
        js = tmp_path / "rechnung.json"
        sample_at().save(js)
        assert cli(["build", str(js), "--no-schematron"]) == 0
        assert (tmp_path / "rechnung.pdf").exists()

    def test_build_invalid_invoice(self, tmp_path, capsys):
        inv = sample_at()
        inv.number = ""
        js = tmp_path / "bad.json"
        inv.save(js)
        assert cli(["build", str(js)]) == 2
        assert "BT-1" in capsys.readouterr().err

    def test_validate_reports_errors(self, tmp_path):
        inv = sample_at()
        inv.number = ""
        js = tmp_path / "bad.json"
        inv.save(js)
        assert cli(["validate", str(js)]) == 1

    def test_missing_file(self, tmp_path, capsys):
        assert cli(["validate", str(tmp_path / "nix.pdf")]) == 2
        assert "nicht gefunden" in capsys.readouterr().err

    def test_broken_json(self, tmp_path, capsys):
        js = tmp_path / "kaputt.json"
        js.write_text("{kein json", encoding="utf-8")
        assert cli(["build", str(js)]) == 2
        assert "nicht gelesen" in capsys.readouterr().err

    def test_build_rejects_pdf_input(self, tmp_path, capsys):
        (tmp_path / "x.pdf").write_bytes(b"%PDF-1.4")
        assert cli(["build", str(tmp_path / "x.pdf")]) == 2

    def test_main_console_mode_never_starts_gui(self, capsys):
        assert main([], gui=False) == 0
        assert "usage" in capsys.readouterr().out.lower()

    def test_main_dispatches_cli_commands(self, capsys):
        assert main(["sample"]) == 0
        assert "0:" in capsys.readouterr().out

    def test_parser_commands(self):
        parser = build_parser()
        args = parser.parse_args(["build", "a.json", "-o", "b.pdf", "--no-schematron"])
        assert args.cmd == "build" and args.no_schematron and str(args.output) == "b.pdf"


class TestCliLogo:
    def test_build_with_logo_options(self, tmp_path):
        import pikepdf

        from tests import logo_images

        js, pdf, png = tmp_path / "r.json", tmp_path / "r.pdf", tmp_path / "logo.png"
        png.write_bytes(logo_images.rgba_png())
        assert cli(["sample", "3", "-o", str(js)]) == 0  # Beispiel ohne Logo
        assert cli(["build", str(js), "-o", str(pdf), "--logo", str(png),
                    "--logo-position", "left", "--logo-breite", "30"]) == 0
        with pikepdf.open(pdf) as doc:
            assert len(doc.pages[0].Resources.XObject) == 1

    def test_logo_options_change_existing_logo(self, tmp_path, monkeypatch):
        import autoferd.builder

        seen = {}
        real = autoferd.builder.build

        def spy(inv, **kw):
            seen["logo"] = inv.logo
            return real(inv, **kw)

        monkeypatch.setattr(autoferd.builder, "build", spy)
        js = tmp_path / "r.json"
        assert cli(["sample", "0", "-o", str(js)]) == 0
        assert cli(["build", str(js), "--logo-position", "left", "--logo-breite", "200"]) == 0
        assert seen["logo"].position == "left" and str(seen["logo"].width_mm) == "80"

    def test_invalid_logo_file(self, tmp_path, capsys):
        js, bad = tmp_path / "r.json", tmp_path / "logo.png"
        bad.write_text("kein bild")
        assert cli(["sample", "0", "-o", str(js)]) == 0
        assert cli(["build", str(js), "--logo", str(bad)]) == 2
        assert "Logo:" in capsys.readouterr().err


class TestCliTemplates:
    def run(self, *args):
        return cli(["vorlage", *args])

    def test_full_cycle(self, tmp_path, capsys):
        folder = str(tmp_path / "v")
        js = tmp_path / "at.json"
        assert cli(["sample", "1", "-o", str(js)]) == 0
        assert self.run("liste", "--ordner", folder) == 0
        assert "Keine Vorlagen" in capsys.readouterr().out
        assert self.run("speichern", str(js), "Alpen", "--teile",
                        "absender,empfaenger,positionen,zahlung", "--beschreibung", "Monatlich",
                        "--standard", "--ordner", folder) == 0
        assert self.run("liste", "--ordner", folder) == 0
        assert "★ Alpen" in capsys.readouterr().out
        assert self.run("zeigen", "Alpen", "--ordner", folder) == 0
        out = capsys.readouterr().out
        assert "Monatlich" in out and "30 Tage" in out and "Standard:     ja" in out

        neu = tmp_path / "neu.json"
        assert self.run("anwenden", "Alpen", "-o", str(neu), "--nummer", "N-1",
                        "--ordner", folder) == 0
        from autoferd.model import Invoice

        inv = Invoice.load(neu)
        assert inv.number == "N-1" and inv.buyer == sample_at().buyer
        assert cli(["build", str(neu), "-o", str(tmp_path / "neu.pdf")]) == 0

        exp = tmp_path / "alpen.vorlage.json"
        assert self.run("export", "Alpen", "-o", str(exp), "--ordner", folder) == 0
        assert self.run("standard", "--aus", "--ordner", folder) == 0
        assert self.run("standard", "--ordner", folder) == 0
        assert "Keine Standardvorlage" in capsys.readouterr().out
        assert self.run("standard", "Alpen", "--ordner", folder) == 0
        assert self.run("loeschen", "Alpen", "--ordner", folder) == 0
        assert self.run("import", str(exp), "--ordner", folder) == 0
        assert self.run("import", str(exp), "--ordner", folder) == 2  # existiert
        assert self.run("import", str(exp), "--ersetzen", "--ordner", folder) == 0

    def test_apply_onto_existing_invoice(self, tmp_path):
        folder = str(tmp_path / "v")
        de, at = tmp_path / "de.json", tmp_path / "at.json"
        cli(["sample", "0", "-o", str(de)])
        cli(["sample", "1", "-o", str(at)])
        assert self.run("speichern", str(at), "Logo AT", "--teile", "absender",
                        "--ordner", folder) == 0
        out = tmp_path / "out.json"
        assert self.run("anwenden", "Logo AT", "-o", str(out), "--rechnung", str(de),
                        "--ordner", folder) == 0
        from autoferd.model import Invoice

        got = Invoice.load(out)
        assert got.seller == sample_at().seller and got.number == "RE-2026-0001"

    def test_errors(self, tmp_path, capsys):
        folder = str(tmp_path / "v")
        js = tmp_path / "r.json"
        cli(["sample", "0", "-o", str(js)])
        assert self.run("zeigen", "fehlt", "--ordner", folder) == 2
        assert "nicht gefunden" in capsys.readouterr().err
        assert self.run("speichern", str(js), "X", "--teile", "absender,quatsch",
                        "--ordner", folder) == 2
        assert "Unbekannte Bausteine" in capsys.readouterr().err
        assert self.run("speichern", str(js), "   ", "--ordner", folder) == 2
        assert self.run("speichern", str(tmp_path / "fehlt.json"), "X", "--ordner", folder) == 2

    def test_build_with_template(self, tmp_path, monkeypatch):
        import pikepdf

        monkeypatch.setenv("AUTOFERD_VORLAGEN", str(tmp_path / "v"))
        at, de = tmp_path / "at.json", tmp_path / "de.json"
        cli(["sample", "1", "-o", str(at)])
        cli(["sample", "3", "-o", str(de)])  # Kleinunternehmer ohne Logo
        assert self.run("speichern", str(at), "Gestaltung", "--teile", "gestaltung,absender") == 0
        pdf = tmp_path / "x.pdf"
        assert cli(["build", str(de), "-o", str(pdf), "--vorlage", "Gestaltung"]) == 0
        with pikepdf.open(pdf) as doc:  # Logo aus der Vorlage ist jetzt enthalten
            assert len(doc.pages[0].Resources.XObject) == 1
        assert cli(["build", str(de), "--vorlage", "fehlt"]) == 2
