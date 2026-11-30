"""Rende importabili i moduli di scuola/ nello stesso modo in cui li importa il server."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scuola"))
