"""US Census Bureau: American Community Survey, Mikrodaten (PUMS) 2020–2024.

Je Geburtsland wird gezählt, wie viele Männer von 18 bis 54 Jahren zum
Befragungszeitpunkt in einer Anstalt lebten („institutionalized group
quarters“). In diesem Alter sind das ganz überwiegend Gefängnisse und
Haftanstalten, enthalten sind aber auch Abschiebehaft, Pflegeheime und
psychiatrische Einrichtungen; die Mikrodaten unterscheiden sie nicht.

Die Rohdatei ist 2,1 GB groß und liegt in data/cache (nicht zum Committen).
Daraus entsteht data/processed/usa_acs_zellen.csv: gewichtete Summen je
Geburtsland, Altersgruppe, Bildungsstufe und (nur für in den USA Geborene)
Herkunftsgruppe, samt den 80 Wiederholungsgewichten. Eine zweite Tabelle,
usa_acs_geschlecht.csv, zählt Männer und Frauen je Geburtsland und Altersgruppe.

    python src/analysis/quellen_usa.py      Rohdatei auswerten
"""
import zipfile

import numpy as np
import pandas as pd

from download import hole
from pfade import CACHE, PROCESSED

URL = "https://www2.census.gov/programs-surveys/acs/data/pums/2024/5-Year/csv_pus.zip"
DATEI = "census_acs_pums_2020-2024_personen.zip"
ZELLEN = PROCESSED / "usa_acs_zellen.csv"
ZELLEN_GESCHLECHT = PROCESSED / "usa_acs_geschlecht.csv"   # Männer und Frauen
ZEITRAUM = "2020–2024"

ALTERSGRENZEN = (18, 25, 30, 35, 40, 45, 50, 55)
GEWICHTE = ["PWGTP"] + [f"PWGTP{i}" for i in range(1, 81)]
IN_ANSTALT = 37            # RELSHIPP: institutionalized group quarters
EINGEWANDERT = (4, 5)      # CIT: eingebürgert oder ohne US-Staatsbürgerschaft
IN_USA_GEBOREN = 0         # eigener Code für POBP 1–56 (Bundesstaaten und DC)

# Herkunftsgruppe der in den USA Geborenen (nach HISP und RAC1P des Census);
# Eingewanderte haben 0
EINGEWANDERTE, WEISS, SCHWARZ, HISPANISCH, ANDERE = range(5)
# Bildungsstufe nach SCHL: ab 16 High-School-Abschluss oder Ersatz, ab 21 Bachelor
OHNE_ABSCHLUSS, HIGH_SCHOOL, STUDIUM = 1, 2, 3
SCHUL_GRENZEN = (16, 21)

