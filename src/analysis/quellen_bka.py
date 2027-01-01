"""Bundeskriminalamt: PKS-Tabellen zu Tatverdächtigen.

  Zeitreihen T20/T40/T50   alle Tatverdächtigen seit 1987
  Zeitreihen TVBZ          ansässige Tatverdächtige je 100.000 Einwohner nach
                           Alter und Geschlecht, seit 2009
  Bevölkerungstabellen     die zugehörigen Einwohnerzahlen
  T62                      Tatverdächtige nach Staatsangehörigkeit, 2023–2025

Bekannte Unstimmigkeit in der Quelle: Für deutsche Frauen 2013 passt die
Belastungszahl „ab 8 Jahren“ nicht zu den Altersraten (siehe README).
"""
import warnings

import openpyxl
import pandas as pd

from download import hole
from laender import LAENDER

BASIS = "https://www.bka.de/SharedDocs/Downloads/DE/Publikationen/PolizeilicheKriminalstatistik/"
ENDE = ".xlsx?__blob=publicationFile"
STAND = 2025  # Berichtsjahr, aus dem Zeitreihen und Bevölkerung stammen

# Straftatenschlüssel, die ausgewertet werden
SCHLUESSEL = {
    "------": "Straftaten insgesamt",
    "890000": "Straftaten ohne ausländerrechtliche Verstöße",
    "000000": "Straftaten gegen das Leben",
    "110000": "Sexualdelikte",
    "210000": "Raub",
    "220000": "Körperverletzung",
    "222000": "Gefährliche und schwere Körperverletzung",
    "674000": "Sachbeschädigung",
    "****00": "Diebstahl insgesamt",
    "892000": "Gewaltkriminalität",  # Summenschlüssel des BKA (Grafik 60)
    "892500": "Mord, Totschlag und Tötung auf Verlangen",
}
# nur für Zeitreihen und Belastungszahlen, nicht je Staatsangehörigkeit (Grafiken 06, 07 und 59)
SCHLUESSEL_WEITERE = {
    "100000": "Straftaten gegen die sexuelle Selbstbestimmung insgesamt",  # 110000 ist nur ein Teil davon
    "143000": "Verbreitung pornografischer Inhalte",  # Teil von 100000, für den Hinweis in Grafik 59
    "510000": "Betrug",
    "673000": "Beleidigung",
    "730000": "Rauschgiftdelikte",
    "899000": "Straßenkriminalität",  # Summenschlüssel des BKA (Grafik 24)
}
# verständliche einzelne Straftaten je Staatsangehörigkeit (Grafik 50). Nicht dabei: ausländerrechtliche Verstöße,
# das Luftsicherheitsgesetz (vor allem Flugreisende) und Cannabis (Erfassung 2024 geändert)
SCHLUESSEL_STRAFTATEN = {
    "890000": "Straftaten ohne ausländerrechtliche Verstöße",
    "***100": "Autodiebstahl", "***300": "Fahrraddiebstahl", "*26*00": "Ladendiebstahl",
    "*90*00": "Taschendiebstahl", "435*00": "Wohnungseinbruch", "*45*00": "Diebstahl von Baustellen",
    "***700": "Diebstahl aus Automaten", "511201": "Tankbetrug", "515001": "Schwarzfahren",
    "517800": "Sozialleistungsbetrug", "514200": "Subventionsbetrug", "633000": "Geldwäsche",
    "661000": "Illegales Glücksspiel", "662001": "Fischwilderei", "675200": "Sprengstoffexplosionen",
    "623000": "Landfriedensbruch", "715010": "Markenfälschung", "726200": "Verstöße gegen das Waffengesetz",
    "140010": "Verbotene Prostitution", "895000": "Menschenhandel", "732100": "Handel mit Heroin",
    "732200": "Handel mit Kokain", "732700": "Handel mit Crystal Meth", "552000": "Falschgeld",
    "652000": "Bestechung", "522000": "Vorenthalten von Arbeitsentgelt", "210000": "Raub",
    "892500": "Mord und Totschlag", "222000": "Gefährliche Körperverletzung", "111000": "Vergewaltigung",
    "674000": "Sachbeschädigung", "540010": "Missbrauch von Ausweisen", "621000": "Widerstand gegen die Polizei",
    "743020": "Verstöße gegen das Tierschutzgesetz", "676400": "Illegale Abfallentsorgung", "716520": "Doping",
}
GRUPPEN = ("insgesamt", "deutsch", "nichtdeutsch")
ZEITREIHEN = {
    "insgesamt": "Interpretation/Tatverdaechtige/ZR-TV-01-T20-TV-insg_xls",
    "deutsch": "Interpretation/Tatverdaechtige/ZR-TV-04-T40-TV-insg-deutsch_xls",
    "nichtdeutsch": "Interpretation/Tatverdaechtige/ZR-TV-07-T50-TV-insg-nichtdeutsch_xls",
}
TVBZ = {
    ("deutsch", "insgesamt"): "ZR-BZ-01-T40-TVBZ-insg-deutsch_xls",
    ("deutsch", "maennlich"): "ZR-BZ-02-T40-TVBZ-maennlich-deutsch_xls",
    ("deutsch", "weiblich"): "ZR-BZ-03-T40-TVBZ-weiblich-deutsch_xls",
    ("nichtdeutsch", "insgesamt"): "ZR-BZ-01-T50-TVBZgesamtnichtdeutsch2009_xls",
    ("nichtdeutsch", "maennlich"): "ZR-BZ-02-T50-TVBZmaennlichnichtdeutsch2009_xls",
    ("nichtdeutsch", "weiblich"): "ZR-BZ-03-T50-TVBZweiblichnichtdeutsch2009_xls",
}
BEVOELKERUNG = {"deutsch": "01-BU-BV-TVBZ-deu-ab-2009_xls",
                "nichtdeutsch": "01-BU-BV-TVBZ-ndeu-ab-2009_xls"}
