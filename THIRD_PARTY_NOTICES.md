# Third-party notices

AutoFERD itself is licensed under the [MIT License](LICENSE). It builds on the
open-source components listed below. When you install AutoFERD with `pip`, these
packages are installed separately under their own licences. The standalone programs
(`AutoFERD.exe`, `autoferd-cli.exe` and the Linux binaries) **bundle** these
components; this file is shipped with them to satisfy the licences' notice
requirements.

| Component | Used for | Licence | Source |
|---|---|---|---|
| [PySide6 / Qt for Python](https://www.qt.io/qt-for-python) | graphical user interface | LGPL-3.0-only (also available as GPL-2.0/3.0 or commercial) | <https://code.qt.io/cgit/pyside/pyside-setup.git/> |
| [Qt 6](https://www.qt.io/) (bundled with PySide6) | GUI toolkit | LGPL-3.0-only | <https://code.qt.io/> |
| [ReportLab](https://www.reportlab.com/opensource/) | rendering the visual PDF | BSD-3-Clause | <https://hg.reportlab.com/hg-public/reportlab> |
| Bitstream Vera fonts (shipped with ReportLab) | fonts embedded in every invoice PDF | Bitstream Vera Fonts licence (permissive) | <https://www.gnome.org/fonts/> |
| [pikepdf](https://github.com/pikepdf/pikepdf) / [qpdf](https://github.com/qpdf/qpdf) | PDF/A-3 conversion and attachment | MPL-2.0 / Apache-2.0 | <https://github.com/pikepdf/pikepdf> |
| [lxml](https://lxml.de/) / libxml2 / libxslt | XML generation and XSD validation | BSD-3-Clause / MIT | <https://github.com/lxml/lxml> |
| [factur-x](https://github.com/akretion/factur-x) | Factur-X XSD and Schematron files, reading XML from PDFs | BSD-3-Clause (incl. the bundled FNFE-MPE / FeRD schema files) | <https://github.com/akretion/factur-x> |
| [pypdf](https://github.com/py-pdf/pypdf) (dependency of factur-x) | reading PDFs | BSD-3-Clause | <https://github.com/py-pdf/pypdf> |
| [python-stdnum](https://arthurdejong.org/python-stdnum/) (dependency of factur-x) | number validation | LGPL-2.1-or-later | <https://github.com/arthurdejong/python-stdnum> |
| [iso4217](https://github.com/dahlia/iso4217) (dependency of factur-x) | currency table | Public domain | <https://github.com/dahlia/iso4217> |
| [Pillow](https://python-pillow.org/) | logo processing, sRGB ICC profile, app icon | MIT-CMU (HPND) | <https://github.com/python-pillow/Pillow> |
| [SaxonC-HE / saxonche](https://www.saxonica.com/saxon-c/) (optional) | EN 16931 Schematron validation (XSLT 3.0) | MPL-2.0 | <https://www.saxonica.com/download/c.xml> |
| [PyInstaller](https://pyinstaller.org/) (build only) | creating the standalone programs | GPL-2.0-or-later **with bootloader exception** – the exception explicitly allows distributing programs built with PyInstaller under any licence | <https://github.com/pyinstaller/pyinstaller> |
| [Mustang](https://www.mustangproject.org/) (CI only, not distributed) | independent validation (veraPDF + KoSIT) in GitHub Actions | Apache-2.0 | <https://github.com/ZUGFeRD/mustangproject> |

## Notes on the LGPL components (Qt / PySide6, python-stdnum)

* The standalone programs use Qt and PySide6 as unmodified shared libraries that
  PyInstaller unpacks at start-up. You may replace them with your own builds; the
  complete, corresponding source code is available from the URLs above, and the
  AutoFERD source code needed to rebuild the programs is in this repository
  (`packaging/autoferd.spec`, see [CONTRIBUTING.md](CONTRIBUTING.md)).
* If you need the source code of the exact Qt/PySide6 version shipped in a release
  and cannot obtain it from the upstream projects, open an issue in this repository.

## Standards and specifications

AutoFERD implements the public specifications EN 16931, UN/CEFACT Cross Industry
Invoice (CII) D16B, Factur-X 1.09 / ZUGFeRD 2.5 (FNFE-MPE and FeRD) and XRechnung 3.0
(KoSIT). ZUGFeRD is the standard of the Forum elektronische Rechnung Deutschland
(FeRD), Factur-X that of FNFE-MPE; any trademarks belong to their respective owners.
AutoFERD is an independent project and is not affiliated with, certified or endorsed
by these organisations.
