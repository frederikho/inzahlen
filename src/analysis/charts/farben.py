"""Farben für Kategorien. Das Verzeichnis und die Regeln dazu stehen in farben.toml."""
import tomllib
from pathlib import Path

_daten = tomllib.loads((Path(__file__).parent / "farben.toml").read_text(encoding="utf-8"))
PALETTE = _daten["palette"]
KATEGORIEN = {k["id"]: k for k in _daten["kategorie"]}
if len(KATEGORIEN) != len(_daten["kategorie"]):
    raise ValueError("farben.toml: eine id kommt doppelt vor")


def farbe(kategorie: str) -> str:
    if kategorie not in KATEGORIEN:
        raise KeyError(f"Kategorie „{kategorie}“ fehlt in charts/farben.toml; erst dort eintragen")
    return PALETTE[KATEGORIEN[kategorie]["farbe"]]
