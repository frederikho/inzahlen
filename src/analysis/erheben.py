"""Erhebt alle Zusatzdaten und schreibt sie nach data/processed.

    python src/analysis/erheben.py

Bereits geladene Dateien aus data/raw werden wiederverwendet; zum erneuten
Abruf die betreffende Datei löschen. Zum Schluss wird das Lizenzregister geprüft;
der Aufruf endet mit Fehler, wenn darin eine Datei fehlt. Erhoben wird nur, was im
Register steht: Der öffentliche Stand enthält nur die Quellen seiner Grafiken.
"""
import importlib
import sys
import tomllib

import lizenzen
from pfade import PROCESSED, JAHRE

# Skript → Tabellen, die es erzeugt, in dieser Reihenfolge (Eurostat prüft gegen die PKS)
SKRIPTE = {
    "laender": ["laender.csv"],
    "quellen_herkunftsland": ["herkunftsland.csv", "herkunftsland_unfrei.csv", "entfernung.csv", "muslimanteil.csv"],
    "quellen_destatis": ["bevoelkerung_alter.csv", "bevoelkerung_merkmale.csv", "bevoelkerung_zeitreihe.csv"],
    "quellen_bka": ["pks_zeitreihe.csv", "tvbz.csv", "tvbz_bevoelkerung.csv", "tatverdaechtige_nationalitaet.csv",
                    "tatverdaechtige_straftaten.csv", "opfer_nationalitaet.csv"],
    "quellen_bundestag": ["tvbz_staaten.csv"],
    "quellen_strafverfolgung": ["verurteilte.csv", "verurteilte_zeitreihe.csv"],
    "quellen_lagebild": ["opfer_lagebild.csv"],
    "quellen_eurostat": ["europa_staatsangehoerigkeit.csv"],
    "quellen_wvs": ["wahrnehmung_zuwanderung.csv"],
    "quellen_anzeigen": ["anzeigequoten.csv", "opferanteile.csv", "anzeigefaktoren.csv"],
    "quellen_polizeikontakt": ["polizeikontakte.csv"],
    "quellen_ba": ["arbeitsmarkt.csv"],
    "quellen_russlanddeutsche": ["aussiedler_zuzug.csv", "ansichten_russland.csv"],
    "quellen_geschichte": ["kaiserreich_auslaender.csv", "kaiserreich_straftaten.csv", "toetungsrate_seit_1873.csv",
                           "straftaten_seit_2007.csv"],
    "quellen_schweiz": ["schweiz_verurteilte.csv"],
    "quellen_usa": ["usa_acs_zellen.csv", "usa_acs_geschlecht.csv"],
}


def erhebe(skript: str, m, will) -> dict:
    """Name → Tabelle; `will(name)` sagt, ob sie gebraucht wird"""
    if skript == "laender":
        return {"laender.csv": m.tabelle()}
    if skript == "quellen_herkunftsland":
        tabellen = {}
        if will("herkunftsland.csv"):  # getrennt: Nur der freie Teil liegt im Repository
            register = tomllib.loads(lizenzen.REGISTER.read_text(encoding="utf-8"))["quelle"]
            frei, unfrei = m.teile(m.erhebe(max(JAHRE)), {q["id"]: q["auszuege"] for q in register})
            tabellen |= {"herkunftsland.csv": frei, "herkunftsland_unfrei.csv": unfrei}
        if will("entfernung.csv"):
            tabellen["entfernung.csv"] = m.entfernungen().merge(m.grenzentfernungen(), on="iso3", validate="1:1")
        if will("muslimanteil.csv"):
            tabellen["muslimanteil.csv"] = m.muslimanteile()
        return tabellen
    if skript == "quellen_destatis":
        alter, merkmale = m.erhebe(JAHRE)
        return {"bevoelkerung_alter.csv": alter, "bevoelkerung_merkmale.csv": merkmale,
                "bevoelkerung_zeitreihe.csv": m.zeitreihe(max(JAHRE))}
    if skript == "quellen_bka":
        einzeln = {"pks_zeitreihe.csv": m.zeitreihe, "tvbz.csv": m.tvbz, "tvbz_bevoelkerung.csv": m.tvbz_bevoelkerung,
                   "tatverdaechtige_nationalitaet.csv": lambda: m.nationalitaeten(JAHRE),
                   "tatverdaechtige_straftaten.csv":
                       lambda: m.nationalitaeten(JAHRE, m.SCHLUESSEL_STRAFTATEN),
                   "opfer_nationalitaet.csv": lambda: m.opfer(JAHRE)}
        return {name: f() for name, f in einzeln.items() if will(name)}
    if skript == "quellen_strafverfolgung":
        einzeln = {"verurteilte.csv": m.erhebe, "verurteilte_zeitreihe.csv": m.zeitreihe}
        return {name: f() for name, f in einzeln.items() if will(name)}
    if skript == "quellen_russlanddeutsche":
        einzeln = {"aussiedler_zuzug.csv": m.zuzug, "ansichten_russland.csv": m.ansichten}
        return {name: f() for name, f in einzeln.items() if will(name)}
    if skript == "quellen_geschichte":
        einzeln = {"kaiserreich_auslaender.csv": m.auslaender_kaiserreich,
                   "kaiserreich_straftaten.csv": m.straftaten_kaiserreich,
                   "toetungsrate_seit_1873.csv": m.toetungsrate, "straftaten_seit_2007.csv": m.straftaten_seit_2007}
        return {name: f() for name, f in einzeln.items() if will(name)}
    if skript == "quellen_wvs":
        if not (datei := m.datei()):  # nur von Hand ladbar; ohne sie entsteht keine neue Tabelle
            print(f"  keine Datei {m.MUSTER} in data/raw; keine neue Tabelle. Download: {m.SEITE}")
            return {}
        return {"wahrnehmung_zuwanderung.csv": m.erhebe(datei)}
    if skript == "quellen_anzeigen":
        return m.erhebe(m.dateien())
    if skript == "quellen_usa":
        for ziel, werte_aus in ((m.ZELLEN, m.werte_aus), (m.ZELLEN_GESCHLECHT, m.werte_aus_geschlecht)):
            if not will(ziel.name):
                continue
            if ziel.exists():
                print(f"  {ziel.name} vorhanden (zum Neuberechnen löschen)")
            else:
                werte_aus()  # lädt 2,1 GB, dauert einige Minuten; schreibt selbst
        return {}
    return {SKRIPTE[skript][0]: m.erhebe(JAHRE) if skript == "quellen_ba" else m.erhebe()}


def main():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    vorgesehen = lizenzen.vorgesehen()
    for skript, namen in SKRIPTE.items():
        if not vorgesehen & set(namen):
            continue
        print(skript)
        for name, daten in erhebe(skript, importlib.import_module(skript), vorgesehen.__contains__).items():
            if name in vorgesehen:
                daten.to_csv(PROCESSED / name, index=False)
                print(f"-> data/processed/{name}: {len(daten)} Zeilen")
            # sonst: im öffentlichen Stand nicht gebraucht
    print("Lizenzregister")
    if probleme := lizenzen.baue():
        sys.exit("\n".join(probleme))


if __name__ == "__main__":
    main()