T62 = "{jahr}/Bund/Tatverdaechtige/BU-TV-22-T62-TV-Staatsangehoerigkeiten_xls"

# Altersgruppen ab 8 Jahren und ihre Spaltenposition (gleich in den TVBZ- und
# Bevölkerungstabellen; dazwischen liegen Zwischensummen)
ALTERSSPALTEN = {"8-9": 4, "10-11": 5, "12-13": 6, "14-15": 8, "16-17": 9, "18-20": 11,
                 "21-22": 13, "23-24": 14, "25-29": 16, "30-39": 17, "40-49": 18,
                 "50-59": 19, "60+": 20}


def _zeilen(pfad: str, name: str):
    mappe_pfad = hole(BASIS + pfad + ENDE, name)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mappe = openpyxl.load_workbook(mappe_pfad, read_only=True, data_only=True)
        zeilen = list(mappe.worksheets[0].iter_rows(values_only=True))
    mappe.close()
    return zeilen


def _schluessel(wert):
    if wert is None:
        return None
    text = str(wert).strip()
    return text.zfill(6) if text.isdigit() else text


def zeitreihe() -> pd.DataFrame:
    teile = []
    for gruppe, pfad in ZEITREIHEN.items():
        for z in _zeilen(f"{STAND}/{pfad}", f"bka_zeitreihe_tv_{gruppe}.xlsx"):
            if z and _schluessel(z[0]) in SCHLUESSEL | SCHLUESSEL_WEITERE and isinstance(z[2], int):
                # Spalten 5 und 6: Kinder unter 6 bzw. von 6 bis unter 8 Jahren
                teile.append((z[2], _schluessel(z[0]), gruppe, z[3],
                              z[3] - int(z[4] or 0) - int(z[5] or 0)))
    daten = pd.DataFrame(teile, columns=["jahr", "schluessel", "gruppe", "tatverdaechtige",
                                         "tatverdaechtige_ab_8"])
    if daten.duplicated(["jahr", "schluessel", "gruppe"]).any():
        raise ValueError("Zeitreihe: doppelte Zeilen")
    return daten.sort_values(["schluessel", "gruppe", "jahr"], ignore_index=True)


def tvbz() -> pd.DataFrame:
    teile = []
    for (gruppe, geschlecht), datei in TVBZ.items():
        pfad = f"{STAND}/Interpretation/Belastungszahlen/{datei}"
        for z in _zeilen(pfad, f"bka_tvbz_{gruppe}_{geschlecht}.xlsx"):
            if z and _schluessel(z[0]) in SCHLUESSEL | SCHLUESSEL_WEITERE and isinstance(z[2], int):
                werte = {"ab_8": z[3], **{alter: z[i] for alter, i in ALTERSSPALTEN.items()}}
                teile += [(z[2], _schluessel(z[0]), gruppe, geschlecht, alter, wert)
                          for alter, wert in werte.items()]
    daten = pd.DataFrame(teile, columns=["jahr", "schluessel", "gruppe", "geschlecht",
                                         "altersgruppe", "tvbz"])
    daten["tvbz"] = pd.to_numeric(daten.tvbz, errors="coerce")
    if daten.duplicated(list(daten.columns[:5])).any():
        raise ValueError("TVBZ: doppelte Zeilen")
    return daten


