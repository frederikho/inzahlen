"""Destatis: Bevölkerung nach Geschlecht und Alter sowie Merkmale der
ausländischen Bevölkerung (Ausländerzentralregister, Stichtag 31.12.).

Deutsche stammen aus der Bevölkerungsfortschreibung (Zensus 2022).
"""
import re

import openpyxl
import pandas as pd

from download import hole
from laender import LAENDER, namensindex, normalisiere

BASIS = "https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/"
AZR_URL = (BASIS + "Migration-Integration/Publikationen/Downloads-Migration/"
           "statistischer-bericht-auslaend-bevoelkerung-2010200{jj}7005.xlsx?__blob=publicationFile")
FORT_URL = (BASIS + "Bevoelkerungsstand/Publikationen/Downloads-Bevoelkerungsstand/"
            "statistischer-bericht-bevoelkerungsfortschreibung-zensus-2022-jaehrlich-"
            "5124108{jj}7005.xlsx?__blob=publicationFile")

# gemeinsame Altersgruppen: 0-4, 5-9, …, 80-84, 85+
UNTERGRENZEN = list(range(0, 90, 5))
GRUPPEN = [f"{u:02d}-{u + 4:02d}" for u in UNTERGRENZEN[:-1]] + ["85+"]
AZR_GRUPPEN = dict(zip(
    ["Alter_unter_5"] + [f"Alter_{u}_bis_unter_{u + 5}" for u in UNTERGRENZEN[1:-1]]
    + ["Alter_85_und_mehr"], GRUPPEN))
GESCHLECHT = {"insgesamt": "insgesamt", "maennlich": "maennlich", "weiblich": "weiblich"}
STATUS = {
    "Aufenthaltsrecht_nach_FreizuegG/EU": "anteil_freizuegigkeit",
    "Mit_Aufenthaltstitel_zeitlich_unbefristet": "anteil_titel_unbefristet",
    "Mit_Aufenthaltstitel_zeitlich_befristet": "anteil_titel_befristet",
    "Mit_Aufenthaltstitel_voelkerrechtliche_humanitaere_oder_politische_Gruende": "anteil_titel_humanitaer",
    "Mit_Aufenthaltstitel_zum_Zweck_der_Erwerbstaetigkeit": "anteil_titel_erwerb",
    "Mit_Aufenthaltstitel_zum_Zweck_der_Ausbildung": "anteil_titel_ausbildung",
    "Mit_Aufenthaltstitel_familiaere_Gruende": "anteil_titel_familie",
    "Ohne_Aufenthaltstitel_Duldung": "anteil_duldung",
    "Ohne_Aufenthaltstitel_Aufenthaltsgestattung": "anteil_gestattung",
}
SCHLUESSEL = {s: land for land, (s, _) in LAENDER.items() if land != "Deutschland"}


def _zahl(wert):
    """'-' bedeutet null, '.' unbekannt bzw. geheim."""
    text = str(wert).strip()
    if text == "-":
        return 0.0
    return pd.to_numeric(text, errors="coerce")


def _csv_blatt(mappe, name: str) -> pd.DataFrame:
    zeilen = mappe[name].iter_rows(values_only=True)
    kopf = [str(k) for k in next(zeilen) if k is not None]
    daten = pd.DataFrame([z[:len(kopf)] for z in zeilen], columns=kopf)
    for spalte in daten.select_dtypes(["object", "string"]):
        daten[spalte] = daten[spalte].map(lambda v: v.strip() if isinstance(v, str) else v)
    return daten


def _mit_land(daten: pd.DataFrame) -> pd.DataFrame:
    """Ordnet Zeilen über den Schlüssel zu (kombinierte Schlüssel wie
    '133, 170' oder '276_277' zählen zum Land mit dem aktuellen Schlüssel)."""
    def land(zeile):
        if zeile.Staatsangehoerigkeit == "Insgesamt":
            return "Ausländer"
        treffer = {SCHLUESSEL[s] for s in re.findall(r"\d{3}", str(zeile.Staatsangehoerigkeitsschluessel))
                   if s in SCHLUESSEL}
        return treffer.pop() if len(treffer) == 1 else None
    daten = daten.assign(land=daten.apply(land, axis=1))
    daten = daten.dropna(subset=["land"])
    doppelt = daten.groupby("land").Staatsangehoerigkeit.nunique()
    if (doppelt > 1).any():
        raise ValueError(f"mehrdeutige Zuordnung: {doppelt[doppelt > 1].index.tolist()}")
    return daten


