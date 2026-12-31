"""Statistik der Bundesagentur für Arbeit, jeweils Dezember:
Beschäftigte, Bruttomonatsentgelte und Arbeitslose nach Staatsangehörigkeit.

Beschäftigte werden am Arbeitsort gezählt, enthalten also auch Einpendler aus
dem Ausland.
"""
import warnings

import openpyxl
import pandas as pd

from download import hole
from laender import namensindex, normalisiere

BASIS = "https://statistik.arbeitsagentur.de/Statistikdaten/Detail/{m}/"
HEFT_URL = BASIS + ("iiia6/beschaeftigung-eu-heft-eu-heft/eu-heft-d-0-{m}-xlsx.xlsx"
                    "?__blob=publicationFile")
ALO_URL = BASIS + "iiia4/nat-ins/nat-ins-dl-0-{m}-xlsx.xlsx?__blob=publicationFile"

MERKMALE = {
    "Insgesamt": "insgesamt", "Männer": "maennlich", "Frauen": "weiblich",
    "unter 25 Jahren": "unter_25", "15 bis unter 25 Jahre": "unter_25",
    "25 bis unter 55 Jahren": "25_bis_54", "25 bis unter 55 Jahre": "25_bis_54",
    "55 bis unter 65 Jahren": "55_bis_64", "55 bis unter 65 Jahre": "55_bis_64",
    "65 Jahre und älter": "65_plus",
    "Ohne Berufsabschluss": "ohne_abschluss",
    "Anerkannter Berufsabschluss": "berufsabschluss",
    "Akademischer Berufsabschluss": "akademisch",
}
INDEX = namensindex()


def _zahl(wert):
    return pd.to_numeric(wert, errors="coerce")  # "*" = geheim -> fehlt


def _oeffne(url, name):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return openpyxl.load_workbook(hole(url, name), read_only=True, data_only=True)


def _land(name):
    return INDEX.get(normalisiere(name)) if name else None


def _beschaeftigung(jahr):
    m = f"{jahr}12"
    mappe = _oeffne(HEFT_URL.format(m=m), f"ba_beschaeftigte_{m}.xlsx")
    beschaeftigte = []
    for z in mappe["Tab2"].iter_rows(values_only=True):
        if z and z[0] == "Deutschland" and _land(z[1]) and z[2] in MERKMALE:
            beschaeftigte.append({
                "jahr": jahr, "land": _land(z[1]), "merkmal": MERKMALE[z[2]],
                "beschaeftigte_svb": _zahl(z[3]), "minijobs": _zahl(z[8]),
                "auszubildende": _zahl(z[13]),
            })
    entgelte = []
    for z in mappe["Tab7"].iter_rows(values_only=True):
        if z and len(z) > 11 and z[1] == "Insgesamt" and _land(z[2]) and z[3] in MERKMALE:
            if str(z[0]) != f"Dezember {jahr}":
                raise ValueError(f"unerwarteter Berichtsmonat {z[0]}")
            entgelte.append({
                "jahr": jahr, "land": _land(z[2]), "merkmal": MERKMALE[z[3]],
                "vollzeit_anzahl": _zahl(z[4]), "medianentgelt": _zahl(z[7]),
                "anteil_unterer_entgeltbereich": _zahl(z[11]) / 100,
            })
    mappe.close()
    return pd.DataFrame(beschaeftigte), pd.DataFrame(entgelte)


def _arbeitslose(jahr):
    m = f"{jahr}12"
    mappe = _oeffne(ALO_URL.format(m=m), f"ba_arbeitslose_{m}.xlsx")
    spalten = {"insgesamt": 1, "maennlich": 4, "weiblich": 5,
               "unter_25": 6, "25_bis_54": 7, "55_bis_64": 8}
    bestand, quotenblock = {}, False
    for z in mappe["Tabelle 1"].iter_rows(values_only=True):
        name = str(z[0]).strip() if z and z[0] else ""
        # Der Block mit Quoten nutzt dieselben Beschriftungen wie der Bestand
        if name.startswith("Arbeitslosenquote -"):
            quotenblock = True
        elif name == "Ausländer insgesamt":
            quotenblock = False
        land = None if quotenblock else _land(name)
        if not land or pd.isna(_zahl(z[1])):
            continue
        # "Serbien" steht zweimal in der nach Schlüsseln sortierten Tabelle:
        # zuerst der alte Schlüssel (Einzelfälle), später der aktuelle (170)
        if land in bestand and bestand[land][1] != z[1] and land != "Serbien":
            raise ValueError(f"{jahr}: widersprüchliche Zeilen für {land}")
        bestand[land] = z
    zeilen = [{"jahr": jahr, "land": land, "merkmal": merkmal, "arbeitslose": _zahl(z[i])}
              for land, z in bestand.items() for merkmal, i in spalten.items()]
    mappe.close()
    return pd.DataFrame(zeilen)


def erhebe(jahre):
    """eine Zeile je Jahr, Land und Personenmerkmal"""
    teile = []
    for jahr in jahre:
        beschaeftigte, entgelte = _beschaeftigung(jahr)
        schluessel = ["jahr", "land", "merkmal"]
        teil = beschaeftigte.merge(entgelte, on=schluessel, how="outer")
        teile.append(teil.merge(_arbeitslose(jahr), on=schluessel, how="outer"))
    daten = pd.concat(teile, ignore_index=True)
    if daten.duplicated(["jahr", "land", "merkmal"]).any():
        raise ValueError("doppelte Zeilen in den BA-Daten")
    return daten.sort_values(["jahr", "land", "merkmal"], ignore_index=True)