def tvbz_bevoelkerung() -> pd.DataFrame:
    """Einwohner, mit denen das BKA die TVBZ eines Berichtsjahrs berechnet
    (Stand 31.12. des Vorjahres)."""
    teile = {}
    for gruppe, datei in BEVOELKERUNG.items():
        geschlecht = None
        for z in _zeilen(f"{STAND}/Sonst_Tabellen/{datei}", f"bka_bevoelkerung_{gruppe}.xlsx"):
            titel = str(z[0] or "")
            if "Wohnbevölkerung -" in titel:
                geschlecht = {"insg": "insgesamt", "männ": "maennlich", "weib": "weiblich"}[
                    titel.split("-")[1][:4]]
            if not (geschlecht and z[1] is not None and str(z[0]) in ("40", "50")):
                continue
            # Zensusumstellungen stehen doppelt da (vZ/nZ bzw. Z11/Z22); die
            # TVBZ verwenden die neuere, später genannte Zeile
            jahr = int(str(z[1])[:4])
            for alter, i in ALTERSSPALTEN.items():
                teile[jahr, gruppe, geschlecht, alter] = z[i]
    daten = pd.DataFrame([(*k, v) for k, v in teile.items()],
                         columns=["jahr", "gruppe", "geschlecht", "altersgruppe", "anzahl"])
    daten["anzahl"] = pd.to_numeric(daten.anzahl, errors="raise")
    return daten


def nationalitaeten(jahre, straftaten=SCHLUESSEL) -> pd.DataFrame:
    """T62: Tatverdächtige je Straftat und Staatsangehörigkeit (alle, auch ohne
    Wohnsitz in Deutschland)."""
    bekannt = {s: land for land, (s, _) in LAENDER.items()}
    teile = []
    for jahr in jahre:
        zeilen = _zeilen(T62.format(jahr=jahr), f"bka_t62_{jahr}.xlsx")
        start = next(i for i, z in enumerate(zeilen) if z and z[0] == "Schlüssel")
        codes, namen = zeilen[start - 1], zeilen[start]
        spalten = {2: "Tatverdächtige insgesamt"}
        for i in range(3, len(namen)):
            if namen[i] is None:
                continue
            code = str(codes[i] or "").strip()
            name = str(namen[i]).strip()
            if name == "Nichtdeutsche insgesamt":
                name = "Ausländer"
            spalten[i] = bekannt.get(code, name)
        if len(set(spalten.values())) != len(spalten):
            raise ValueError(f"T62 {jahr}: Spaltennamen nicht eindeutig")
        for z in zeilen[start + 1:]:
            if z and _schluessel(z[0]) in straftaten:
                teile += [(jahr, _schluessel(z[0]), land, int(z[i] or 0))
                          for i, land in spalten.items()]
    t = pd.DataFrame(teile, columns=["jahr", "schluessel", "land", "tatverdaechtige"])
    if fehlend := {(j, s) for j in jahre for s in straftaten} - set(zip(t.jahr, t.schluessel)):
        raise ValueError(f"T62: Straftaten fehlen: {sorted(fehlend)}")
    return t


T911 = "{jahr}/Bund/Opfer/BU-O-04-T911-O-Staatsangehoerigkeiten_xls"
# Straftaten, für die Opferzahlen übernommen werden (892500: Mord, Totschlag, Tötung auf Verlangen)
OPFERSCHLUESSEL = ("------", "892500", "110000", "111000", "210000", "220000", "222000")


def opfer(jahre) -> pd.DataFrame:
    """T911: Opfer (vollendete und versuchte Taten) je Straftat und
    Staatsangehörigkeit. Gezählt werden Opferwerdungen, nicht Personen; auch
    Opfer ohne Wohnsitz in Deutschland. Keine Trennung nach Geschlecht."""
    bekannt = {s: land for land, (s, _) in LAENDER.items()}
    teile = []
    for jahr in jahre:
        zeilen = _zeilen(T911.format(jahr=jahr), f"bka_t911_{jahr}.xlsx")
        start = next(i for i, z in enumerate(zeilen) if z and z[0] == "Schlüssel")
        codes, namen = zeilen[start - 1], zeilen[start]
        spalten = {3: "Opfer insgesamt"}
        for i in range(4, len(namen)):
            if namen[i] is None:
                continue
            code, name = str(codes[i] or "").strip(), str(namen[i]).strip()
            if name == "Nichtdeutsche insgesamt":
                name = "Ausländer"
            spalten[i] = bekannt.get(code, name)
        if len(set(spalten.values())) != len(spalten):
            raise ValueError(f"T911 {jahr}: Spaltennamen nicht eindeutig")
        gefunden = set()
        for z in zeilen[start + 1:]:
            if z and _schluessel(z[0]) in OPFERSCHLUESSEL and str(z[2]).startswith("insg"):
                werte = {land: int(z[i] or 0) for i, land in spalten.items()}
                if werte["Deutschland"] + werte["Ausländer"] != werte["Opfer insgesamt"]:
                    raise ValueError(f"T911 {jahr} {z[0]}: Deutsche + Nichtdeutsche ≠ insgesamt")
                gefunden.add(_schluessel(z[0]))
                teile += [(jahr, _schluessel(z[0]), land, n) for land, n in werte.items()]
        if fehlend := set(OPFERSCHLUESSEL) - gefunden:
            raise ValueError(f"T911 {jahr}: Straftaten fehlen: {sorted(fehlend)}")
    return pd.DataFrame(teile, columns=["jahr", "schluessel", "land", "opfer"])
