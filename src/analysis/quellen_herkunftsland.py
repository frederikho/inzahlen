"""Kennzahlen zu den Herkunftsländern.

Weltbank: offizielle Data360-Schnittstelle (data360api.worldbank.org).
Our World in Data: HDI, Bildung, Medianalter, Rechtsstaatlichkeit und der
Muslimanteil (Pew Research Center 2025, Werte für 2010 und 2020).
Entfernung, auf zwei Arten:
  entfernung_km         Luftlinie von Berlin zur Hauptstadt (Koordinaten laut
                        Länderliste der Weltbank)
  grenzentfernung_km    kürzeste Luftlinie von der deutschen Grenze oder Küste
                        zum Staatsgebiet; Nachbarstaaten 0 (Natural Earth 1:10 Mio.)
"""
import json

import numpy as np
import pandas as pd

from download import hole
from laender import LAENDER

DATA360 = ("https://data360api.worldbank.org/data360/data?DATABASE_ID=WB_WDI"
           "&INDICATOR=WB_WDI_{code}&REF_AREA={laender}&skip={skip}")
OWID = "https://ourworldindata.org/grapher/{pfad}"

WELTBANK = {
    "bne_pro_kopf_kkp": "NY_GNP_PCAP_PP_CD",     # intern. $, Maß für Durchschnittseinkommen
    "bip_pro_kopf_kkp": "NY_GDP_PCAP_PP_CD",
    "toetungsrate": "VC_IHR_PSRC_P5",            # vorsätzliche Tötungen je 100.000
    "gini": "SI_POV_GINI",
    "lebenserwartung": "SP_DYN_LE00_IN",
    "kriegstote": "VC_BTL_DETH",                 # Gefechtstote (UCDP)
    "einwohner": "SP_POP_TOTL",
}
OWID_REIHEN = {
    "hdi": "human-development-index.csv",
    "bildungsjahre": "mean-years-of-schooling-long-run.csv",
    "median_alter": "median-age.csv",
    "rechtsstaat_index": "rule-of-law-index.csv",
    "muslim_anteil_prozent": "religious-composition.csv?religion=muslims&csvType=full",
}
# nur für die Tabelle muslimanteil.csv, nicht in herkunftsland.csv
CHRISTENANTEIL = "religious-composition.csv?religion=christians&csvType=full"
OWID_CODES = {"OWID_KOS": "XKX"}
LAENDERLISTE = "https://api.worldbank.org/v2/country?format=json&per_page=400"
# fehlt in der Länderliste der Weltbank
HAUPTSTAEDTE_ERGAENZT = {"TWN": ("Taipei", 25.04, 121.56)}
ERDRADIUS_KM = 6371
GRENZEN = ("https://raw.githubusercontent.com/nvkelso/natural-earth-vector/v5.1.2/"
           "geojson/ne_10m_admin_0_countries.geojson")
# Kürzel bei Natural Earth, die von ISO abweichen; Somaliland zählt zu Somalia
GRENZ_CODES = {"KOS": "XKX", "SOL": "SOM"}
MAX_KANTE_KM = 5  # längere Grenzabschnitte werden mit Zwischenpunkten versehen
ISO = sorted(iso for _, iso in LAENDER.values())


def _weltbank(name, code):
    werte, skip = [], 0
    while True:
        url = DATA360.format(code=code, laender=",".join(ISO), skip=skip)
        antwort = json.loads(hole(url, f"weltbank_{name}_{skip}.json").read_text())
        werte += antwort["value"]
        skip += len(antwort["value"])
        if not antwort["value"] or skip >= antwort["count"]:
            break
    return pd.DataFrame({
        "iso3": [w["REF_AREA"] for w in werte],
        "indikator": name,
        "jahr": [int(w["TIME_PERIOD"]) for w in werte],
        "wert": pd.to_numeric([w["OBS_VALUE"] for w in werte], errors="coerce"),
        "quelle": f"Weltbank WDI {code.replace('_', '.')}",
    })


def _owid(name, pfad):
    raw = pd.read_csv(hole(OWID.format(pfad=pfad), f"owid_{name}.csv"))
    return pd.DataFrame({
        "iso3": raw.Code.replace(OWID_CODES), "indikator": name,
        "jahr": raw.Year, "wert": raw.iloc[:, 3],
        "quelle": "Pew Research Center 2025 via Our World in Data"
        if name.startswith(("muslim", "christ")) else "Our World in Data",
    })


def entfernungen() -> pd.DataFrame:
    """Großkreisentfernung Berlin – Hauptstadt je Staat in Kilometern"""
    liste = json.loads(hole(LAENDERLISTE, "weltbank_laenderliste.json").read_text())[1]
    orte = {x["id"]: (x["capitalCity"], float(x["latitude"]), float(x["longitude"]))
            for x in liste if x["latitude"]}
    orte.update(HAUPTSTAEDTE_ERGAENZT)
    daten = pd.DataFrame([(iso, *orte[iso]) for iso in ISO],
                         columns=["iso3", "hauptstadt", "breite", "laenge"])
    breite, laenge = np.radians(daten.breite), np.radians(daten.laenge)
    b0, l0 = np.radians(orte["DEU"][1:])
    h = (np.sin((breite - b0) / 2) ** 2
         + np.cos(b0) * np.cos(breite) * np.sin((laenge - l0) / 2) ** 2)
    daten["entfernung_km"] = (2 * ERDRADIUS_KM * np.arcsin(np.sqrt(h))).round()
    return daten