# Geburtsortcode des Census: (ISO 3166 alpha-3, Name). Nicht enthalten sind
# Sammelkategorien, frühere Staaten und der gemeinsame Code für Tunesien,
# Westsahara und Südsudan (464).
GEBURTSLAND = {
    100: ("ALB", "Albanien"), 102: ("AUT", "Österreich"), 103: ("BEL", "Belgien"), 104: ("BGR", "Bulgarien"),
    106: ("DNK", "Dänemark"), 108: ("FIN", "Finnland"), 109: ("FRA", "Frankreich"), 110: ("DEU", "Deutschland"),
    116: ("GRC", "Griechenland"), 117: ("HUN", "Ungarn"), 118: ("ISL", "Island"), 119: ("IRL", "Irland"),
    120: ("ITA", "Italien"), 126: ("NLD", "Niederlande"), 127: ("NOR", "Norwegen"), 128: ("POL", "Polen"),
    129: ("PRT", "Portugal"), 130: ("PRT", "Portugal"), 132: ("ROU", "Rumänien"), 134: ("ESP", "Spanien"),
    136: ("SWE", "Schweden"), 137: ("CHE", "Schweiz"),
    138: ("GBR", "Großbritannien/Nordirland"), 139: ("GBR", "Großbritannien/Nordirland"),
    140: ("GBR", "Großbritannien/Nordirland"), 142: ("GBR", "Großbritannien/Nordirland"),
    148: ("CZE", "Tschechische Republik"), 149: ("SVK", "Slowakei"), 150: ("BIH", "Bosnien und Herzegowina"),
    151: ("HRV", "Kroatien"), 152: ("MKD", "Nordmazedonien"), 154: ("SRB", "Serbien"), 156: ("LVA", "Lettland"),
    157: ("LTU", "Litauen"), 158: ("ARM", "Armenien"), 159: ("AZE", "Aserbaidschan"), 160: ("BLR", "Belarus"),
    161: ("GEO", "Georgien"), 162: ("MDA", "Moldau"), 163: ("RUS", "Russische Föderation"),
    164: ("UKR", "Ukraine"), 167: ("XKX", "Kosovo"), 168: ("MNE", "Montenegro"),
    200: ("AFG", "Afghanistan"), 202: ("BGD", "Bangladesch"), 203: ("BTN", "Bhutan"), 205: ("MMR", "Myanmar"),
    206: ("KHM", "Kambodscha"), 207: ("CHN", "China"), 209: ("HKG", "Hongkong"), 210: ("IND", "Indien"),
    211: ("IDN", "Indonesien"), 212: ("IRN", "Iran"), 213: ("IRQ", "Irak"), 214: ("ISR", "Israel"),
    215: ("JPN", "Japan"), 216: ("JOR", "Jordanien"), 217: ("KOR", "Korea, Republik"),
    218: ("KAZ", "Kasachstan"), 219: ("KGZ", "Kirgisistan"), 222: ("KWT", "Kuwait"), 223: ("LAO", "Laos"),
    224: ("LBN", "Libanon"), 226: ("MYS", "Malaysia"), 228: ("MNG", "Mongolei"), 229: ("NPL", "Nepal"),
    231: ("PAK", "Pakistan"), 233: ("PHL", "Philippinen"), 235: ("SAU", "Saudi-Arabien"),
    236: ("SGP", "Singapur"), 238: ("LKA", "Sri Lanka"), 239: ("SYR", "Syrien"), 240: ("TWN", "Taiwan"),
    242: ("THA", "Thailand"), 243: ("TUR", "Türkei"), 245: ("ARE", "Vereinigte Arabische Emirate"),
    246: ("UZB", "Usbekistan"), 247: ("VNM", "Vietnam"), 248: ("YEM", "Jemen"),
    300: ("BMU", "Bermuda"), 301: ("CAN", "Kanada"), 303: ("MEX", "Mexiko"), 310: ("BLZ", "Belize"),
    311: ("CRI", "Costa Rica"), 312: ("SLV", "El Salvador"), 313: ("GTM", "Guatemala"),
    314: ("HND", "Honduras"), 315: ("NIC", "Nicaragua"), 316: ("PAN", "Panama"),
    321: ("ATG", "Antigua und Barbuda"), 323: ("BHS", "Bahamas"), 324: ("BRB", "Barbados"),
    327: ("CUB", "Kuba"), 328: ("DMA", "Dominica"), 329: ("DOM", "Dominikanische Republik"),
    330: ("GRD", "Grenada"), 332: ("HTI", "Haiti"), 333: ("JAM", "Jamaika"), 338: ("KNA", "St. Kitts und Nevis"),
    339: ("LCA", "St. Lucia"), 340: ("VCT", "St. Vincent und die Grenadinen"),
    341: ("TTO", "Trinidad und Tobago"), 360: ("ARG", "Argentinien"), 361: ("BOL", "Bolivien"),
    362: ("BRA", "Brasilien"), 363: ("CHL", "Chile"), 364: ("COL", "Kolumbien"), 365: ("ECU", "Ecuador"),
    368: ("GUY", "Guyana"), 369: ("PRY", "Paraguay"), 370: ("PER", "Peru"), 372: ("URY", "Uruguay"),
    373: ("VEN", "Venezuela"),
    400: ("DZA", "Algerien"), 407: ("CMR", "Kamerun"), 408: ("CPV", "Kap Verde"), 412: ("COG", "Kongo, Republik"),
    414: ("EGY", "Ägypten"), 416: ("ETH", "Äthiopien"), 417: ("ERI", "Eritrea"), 420: ("GMB", "Gambia"),
    421: ("GHA", "Ghana"), 423: ("GIN", "Guinea"), 425: ("CIV", "Cote d'Ivoire"), 427: ("KEN", "Kenia"),
    429: ("LBR", "Liberia"), 430: ("LBY", "Libyen"), 436: ("MAR", "Marokko"), 440: ("NGA", "Nigeria"),
    442: ("RWA", "Ruanda"), 444: ("SEN", "Senegal"), 447: ("SLE", "Sierra Leone"), 448: ("SOM", "Somalia"),
    449: ("ZAF", "Südafrika"), 451: ("SDN", "Sudan"), 453: ("TZA", "Tansania"), 454: ("TGO", "Togo"),
    457: ("UGA", "Uganda"), 459: ("COD", "Kongo, Demokratische Republik"), 460: ("ZMB", "Sambia"),
    461: ("ZWE", "Simbabwe"),
    501: ("AUS", "Australien"), 508: ("FJI", "Fidschi"), 511: ("MHL", "Marshallinseln"),
    512: ("FSM", "Mikronesien"), 515: ("NZL", "Neuseeland"), 523: ("TON", "Tonga"), 527: ("WSM", "Samoa"),
}


