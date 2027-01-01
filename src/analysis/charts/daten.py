"""Gemeinsame Datenzugriffe und Kennzahlen für die Grafiken."""
from functools import lru_cache

import pandas as pd

from pfade import PROCESSED

OFFENCE = {
    "------": "Alle Straftaten",
    "890000": "Alle Straftaten ohne ausländerrechtliche Verstöße",
    "000000": "Straftaten gegen das Leben",
    "110000": "Sexualdelikte",
    "210000": "Raub",
    "220000": "Körperverletzung",
    "222000": "Gefährliche und schwere Körperverletzung",
}
# nur als Rate der Ansässigen aufbereitet (tvbz, ansaessige)
OFFENCE_TVBZ = {
    "100000": "Sexualdelikte insgesamt",
    "****00": "Diebstahl",
    "510000": "Betrug",
    "673000": "Beleidigung",
    "674000": "Sachbeschädigung",
    "730000": "Rauschgiftdelikte",
}
# Hinweis für alle Grafiken, die einzelne Staatsbürgerschaften je Einwohner vergleichen
STRASSENKRIMINALITAET = (
    "Straßenkriminalität fasst Taten zusammen, die meist im öffentlichen Raum geschehen: "
    "Raub, gefährliche Körperverletzung und Sachbeschädigung auf Straßen, Wegen und Plätzen, "
    "Diebstahl von Fahrrädern und Autos, Diebstahl aus Autos und Automaten, Taschendiebstahl,"
    " sexuelle Belästigung, Exhibitionismus und Landfriedensbruch.")  # Summenschlüssel 899000, Liste im Bericht zur PKS 2025
NENNER_REGISTER = ("Die Einwohnerzahlen stammen aus dem Ausländerzentralregister. Mit der amtlichen Bevölkerungsstatistik "
                   "wären die Raten der Ausländer etwa ein Siebtel höher.")


@lru_cache
def lies(name: str) -> pd.DataFrame:
    pfad = PROCESSED / f"{name}.csv"
    if not pfad.exists():
        raise SystemExit(f"{pfad} fehlt – zuerst 'python src/analysis/erheben.py' ausführen")
    return pd.read_csv(pfad, dtype={"schluessel": str})


def zeitreihe(schluessel: str, spalte="tatverdaechtige") -> pd.DataFrame:
    """Jahr × Gruppe: Zahl der Tatverdächtigen"""
    z = lies("pks_zeitreihe")
    return z[z.schluessel == schluessel].pivot(index="jahr", columns="gruppe", values=spalte)


def einwohner() -> pd.DataFrame:
    """Berichtsjahr × Gruppe: Einwohner am 31.12. des Vorjahres (alle Altersjahre)"""
    b = lies("bevoelkerung_zeitreihe")
    b = b[b.alter.astype(str) == "insgesamt"]
    breit = b.pivot(index="jahr", columns="gruppe", values="anzahl")
    breit.index = breit.index + 1
    return breit


def tvbz(schluessel: str) -> pd.DataFrame:
    """Jahr × Gruppe: veröffentlichte und standardisierte Tatverdächtigenbelastung.

    Die standardisierte Zahl zeigt, wie hoch die Rate wäre, wenn die Gruppe die
    Alters- und Geschlechtsstruktur der gesamten Bevölkerung ab 8 Jahren im
    letzten Berichtsjahr hätte (direkte Standardisierung).
    """
    raten = lies("tvbz")
    raten = raten[raten.schluessel == schluessel]
    bev = lies("tvbz_bevoelkerung")
    standard = bev[(bev.jahr == bev.jahr.max()) & (bev.geschlecht != "insgesamt")]
    gewichte = standard.groupby(["geschlecht", "altersgruppe"]).anzahl.sum()
    gewichte = (gewichte / gewichte.sum()).rename("gewicht").reset_index()

    einzel = raten[(raten.geschlecht != "insgesamt") & (raten.altersgruppe != "ab_8")]
    einzel = einzel.merge(gewichte, on=["geschlecht", "altersgruppe"], validate="m:1")
    if einzel.tvbz.isna().any():
        raise ValueError(f"TVBZ {schluessel}: Lücken in den Altersraten")
    einzel["beitrag"] = einzel.tvbz * einzel.gewicht
    standardisiert = einzel.groupby(["jahr", "gruppe"]).beitrag.sum().rename("standardisiert")
    roh = raten[(raten.geschlecht == "insgesamt") & (raten.altersgruppe == "ab_8")]
    roh = roh.set_index(["jahr", "gruppe"]).tvbz.rename("roh")
    return pd.concat([roh, standardisiert], axis=1)


def ansaessige(schluessel: str, jahr: int) -> pd.Series:
    """Gruppe: Zahl der Tatverdächtigen ab 8 Jahren mit Wohnsitz in Deutschland.

    Das BKA veröffentlicht nur die Rate und die Bevölkerung dazu. Ihr Produkt ergibt
    die Zahl; dass sie ganzzahlig ist, bestätigt, dass beide zusammengehören.
    """
    bev = lies("tvbz_bevoelkerung")
    bev = bev[(bev.jahr == jahr) & (bev.geschlecht == "insgesamt")].groupby("gruppe").anzahl.sum()
    zahl = tvbz(schluessel).loc[jahr].roh * bev / 1e5
    if ((zahl - zahl.round()).abs() > 0.01).any():
        raise ValueError(f"Ansässige {schluessel} {jahr}: Rate und Bevölkerung passen nicht zusammen: {zahl}")
    return zahl.round().astype(int)


