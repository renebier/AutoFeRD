"""External validation with the Mustang validator (XML, Schematron incl. XRechnung, PDF/A
via veraPDF).

Runs only if ``MUSTANG_JAR`` points to ``Mustang-CLI-<version>.jar`` and Java is installed
(automatically in CI). Locally e.g.::

    MUSTANG_JAR=~/Downloads/Mustang-CLI-2.26.0.jar pytest -m mustang
"""

import subprocess
from pathlib import Path

import pytest
from lxml import etree

from autoferd.builder import build_to_file
from autoferd.samples import sample_xrechnung
from tests.variants import VARIANTS

pytestmark = pytest.mark.mustang


def run_mustang(jar: Path, pdf: Path) -> tuple[int, etree._Element]:
    proc = subprocess.run(
        ["java", "-jar", str(jar), "--action", "validate", "--source", str(pdf), "--no-notices"],
        capture_output=True, timeout=600, check=False,
    )
    report = proc.stdout.decode("utf-8", "replace")
    start = report.find("<?xml")
    assert start >= 0, f"No validation report:\n{proc.stdout!r}\n{proc.stderr[-2000:]!r}"
    (pdf.parent / (pdf.name + ".mustang.xml")).write_text(report[start:], encoding="utf-8")
    return proc.returncode, etree.fromstring(report[start:].encode("utf-8"))


@pytest.mark.parametrize("variant", list(VARIANTS))
def test_catalogue_valid(mustang_jar, tmp_path, variant):
    """Compliance catalogue: every variant must be valid – without errors and warnings."""
    pdf = tmp_path / f"{variant}.pdf"
    build_to_file(VARIANTS[variant](), pdf)
    code, report = run_mustang(mustang_jar, pdf)
    errors = [e.text for e in report.iter("error")]
    warnings = [w.text for w in report.iter("warning")]
    assert report.find("pdf/summary").get("status") == "valid", f"PDF/A invalid: {errors}"
    assert report.find("xml/summary").get("status") == "valid", f"XML invalid: {errors}"
    assert report.find("summary").get("status") == "valid"
    assert not warnings, warnings
    assert code == 0


def test_invalid_xrechnung_rejected(mustang_jar, tmp_path):
    """Cross-check: without a Leitweg-ID Mustang must reject the XRechnung (BR-DE-15)."""
    inv = sample_xrechnung()
    inv.buyer_reference = ""
    pdf = tmp_path / "invalid.pdf"
    build_to_file(inv, pdf, strict=False)
    code, report = run_mustang(mustang_jar, pdf)
    assert report.find("summary").get("status") == "invalid"
    assert code != 0
    assert any("BR-DE-15" in (e.text or "") for e in report.iter("error"))


@pytest.mark.parametrize("factory", ["rgba_png", "cmyk_jpeg", "gray16_png",
                                     "palette_gif_animated"])
def test_logo_variants_pdfa_valid(mustang_jar, tmp_path, factory):
    """Logos in problematic colour models must not break PDF/A conformance."""
    from autoferd.logo import logo_from_bytes
    from autoferd.samples import sample_de
    from tests import logo_images

    inv = sample_de()
    inv.logo = logo_from_bytes(getattr(logo_images, factory)(), position="left")
    pdf = tmp_path / f"logo-{factory}.pdf"
    build_to_file(inv, pdf)
    code, report = run_mustang(mustang_jar, pdf)
    assert report.find("pdf/summary").get("status") == "valid", [e.text for e in report.iter("error")]
    assert code == 0


def test_custom_design_pdfa_valid(mustang_jar, tmp_path):
    """Custom accent colour, texts and footer must not break PDF/A conformance."""
    from autoferd.model import Design
    from autoferd.samples import sample_at

    inv = sample_at()
    inv.design = Design("#C8641E", "Sehr geehrte Damen und Herren der {customer},",
                        "Mit freundlichen Grüßen\n{contact}",
                        "Geschäftsführung: Johann Huber · FN 123456 a")
    pdf = tmp_path / "design.pdf"
    build_to_file(inv, pdf)
    code, report = run_mustang(mustang_jar, pdf)
    assert report.find("summary").get("status") == "valid", [e.text for e in report.iter("error")]
    assert code == 0
