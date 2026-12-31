"""Einlesen der PKS-Dateien (Original und bereinigte Fassung) in ein
gemeinsames Format: eine Zeile je Jahr, Land und Delikt.

Spalten:
  tatverdaechtige      Anzahl; beim Original aus Rate × Bevölkerung abgeleitet
  tv_abgeleitet        True, wenn abgeleitet (ab 10 Mio. Einwohnern, d. h. bei
                       "Deutschland" und "Ausländer", nur auf wenige Fälle genau)
  abweichung           Wert wie in der Datei (Faktor); fehlt bei "n < 5"
  abweichung_maskiert  True, wenn die Datei "n < 5" enthält
  abweichung_berechnet Rate / Rate Deutschland − 1, für alle Zeilen
  kleine_fallzahl      Tatverdächtige < KLEINE_FALLZAHL

Achtung: Im Original steht "n < 5" nur, wenn die Rate über der deutschen
liegt. Wer diese Werte weglässt, verzerrt das Bild – für Grafiken daher
abweichung_berechnet verwenden und kleine Fallzahlen einheitlich behandeln.
"""
from pathlib import Path

import pandas as pd

from laender import AGGREGATE
from pfade import PKS_DATEIEN

DELIKTE = ("Raub", "Straftaten gegen das Leben", "Körperverletzung",
           "Gefährliche Körperverletzung", "Sexualdelikte")
KLEINE_FALLZAHL = 20


def lade(quelle: str | Path = "bereinigt") -> pd.DataFrame:
    """quelle: 'original', 'bereinigt' oder Pfad zu einer Datei dieser Bauart."""
    pfad = Path(PKS_DATEIEN.get(str(quelle), quelle))
    blaetter = pd.read_excel(pfad, sheet_name=None)
    jahresblaetter = {n: b for n, b in blaetter.items() if n.isdigit()}
    if not jahresblaetter:
        raise ValueError(f"{pfad}: keine Jahresblätter gefunden")
    teile = [_blatt(int(name), blatt) for name, blatt in jahresblaetter.items()]
    daten = pd.concat(teile, ignore_index=True)

    schluessel = ["jahr", "delikt"]
    deutsch = daten[daten.land == "Deutschland"].set_index(schluessel).rate
    daten["abweichung_berechnet"] = (
        daten.rate / deutsch.reindex(pd.MultiIndex.from_frame(daten[schluessel])).to_numpy() - 1
    )
    daten["kleine_fallzahl"] = daten.tatverdaechtige < KLEINE_FALLZAHL
    daten["ist_aggregat"] = daten.land.isin(AGGREGATE)
    return daten.sort_values(["jahr", "delikt", "land"], ignore_index=True)


def _blatt(jahr: int, blatt: pd.DataFrame) -> pd.DataFrame:
    teile = []
    for delikt in DELIKTE:
        rate = blatt[f"{delikt} – Rate"]
        if rate.isna().any():
            raise ValueError(f"{jahr}/{delikt}: fehlende Raten (Formeln nicht berechnet?)")
        raw = blatt[f"{delikt} – Abweichung ggü. Deutschland"]
        spalte_tv = f"{delikt} – Tatverdächtige"
        abgeleitet = spalte_tv not in blatt
        tv = (rate * blatt["Bevölkerung"] / 1e5).round() if abgeleitet else blatt[spalte_tv]
        teile.append(pd.DataFrame({
            "jahr": jahr,
            "land": blatt["Land"].str.strip(),
            "delikt": delikt,
            "bevoelkerung": blatt["Bevölkerung"].astype("int64"),
            "tatverdaechtige": tv.astype("int64"),
            "tv_abgeleitet": abgeleitet,
            "rate": rate.astype(float),
            "abweichung": pd.to_numeric(raw, errors="coerce"),
            "abweichung_maskiert": raw.astype(str).str.strip().eq("n < 5"),
        }))
    return pd.concat(teile, ignore_index=True)