def _summen(teil: pd.DataFrame) -> pd.DataFrame:
    teil = teil[(teil.SEX == 1) & teil.AGEP.between(ALTERSGRENZEN[0], ALTERSGRENZEN[-1] - 1)]
    in_usa = teil.POBP.between(1, 56)
    teil = teil[in_usa | teil.CIT.isin(EINGEWANDERT)]
    if teil.SCHL.isna().any():
        raise ValueError("Bildungsangabe fehlt bei Erwachsenen")
    teil = teil.assign(
        geburtsort=teil.POBP.where(~teil.POBP.between(1, 56), IN_USA_GEBOREN),
        alter_ab=np.array(ALTERSGRENZEN)[np.searchsorted(ALTERSGRENZEN, teil.AGEP, side="right") - 1],
        anstalt=(teil.RELSHIPP == IN_ANSTALT).astype(int),
        geburtsort_ergaenzt=teil.FPOBP,
        bildung=OHNE_ABSCHLUSS + np.searchsorted(SCHUL_GRENZEN, teil.SCHL, side="right"),
        herkunftsgruppe=np.select(
            [~teil.POBP.between(1, 56), teil.HISP > 1, teil.RAC1P == 1, teil.RAC1P == 2],
            [EINGEWANDERTE, HISPANISCH, WEISS, SCHWARZ], ANDERE),
        befragte=1)
    schluessel = ["geburtsort", "alter_ab", "anstalt", "geburtsort_ergaenzt", "bildung", "herkunftsgruppe"]
    return teil.groupby(schluessel)[["befragte", *GEWICHTE]].sum()


def _summen_geschlecht(teil: pd.DataFrame) -> pd.DataFrame:
    teil = teil[teil.AGEP.between(ALTERSGRENZEN[0], ALTERSGRENZEN[-1] - 1)]
    in_usa = teil.POBP.between(1, 56)
    teil = teil[in_usa | teil.CIT.isin(EINGEWANDERT)]
    teil = teil.assign(
        geburtsort=teil.POBP.where(~teil.POBP.between(1, 56), IN_USA_GEBOREN),
        alter_ab=np.array(ALTERSGRENZEN)[np.searchsorted(ALTERSGRENZEN, teil.AGEP, side="right") - 1],
        geschlecht=teil.SEX.map({1: "maennlich", 2: "weiblich"}),
        anstalt=(teil.RELSHIPP == IN_ANSTALT).astype(int), befragte=1)
    return teil.groupby(["geburtsort", "alter_ab", "geschlecht", "anstalt"])[["befragte", *GEWICHTE]].sum()


def werte_aus() -> pd.DataFrame:
    return _werte_aus(["SEX", "AGEP", "POBP", "CIT", "RELSHIPP", "FPOBP", "SCHL", "HISP", "RAC1P", *GEWICHTE],
                      _summen, ZELLEN)


def werte_aus_geschlecht() -> pd.DataFrame:
    return _werte_aus(["SEX", "AGEP", "POBP", "CIT", "RELSHIPP", *GEWICHTE], _summen_geschlecht, ZELLEN_GESCHLECHT)


