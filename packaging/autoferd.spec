# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for AutoFERD.

Builds two standalone programs (onefile):

* ``AutoFERD``      – graphical user interface (no console window on Windows)
* ``autoferd-cli``  – command line (build / validate / sample / template), without Qt

Run from the project directory::

    pyinstaller packaging/autoferd.spec --noconfirm --clean
"""

import glob
import importlib.util
import os
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))  # noqa: F821 (set by PyInstaller)

# --- application icon (drawn with Pillow by autoferd/branding.py) ---------------
sys.path.insert(0, ROOT)
from autoferd.branding import write_ico  # noqa: E402

ICON = str(write_ico(os.path.join(ROOT, "build", "autoferd.ico")))

# --- data files ------------------------------------------------------------------
# XSD/Schematron of Factur-X 1.09 (ZUGFeRD 2.5) and the embedded fonts
datas = collect_data_files("facturx") + collect_data_files("reportlab", subdir="fonts")
# dependencies of factur-x: currency table, IBAN data, its own package metadata
datas += collect_data_files("iso4217") + collect_data_files("stdnum")
datas += copy_metadata("factur-x")

# --- Saxon (Schematron validation) -----------------------------------------------
# saxonche is a single extension module with a large native library:
#   Linux/macOS: <site-packages>/saxonche.libs/*   (referenced via RPATH)
#   Windows:     <site-packages>/saxonc*.dll, msvcp140-*.dll (next to the .pyd)
binaries = []
# imported dynamically: the translation catalogues (autoferd.i18n) and the ReportLab
# barcode modules (its package __init__ loads code128, qr, … by name; used for the GiroCode)
hiddenimports = ["PIL.ImageCms", "autoferd.locale_de"]
hiddenimports += collect_submodules("reportlab.graphics.barcode")
_sx = importlib.util.find_spec("saxonche")
if _sx is not None and _sx.origin:
    hiddenimports.append("saxonche")
    sx_dir = os.path.dirname(_sx.origin)
    for lib in glob.glob(os.path.join(sx_dir, "saxonche.libs", "*")):
        binaries.append((lib, "saxonche.libs"))
    for pattern in ("saxonc*.dll", "msvcp140-*.dll"):
        for lib in glob.glob(os.path.join(sx_dir, pattern)):
            binaries.append((lib, "."))
else:
    print("WARNING: saxonche is not installed – the EXE validates without Schematron.",
          file=sys.stderr)

excludes = ["tkinter", "matplotlib", "numpy", "IPython", "pytest", "_pytest"]
qt_unused = [
    "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets", "PySide6.QtMultimedia", "PySide6.Qt3DCore",
    "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtPdf", "PySide6.QtSql",
    "PySide6.QtOpenGL", "PySide6.QtSvg", "PySide6.QtBluetooth", "PySide6.QtPositioning",
]

gui = Analysis(  # noqa: F821
    [os.path.join(SPECPATH, "autoferd_gui.py")],  # noqa: F821
    pathex=[ROOT], binaries=binaries, datas=datas, hiddenimports=hiddenimports,
    excludes=excludes + qt_unused, noarchive=False,
)
cli = Analysis(  # noqa: F821
    [os.path.join(SPECPATH, "autoferd_cli.py")],  # noqa: F821
    pathex=[ROOT], binaries=binaries, datas=datas, hiddenimports=hiddenimports,
    excludes=excludes + ["PySide6", "shiboken6", "autoferd.gui"], noarchive=False,
)

gui_exe = EXE(  # noqa: F821
    PYZ(gui.pure),  # noqa: F821
    gui.scripts, gui.binaries, gui.datas, [],
    name="AutoFERD", console=False, debug=False, strip=False, upx=False, icon=ICON,
    runtime_tmpdir=None, disable_windowed_traceback=False,
)
cli_exe = EXE(  # noqa: F821
    PYZ(cli.pure),  # noqa: F821
    cli.scripts, cli.binaries, cli.datas, [],
    name="autoferd-cli", console=True, debug=False, strip=False, upx=False, icon=ICON,
    runtime_tmpdir=None,
)
