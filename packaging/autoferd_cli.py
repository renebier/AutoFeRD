"""PyInstaller entry point of the command line (autoferd-cli.exe, without Qt)."""

import sys

from autoferd.__main__ import console

if __name__ == "__main__":
    sys.exit(console())
