"""Verbindet die PKS-Daten mit den Zusatzdaten zu einem Analysedatensatz.

    python src/analysis/analyse.py [--daten original|bereinigt]

Ergebnis in output/:
  analysedatensatz_<variante>.csv   eine Zeile je Jahr, Land und Delikt
  abdeckung_<variante>.csv          welche Länder bei welcher Spalte fehlen

Hinweise zur Interpretation:
  * Zusammenhänge zwischen Länderwerten sagen nichts über Einzelpersonen aus.
  * Kennzahlen der Herkunftsländer beschreiben die Bevölkerung dort, nicht die
    in Deutschland lebenden Staatsangehörigen.
  * svb_je_100 und arbeitslose_je_100 beziehen sich auf die 15- bis
    64-Jährigen laut Ausländerzentralregister (Deutsche: Fortschreibung). Sie
    sind keine amtlichen Quoten; Beschäftigte zählen am Arbeitsort, also
    einschließlich Einpendlern aus dem Ausland.
"""
import argparse

import pandas as pd

import laender
import lizenzen
import pks
from pfade import OUTPUT, PROCESSED, PKS_DATEIEN

# so viele Jahre darf eine Herkunftsland-Kennzahl höchstens zurückliegen
HOECHSTALTER = 10
# Gefechtstote: ein alter Wert wäre irreführend; fehlend heißt meist "kein Konflikt"
HOECHSTALTER_JE_KENNZAHL = {"kriegstote": 2}


def _lies(name: str) -> pd.DataFrame:
    pfad = PROCESSED / name
    if not pfad.exists():
        raise SystemExit(f"{pfad} fehlt – zuerst 'python src/analysis/erheben.py' ausführen")
    return pd.read_csv(pfad)


def herkunft_je_jahr(jahre) -> pd.DataFrame:
    """je Jahr und Land der jüngste Wert bis zu diesem Jahr, samt Wertejahr"""
    lang = _lies("herkunftsland.csv")
    # nicht weitergebbare Kennzahlen: nur vorhanden, wenn erheben.py gelaufen ist
    if (PROCESSED / "herkunftsland_unfrei.csv").exists():
        lang = pd.concat([lang, _lies("herkunftsland_unfrei.csv")], ignore_index=True)
    lang = lang.rename(columns={"jahr": "wertjahr"})
    teile = []
    for jahr in jahre:
        grenze = lang.indikator.map(HOECHSTALTER_JE_KENNZAHL).fillna(HOECHSTALTER)
        auswahl = lang[(lang.wertjahr <= jahr) & (lang.wertjahr >= jahr - grenze)]
        auswahl = auswahl.sort_values("wertjahr").groupby(["iso3", "indikator"]).tail(1)
        breit = auswahl.pivot(index="iso3", columns="indikator", values=["wert", "wertjahr"])
        spalten = {}
        for name in sorted(lang.indikator.unique()):
            if ("wert", name) in breit:
                spalten[name] = breit["wert", name]
                spalten[f"{name}_jahr"] = breit["wertjahr", name].astype("Int64")
        teile.append(pd.DataFrame(spalten).reset_index().assign(jahr=jahr))
    return pd.concat(teile, ignore_index=True)


def altersmerkmale() -> pd.DataFrame:
    """Anteile aus der Alters- und Geschlechtsverteilung je Jahr und Land"""
    alter = _lies("bevoelkerung_alter.csv")
    unten = alter.altersgruppe.str[:2].astype(int)
    insgesamt = alter.geschlecht == "insgesamt"
    maennlich = alter.geschlecht == "maennlich"
    auswahl = {
        "bevoelkerung_altersdaten": insgesamt,
        "maennlich": maennlich,
        "unter_15": insgesamt & (unten < 15),
        "15_bis_34": insgesamt & unten.between(15, 34),
        "maenner_15_bis_34": maennlich & unten.between(15, 34),
        "65_plus": insgesamt & (unten >= 65),
        "15_bis_64": insgesamt & unten.between(15, 64),
    }
    summen = pd.DataFrame({
        name: alter[maske].groupby(["jahr", "land"]).anzahl.sum(min_count=1)
        for name, maske in auswahl.items()
    })
    gesamt = summen.bevoelkerung_altersdaten
    ergebnis = pd.DataFrame({"bevoelkerung_altersdaten": gesamt,
                             "bevoelkerung_15_bis_64": summen["15_bis_64"]})
    for name in ("maennlich", "unter_15", "15_bis_34", "maenner_15_bis_34", "65_plus"):
        ergebnis[f"anteil_{name}"] = summen[name] / gesamt
    return ergebnis.reset_index()