def stufen(jahr: int, straftaten=OFFENCE) -> pd.DataFrame:
    """Überrepräsentation Nichtdeutscher (Rate durch Rate der Deutschen, ab 8 Jahren)
    in drei Schritten je Straftat."""
    bev = lies("tvbz_bevoelkerung")
    bev = bev[(bev.jahr == jahr) & (bev.geschlecht == "insgesamt")]
    ab8 = bev.groupby("gruppe").anzahl.sum()
    zeilen = []
    for schluessel, name in straftaten.items():
        alle = zeitreihe(schluessel, "tatverdaechtige_ab_8").loc[jahr]
        t = tvbz(schluessel).loc[jahr]
        rate = alle[ab8.index] / ab8 * 1e5
        zeilen.append({
            "schluessel": schluessel, "straftat": name,
            "alle_tatverdaechtigen": rate["nichtdeutsch"] / rate["deutsch"],
            "nur_ansaessige": t.roh["nichtdeutsch"] / t.roh["deutsch"],
            "ansaessige_standardisiert":
                t.standardisiert["nichtdeutsch"] / t.standardisiert["deutsch"],
        })
    return pd.DataFrame(zeilen)


def _deutsche_je_alter(jahr: int, schluessel: str) -> dict:
    """(Geschlecht, Alter) → Rate der Deutschen, 8 bis 99 Jahre"""
    raten = lies("tvbz")
    raten = raten[(raten.jahr == jahr) & (raten.schluessel == schluessel) & (raten.gruppe == "deutsch")
                  & (raten.geschlecht != "insgesamt") & (raten.altersgruppe != "ab_8")]
    je_alter = {}
    for z in raten.itertuples():
        von, bis = (60, 99) if z.altersgruppe == "60+" else map(int, z.altersgruppe.split("-"))
        je_alter |= {(z.geschlecht, alter): z.tvbz for alter in range(von, bis + 1)}
    if len(je_alter) != 2 * (99 - 8 + 1):
        raise ValueError(f"TVBZ {schluessel} {jahr}: Lücken in den Altersgruppen")
    return je_alter


def raten_ansaessig(schluessel: str) -> pd.DataFrame:
    """Je Staat amtliche Rate ab 8 Jahren und Vielfaches der Deutschen. Zähler und Nenner enthalten nur Menschen mit
    Wohnsitz in Deutschland; aus T62 und dem Ausländerzentralregister lässt sich das nicht berechnen."""
    t = lies("tvbz_staaten")
    t = t[(t.schluessel == schluessel) & (t.altersgruppe == "ab_8")].set_index("land")
    return pd.DataFrame({"rate": t.insgesamt, "faktor": t.insgesamt / t.insgesamt["Deutschland"]})


def bereinigt_ansaessig(jahr: int, schluessel: str) -> pd.Series:
    """Wie raten_ansaessig, im Verhältnis zu Deutschen gleichen Alters und Geschlechts (indirekte Standardisierung).

    Den Altersaufbau je Staat liefert das Ausländerzentralregister, Ende des Vorjahres wie bei den amtlichen Raten;
    seine Höhe geht nicht ein."""
    je_alter = _deutsche_je_alter(jahr, schluessel)
    bev = lies("bevoelkerung_alter")
    bev = bev[(bev.jahr == jahr - 1) & (bev.geschlecht != "insgesamt")]
    zeilen = []
    for z in bev.itertuples():
        von, bis = (85, 99) if z.altersgruppe == "85+" else map(int, z.altersgruppe.split("-"))
        je_jahr = z.anzahl / (bis - von + 1)  # innerhalb einer Altersgruppe gleich verteilt
        zeilen += [(z.land, je_jahr, je_jahr * je_alter[z.geschlecht, a]) for a in range(max(von, 8), bis + 1)]
    summe = pd.DataFrame(zeilen, columns=["land", "einwohner", "verdaechtige"]).groupby("land").sum()
    faktor = (raten_ansaessig(schluessel).rate / (summe.verdaechtige / summe.einwohner)).dropna()
    return faktor / faktor["Deutschland"]


def abweichung_ohne_wohnsitz(jahr: int, schluessel="222000") -> pd.Series:
    """Je Staat mit amtlicher Rate: unser Vielfaches der Deutschen (T62 durch Einwohner laut Register, auch Verdächtige
    ohne Wohnsitz) geteilt durch das amtliche (nur Wohnsitz in Deutschland). 1 = keine Abweichung."""
    verdacht = nationalitaeten(jahr, schluessel)
    b = lies("bevoelkerung_alter")
    rate = verdacht / b[(b.jahr == jahr) & (b.geschlecht == "insgesamt")].groupby("land").anzahl.sum()
    amtlich = raten_ansaessig(schluessel).faktor.drop("Deutschland")
    return (rate / rate["Deutschland"]).reindex(amtlich.index) / amtlich


def anteil_ohne_wohnsitz(jahr: int, schluessel: str) -> float:
    """Anteil der ausländischen Tatverdächtigen ab 8 Jahren ohne Wohnsitz in Deutschland"""
    return 1 - ansaessige(schluessel, jahr)["nichtdeutsch"] / zeitreihe(schluessel, "tatverdaechtige_ab_8").loc[
        jahr, "nichtdeutsch"]


def nationalitaeten(jahr: int, schluessel: str) -> pd.Series:
    n = lies("tatverdaechtige_nationalitaet")
    n = n[(n.jahr == jahr) & (n.schluessel == schluessel)]
    return n.set_index("land").tatverdaechtige
