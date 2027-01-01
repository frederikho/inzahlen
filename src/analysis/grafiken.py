"""Erzeugt den Grafik-Fundus in output/charts (PNG, SVG und Daten als CSV).

    python src/analysis/grafiken.py [--daten original|bereinigt] [--sprache en] [gruppe …]

Eine Gruppe ist eine Datei in charts/ (grafiken.py --help zählt sie auf). Ohne
Angabe werden alle erzeugt.
--sprache en zeichnet die übersetzten Grafiken (charts/englisch.toml) nach
output/charts/en; die Zahlen sind dieselben.
--daten wirkt auf die Grafiken mit Raten je Staatsangehörigkeit. Standard ist die bereinigte
PKS-Datei: In der Originaldatei fehlen sechs Staaten, darunter Russland.
"""
import argparse
import importlib
import importlib.util
import os
import subprocess
import sys

import katalog
from charts.stil import SPRACHE
from pfade import PKS_DATEIEN

# Ein Export lässt Gruppen ohne veröffentlichte Grafik aus (src/publish/zuschnitt.py)
GRUPPEN = {name: importlib.import_module(f"charts.{name}") for name in (
    "zeitverlauf", "anteile", "laendervergleich", "usa", "einkommen", "opfer", "europa", "wahrnehmung",
    "dunkelfeld", "verurteilte", "bevoelkerung", "russlanddeutsche",
    "geschichte", "schweiz") if importlib.util.find_spec(f"charts.{name}")}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("gruppen", nargs="*", help=f"Auswahl aus {', '.join(GRUPPEN)}")
    parser.add_argument("--daten", choices=list(PKS_DATEIEN), default="bereinigt")
    parser.add_argument("--sprache", choices=("de", "en"), default=SPRACHE)
    argumente = parser.parse_args()
    if unbekannt := set(argumente.gruppen) - set(GRUPPEN):
        parser.error(f"unbekannte Gruppe: {', '.join(unbekannt)}")
    if argumente.sprache != SPRACHE:  # gilt ab dem Laden der Module, daher ein eigener Lauf
        sys.exit(subprocess.run([sys.executable, *sys.argv],
                                env=os.environ | {"GRAFIK_SPRACHE": argumente.sprache}).returncode)
    for gruppe in argumente.gruppen or GRUPPEN:
        GRUPPEN[gruppe].alle(argumente.daten)
    if SPRACHE == "de" and (probleme := katalog.baue()):
        sys.exit("\n".join(probleme))


if __name__ == "__main__":
    main()