def arbeitsmarkt() -> pd.DataFrame:
    daten = _lies("arbeitsmarkt.csv")
    gesamt = daten[daten.merkmal == "insgesamt"].drop(columns="merkmal")
    entgelt = daten.pivot(index=["jahr", "land"], columns="merkmal", values="medianentgelt")
    entgelt = entgelt[["maennlich", "weiblich", "25_bis_54"]].add_prefix("medianentgelt_")
    return gesamt.merge(entgelt.reset_index(), on=["jahr", "land"], how="left")


def baue(variante: str = "bereinigt") -> pd.DataFrame:
    daten = pks.lade(variante)
    jahre = sorted(daten.jahr.unique())
    stamm = laender.tabelle()
    unbekannt = set(daten.land) - set(stamm.land) - {"Ausländer"}
    if unbekannt:
        raise ValueError(f"Länder ohne Stammdaten: {sorted(unbekannt)}")

    daten = daten.merge(stamm, on="land", how="left", validate="m:1")
    vorgesehen = lizenzen.vorgesehen()
    if "entfernung.csv" in vorgesehen:
        entfernung = _lies("entfernung.csv")[["iso3", "entfernung_km", "grenzentfernung_km"]]
        daten = daten.merge(entfernung, on="iso3", how="left", validate="m:1")
    if "herkunftsland.csv" in vorgesehen:
        daten = daten.merge(herkunft_je_jahr(jahre), on=["jahr", "iso3"], how="left", validate="m:1")
    for tabelle, zusatz in (("bevoelkerung_merkmale.csv", lambda: _lies("bevoelkerung_merkmale.csv")),
                            ("bevoelkerung_alter.csv", altersmerkmale), ("arbeitsmarkt.csv", arbeitsmarkt)):
        if tabelle in vorgesehen:
            daten = daten.merge(zusatz(), on=["jahr", "land"], how="left", validate="m:1")
    if "arbeitsmarkt.csv" not in vorgesehen:
        return daten
    for name, spalte in (("svb", "beschaeftigte_svb"), ("arbeitslose", "arbeitslose")):
        daten[f"{name}_je_100"] = 100 * daten[spalte] / daten.bevoelkerung_15_bis_64
    return daten


def pruefe(daten: pd.DataFrame) -> None:
    """vergleicht die Bevölkerungszahlen der PKS-Datei mit den Destatis-Daten"""
    je_land = daten.drop_duplicates(["jahr", "land"])
    # Altersgruppen sind im Register gerundet, daher kleine Toleranz
    for spalte, toleranz, titel in (("bevoelkerung_azr", 0, "Ausländerzentralregister"),
                                    ("bevoelkerung_altersdaten", 50, "Summe der Altersgruppen")):
        differenz = je_land.bevoelkerung - je_land[spalte]
        abweichend = je_land[differenz.abs() > toleranz]
        print(f"\nBevölkerung PKS-Datei gegen {titel}: {len(abweichend)} Abweichungen")
        for z in abweichend.itertuples():
            print(f"  {z.jahr} {z.land}: {z.bevoelkerung:,} statt {getattr(z, spalte):,.0f}")


def abdeckung(daten: pd.DataFrame) -> pd.DataFrame:
    je_land = daten[daten.land != "Ausländer"].drop_duplicates(["jahr", "land"])
    spalten = [s for s in je_land.columns[je_land.columns.get_loc("kontinent"):]
               if not s.endswith("_jahr")]
    zeilen = []
    for jahr, gruppe in je_land.groupby("jahr"):
        for spalte in spalten:
            fehlt = sorted(gruppe.land[gruppe[spalte].isna()])
            zeilen.append({"jahr": jahr, "spalte": spalte,
                           "vorhanden": len(gruppe) - len(fehlt), "laender": len(gruppe),
                           "fehlende_laender": "; ".join(fehlt)})
    return pd.DataFrame(zeilen)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--daten", choices=list(PKS_DATEIEN), default="bereinigt")
    variante = parser.parse_args().daten

    daten = baue(variante)
    luecken = abdeckung(daten)
    OUTPUT.mkdir(exist_ok=True)
    daten.to_csv(OUTPUT / f"analysedatensatz_{variante}.csv", index=False)
    luecken.to_csv(OUTPUT / f"abdeckung_{variante}.csv", index=False)

    print(f"Datenstand '{variante}': {len(daten)} Zeilen, {daten.shape[1]} Spalten")
    for jahr, gruppe in daten.groupby("jahr"):
        print(f"  {jahr}: {gruppe.land[~gruppe.ist_aggregat].nunique()} Länder ohne Deutschland/Ausländer")
    pruefe(daten)
    letztes = luecken[(luecken.jahr == luecken.jahr.max()) & (luecken.vorhanden < luecken.laender)]
    print(f"\nLückenhafte Spalten {luecken.jahr.max()} (vorhanden/Länder):")
    for z in letztes.sort_values("vorhanden").itertuples():
        print(f"  {z.spalte}: {z.vorhanden}/{z.laender}")


if __name__ == "__main__":
    main()
