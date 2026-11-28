"""Selbsttest (wird auch gegen die gebaute EXE ausgeführt)."""

from tests.conftest import needs_schematron


@needs_schematron
def test_selftest_ok(qapp, tmp_path):
    from autoferd.gui import selftest

    out = tmp_path / "selftest.pdf"
    assert selftest(out) == 0
    log = (tmp_path / "selftest.pdf.log").read_text(encoding="utf-8")
    assert "Ergebnis: OK" in log and out.exists()


def test_selftest_reports_exception(qapp, tmp_path, monkeypatch):
    import autoferd.builder
    from autoferd.gui import selftest

    def boom(*a, **k):
        raise RuntimeError("Absichtlicher Fehler")

    monkeypatch.setattr(autoferd.builder, "build_to_file", boom)
    assert selftest(tmp_path / "x.pdf") == 3
    assert "Absichtlicher Fehler" in (tmp_path / "x.pdf.log").read_text(encoding="utf-8")


def test_main_selftest_dispatch(qapp, tmp_path, monkeypatch):
    import autoferd.gui
    from autoferd.__main__ import main

    seen = []
    monkeypatch.setattr(autoferd.gui, "selftest", lambda p, **kw: seen.append((p, kw)) or 0)
    assert main(["--selftest", str(tmp_path / "s.pdf")]) == 0
    assert seen == [(str(tmp_path / "s.pdf"), {"shutdown_app": True})]