def _vektoren(grad):
    """Länge/Breite in Grad -> Einheitsvektoren"""
    laenge, breite = np.radians(grad).T
    return np.column_stack([np.cos(breite) * np.cos(laenge), np.cos(breite) * np.sin(laenge),
                            np.sin(breite)])


def _randpunkte(geometrie):
    """Punkte entlang aller Außen- und Innenränder, dicht genug für Abstandsmessungen"""
    flaechen = geometrie["coordinates"]
    if geometrie["type"] == "Polygon":
        flaechen = [flaechen]
    teile = []
    for ring in (ring for flaeche in flaechen for ring in flaeche):
        v = _vektoren(np.array(ring)[:, :2])
        teile.append(v)
        kante = ERDRADIUS_KM * np.linalg.norm(np.diff(v, axis=0), axis=1)
        for i in np.flatnonzero(kante > MAX_KANTE_KM):
            t = np.linspace(0, 1, int(kante[i] // MAX_KANTE_KM) + 2)[1:-1, None]
            zwischen = (1 - t) * v[i] + t * v[i + 1]
            teile.append(zwischen / np.linalg.norm(zwischen, axis=1, keepdims=True))
    return np.concatenate(teile)


def grenzentfernungen() -> pd.DataFrame:
    """kürzeste Entfernung zwischen Deutschland und jedem Staat in Kilometern"""
    karte = json.loads(hole(GRENZEN, "naturalearth_laender_10m.geojson").read_text(encoding="utf-8"))
    punkte = {}
    for f in karte["features"]:
        code = f["properties"]["ADM0_A3"]
        code = GRENZ_CODES.get(code, code)
        if code in ISO:
            punkte.setdefault(code, []).append(_randpunkte(f["geometry"]))
    if fehlt := set(ISO) - set(punkte):
        raise ValueError(f"Natural Earth: Staaten fehlen: {sorted(fehlt)}")
    deutschland = np.concatenate(punkte["DEU"])
    zeilen = []
    for iso in ISO:
        anderes = np.concatenate(punkte[iso])
        # größtes Skalarprodukt = kleinster Winkel; blockweise wegen des Speichers
        naechstes = max((anderes[i:i + 2000] @ deutschland.T).max()
                        for i in range(0, len(anderes), 2000))
        sehne = np.sqrt(max(0.0, 2 - 2 * naechstes))
        km = 2 * ERDRADIUS_KM * np.arcsin(sehne / 2)
        zeilen.append((iso, 0.0 if km < 1 else round(km)))
    return pd.DataFrame(zeilen, columns=["iso3", "grenzentfernung_km"])


def muslimanteile(jahr: int = 2020) -> pd.DataFrame:
    """Muslim- und Christenanteil aller Staaten (auch derer, die in den PKS-Dateien fehlen)"""
    def anteil(name, pfad):
        daten = _owid(name, pfad)
        daten = daten[(daten.jahr == jahr) & daten.iso3.notna() & daten.wert.notna()]
        return daten[["iso3", "wert", "jahr"]].rename(columns={"wert": name})
    muslime = anteil("muslim_anteil_prozent", OWID_REIHEN["muslim_anteil_prozent"])
    christen = anteil("christ_anteil_prozent", CHRISTENANTEIL).drop(columns="jahr")
    return muslime.merge(christen, on="iso3", how="left", validate="1:1")


# Quelle im Lizenzregister je Kennzahl; neue Kennzahlen müssen hier stehen
REGISTER_JE_KENNZAHL = {
    "bip_pro_kopf_kkp": "weltbank", "bne_pro_kopf_kkp": "weltbank", "gini": "weltbank",
    "lebenserwartung": "weltbank", "einwohner": "weltbank", "kriegstote": "weltbank",
    "toetungsrate": "unodc", "hdi": "undp_hdi", "rechtsstaat_index": "vdem_rechtsstaat",
    "median_alter": "un_medianalter", "bildungsjahre": "barro_lee",
    "muslim_anteil_prozent": "pew_religion",
}


def teile(daten, stand: dict):
    """(weitergebbare Zeilen, übrige) nach dem Stand der Auszüge je Quelle"""
    frei = daten.indikator.map(lambda k: stand[REGISTER_JE_KENNZAHL[k]] in ("ja", "entfaellt")).astype(bool)
    return daten[frei], daten[~frei]


def erhebe(bis_jahr: int):
    teile = [_weltbank(n, c) for n, c in WELTBANK.items()]
    teile += [_owid(n, p) for n, p in OWID_REIHEN.items()]
    daten = pd.concat(teile, ignore_index=True).dropna(subset=["wert", "iso3"])
    daten = daten[daten.iso3.isin(ISO) & daten.jahr.between(2000, bis_jahr)]
    return daten.sort_values(["indikator", "iso3", "jahr"], ignore_index=True)