def _werte_aus(spalten, summen, ziel) -> pd.DataFrame:
    pfad = hole(URL, DATEI, ordner=CACHE)
    teile = []
    with zipfile.ZipFile(pfad) as archiv:
        for name in sorted(n for n in archiv.namelist() if n.endswith(".csv")):
            print(f"  werte {name} aus …", flush=True)
            with archiv.open(name) as datei:
                # SCHL ist bei Kleinkindern leer und darf deshalb nicht ganzzahlig gelesen werden
                typen = {name: "float32" if name == "SCHL" else "int32" for name in spalten}
                for teil in pd.read_csv(datei, usecols=spalten, dtype=typen, chunksize=400_000):
                    teile.append(summen(teil))
    zellen = pd.concat(teile)
    zellen = zellen.groupby(level=list(range(zellen.index.nlevels))).sum().reset_index()
    PROCESSED.mkdir(parents=True, exist_ok=True)
    zellen.to_csv(ziel, index=False)
    print(f"-> data/processed/{ziel.name}: {len(zellen)} Zeilen")
    return zellen


def anstaltsquoten(zellen: pd.DataFrame, gruppe: pd.Series, ohne_ergaenzte=False,
                   vergleich=None, gleich=("alter_ab",)) -> pd.DataFrame:
    """Anteil in Anstalten je Gruppe im Verhältnis zu in den USA Geborenen.

    gruppe: Geburtsortcode -> Gruppenname; nicht aufgeführte Codes entfallen.
    faktor = beobachtete Zahl in Anstalten / Zahl, die zu erwarten wäre, wenn in
    jeder Altersgruppe der Anteil der in den USA Geborenen gälte (indirekte
    Altersstandardisierung). Unsicherheit aus den 80 Wiederholungsgewichten:
    Varianz = 4/80 × Summe der quadrierten Abweichungen.
    ohne_ergaenzte: Personen weglassen, deren Geburtsort das Census Bureau
    geschätzt hat (statt erfragt).
    vergleich: Herkunftsgruppe(n) der in den USA Geborenen als Maßstab, z. B.
    (WEISS,); ohne Angabe alle in den USA Geborenen.
    gleich: Merkmale, in denen die Vergleichsgruppe übereinstimmen soll, etwa
    ("alter_ab", "bildung").
    """
    gleich = list(gleich)

    def je_alter(z, schluessel):
        gesamt = z.groupby(schluessel)[GEWICHTE].sum()
        drin = z[z.anstalt == 1].groupby(schluessel)[GEWICHTE].sum()
        return gesamt, drin.reindex(gesamt.index, fill_value=0)

    if ohne_ergaenzte:
        zellen = zellen[zellen.geburtsort_ergaenzt == 0]
    usa = zellen[zellen.geburtsort == IN_USA_GEBOREN]
    if vergleich is not None:
        usa = usa[usa.herkunftsgruppe.isin(vergleich)]
    usa_gesamt, usa_drin = je_alter(usa, gleich)
    usa_quote = usa_drin / usa_gesamt

    z = zellen.assign(gruppe=zellen.geburtsort.map(gruppe)).dropna(subset=["gruppe"])
    gesamt, drin = je_alter(z, ["gruppe", *gleich])
    ziel = gesamt.index.droplevel("gruppe")
    quoten = usa_quote.reindex(ziel)
    if quoten.PWGTP.isna().any():
        raise ValueError("Vergleichsgruppe deckt nicht alle Merkmalskombinationen ab")
    erwartet = gesamt * quoten.to_numpy()
    erwartet = erwartet.groupby(level="gruppe").sum()
    beobachtet = drin.groupby(level="gruppe").sum()
    faktor = beobachtet / erwartet
    fehler = np.sqrt(4 / 80 * faktor[GEWICHTE[1:]].sub(faktor.PWGTP, axis=0).pow(2).sum(axis=1))
    n = z.groupby(["gruppe", "anstalt"]).befragte.sum().unstack(fill_value=0).reindex(columns=[0, 1], fill_value=0)
    return pd.DataFrame({
        "befragte": n.sum(axis=1), "befragte_in_anstalten": n[1],
        "maenner": gesamt.PWGTP.groupby(level="gruppe").sum(),
        "quote_prozent": 100 * beobachtet.PWGTP / gesamt.PWGTP.groupby(level="gruppe").sum(),
        "faktor": faktor.PWGTP,
        "faktor_von": (faktor.PWGTP - 1.96 * fehler).clip(lower=0),
        "faktor_bis": faktor.PWGTP + 1.96 * fehler,
    })


if __name__ == "__main__":
    werte_aus()
    werte_aus_geschlecht()
