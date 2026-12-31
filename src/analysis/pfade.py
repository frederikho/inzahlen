"""Alle Pfade des Projekts an einer Stelle."""
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[2]
RAW = PROJEKT / "data" / "raw"  # unveränderte Downloads
CACHE = PROJEKT / "data" / "cache"  # sehr große Downloads, nicht zum Committen
ORIGINAL = PROJEKT / "data" / "original"  # PKS-Originaldatei, nie verändern
PROCESSED = PROJEKT / "data" / "processed"  # aufbereitete Tabellen
OUTPUT = PROJEKT / "output"  # Ergebnisse der Analyse
NOTES = OUTPUT / "notes"  # methodische Hinweise je Grafik, von Hand gepflegt

PKS_DATEIEN = {
    "original": ORIGINAL / "PKS_2025_2024_2023.xlsx",
    "bereinigt": PROCESSED / "PKS_2025_2024_2023_bereinigt.xlsx",
}
JAHRE = (2023, 2024, 2025)