def _auslaender(jahr: int):
    jj = str(jahr)[2:]
    mappe = openpyxl.load_workbook(hole(AZR_URL.format(jj=jj), f"destatis_azr_{jahr}.xlsx"), read_only=True)

    alter = _mit_land(_csv_blatt(mappe, "csv-12521-04"))
    alter = alter[alter.Alter.isin(AZR_GRUPPEN)]
    alter = pd.DataFrame({
        "jahr": jahr, "land": alter.land,
        "geschlecht": alter.Geschlecht.str.lower().map(GESCHLECHT),
        "altersgruppe": alter.Alter.map(AZR_GRUPPEN),
        "anzahl": alter.Auslaender_Anzahl.map(_zahl),
    })

    # Gesamtzahl für alle Staaten (Tabelle 10 ist vollständig)
    gesamt = _mit_land(_csv_blatt(mappe, "csv-12521-10"))
    merkmale = pd.DataFrame({
        "jahr": jahr, "land": gesamt.land,
        "bevoelkerung_azr": gesamt.Auslaender_Insgesamt_Anzahl.map(_zahl),
    })
    # Layout-Tabelle 10 hat keine Schlüssel: Zuordnung über den Namen
    namen = namensindex()
    namen.update({normalisiere(n): l for n, l in zip(gesamt.Staatsangehoerigkeit, gesamt.land)})
    sollwert = dict(zip(merkmale.land, merkmale.bevoelkerung_azr))
    spalten = ["durchschnittsalter", "aufenthaltsdauer_jahre", "anteil_ledig",
               "anteil_verheiratet", "anteil_in_de_geboren"]
    layout = {}
    for zeile in mappe["12521-10"].iter_rows(values_only=True):
        land = namen.get(normalisiere(zeile[0])) if zeile and zeile[0] else None
        # die Gesamtzahl bestätigt, dass die richtige Zeile getroffen wurde
        if land and land not in layout and _zahl(zeile[1]) == sollwert.get(land):
            werte = [_zahl(v) for v in zeile[2:7]]
            layout[land] = werte[:2] + [w / 100 for w in werte[2:]]
    if fehlend := set(sollwert) - set(layout):
        raise ValueError(f"{jahr}: Tabelle 12521-10 ohne passende Zeile für {sorted(fehlend)}")
    extra = pd.DataFrame.from_dict(layout, orient="index", columns=spalten)
    merkmale = merkmale.merge(extra, left_on="land", right_index=True, how="left")

    status = _mit_land(_csv_blatt(mappe, "csv-12521-09"))
    status = status.assign(n=status.Auslaender_Insgesamt_Anzahl.map(_zahl))
    breit = status.pivot_table(index="land", columns="Aufenthaltsrechtlicher_Status",
                               values="n", aggfunc="sum")
    anteile = breit[list(STATUS)].div(breit["Auslaendische_Bevoelkerung_insgesamt"], axis=0)
    merkmale = merkmale.merge(anteile.rename(columns=STATUS), left_on="land",
                              right_index=True, how="left")
    return alter, merkmale


def _deutsche(jahr: int):
    jj = str(jahr)[2:]
    mappe = openpyxl.load_workbook(hole(FORT_URL.format(jj=jj), f"destatis_fortschreibung_{jahr}.xlsx"), read_only=True)
    raw = _csv_blatt(mappe, "csv-12411-06")
    raw = raw[(pd.to_numeric(raw.Berichtsjahr, errors="coerce") == jahr) & (raw.Nationalitaet == "deutsch")]
    if raw.empty:
        raise ValueError(f"{jahr}: keine Altersdaten für Deutsche gefunden")
    jahre = pd.to_numeric(raw.Alter_Jahre.astype(str).str.replace("_uae", ""), errors="coerce")
    einzel = pd.DataFrame({
        "alter": jahre, "geschlecht": raw.Geschlecht.str.lower().map(GESCHLECHT),
        "anzahl": raw.Wert_Bevoelkerungszahl_Jahresende.map(_zahl),
    }).dropna(subset=["alter"])
    index = (einzel.alter.clip(upper=85) // 5).astype(int)
    einzel["altersgruppe"] = [GRUPPEN[i] for i in index]
    alter = einzel.groupby(["geschlecht", "altersgruppe"], as_index=False).anzahl.sum()
    alter = alter.assign(jahr=jahr, land="Deutschland")

    gesamt = einzel[einzel.geschlecht == "insgesamt"]
    # Altersmittel aus Einzeljahren (Jahresmitte); "100 und mehr" zählt als 100,5
    mittel = ((gesamt.alter + 0.5) * gesamt.anzahl).sum() / gesamt.anzahl.sum()
    merkmale = pd.DataFrame([{"jahr": jahr, "land": "Deutschland",
                              "bevoelkerung_azr": None,
                              "durchschnittsalter": round(mittel, 1)}])
    return alter, merkmale


def zeitreihe(jahr: int) -> pd.DataFrame:
    """Deutsche und Nichtdeutsche am 31.12. seit 1990 nach Einzelalter
    (Bevölkerungsfortschreibung; Zensusbrüche 2011 und 2022)."""
    mappe = openpyxl.load_workbook(hole(FORT_URL.format(jj=str(jahr)[2:]), f"destatis_fortschreibung_{jahr}.xlsx"), read_only=True)
    raw = _csv_blatt(mappe, "csv-12411-05")
    daten = pd.DataFrame({
        "jahr": pd.to_numeric(raw.Berichtsjahr, errors="coerce"),
        "gruppe": raw.Nationalitaet,
        "alter": raw.Alter_Jahre.astype(str).str.replace("_uae", ""),
        "anzahl": raw.Wert_Bevoelkerungszahl_Jahresende.map(_zahl),
    }).dropna(subset=["jahr"])
    daten["jahr"] = daten.jahr.astype(int)
    return daten


def erhebe(jahre):
    """liefert (Altersstruktur, Merkmale) für alle Jahre"""
    alter, merkmale = [], []
    for jahr in jahre:
        for a, m in (_auslaender(jahr), _deutsche(jahr)):
            alter.append(a)
            merkmale.append(m.dropna(axis=1, how="all"))
    alter = pd.concat(alter, ignore_index=True)
    alter = alter[["jahr", "land", "geschlecht", "altersgruppe", "anzahl"]]
    return (alter.sort_values(["jahr", "land", "geschlecht", "altersgruppe"], ignore_index=True),
            pd.concat(merkmale, ignore_index=True).sort_values(["jahr", "land"], ignore_index=True))
