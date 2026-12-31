"""Vergleicht zwei CSV-Dateien Zelle für Zelle."""
import csv
import math
from pathlib import Path


def _gleich(x: str, y: str) -> bool:
    if x == y:
        return True
    try:
        return math.isclose(float(x), float(y), rel_tol=1e-9, abs_tol=1e-12)
    except ValueError:
        return False


def gleiche_daten(a: Path, b: Path) -> bool:
    """Zahlen dürfen sich in der letzten Stelle unterscheiden (je nach Rechner)."""
    za, zb = (list(csv.reader(p.read_text(encoding="utf-8").splitlines())) for p in (a, b))
    return len(za) == len(zb) and all(len(x) == len(y) and all(map(_gleich, x, y)) for x, y in zip(za, zb))
