"""Stammdaten der Länder: Schlüssel, ISO-Code, Kontinent und Gruppen.

Der Schlüssel ist der amtliche Staatsangehörigkeitsschlüssel (identisch in
BKA-Tabelle T62 und Ausländerzentralregister). Seine erste Ziffer bestimmt den
Kontinent; so zählen z. B. Türkei und Russland zu Europa, Georgien,
Armenien, Aserbaidschan und Kasachstan zu Asien.
"""
import re
import unicodedata

import pandas as pd

# Land (Schreibweise der PKS-Dateien): (Schlüssel, ISO 3166 alpha-3)
LAENDER = {
    "Afghanistan": ("423", "AFG"), "Albanien": ("121", "ALB"),
    "Algerien": ("221", "DZA"), "Argentinien": ("323", "ARG"),
    "Armenien": ("422", "ARM"), "Aserbaidschan": ("425", "AZE"),
    "Australien": ("523", "AUS"), "Bangladesch": ("460", "BGD"),
    "Belarus": ("169", "BLR"), "Belgien": ("124", "BEL"),
    "Bosnien und Herzegowina": ("122", "BIH"), "Brasilien": ("327", "BRA"),
    "Bulgarien": ("125", "BGR"), "Chile": ("332", "CHL"),
    "China": ("479", "CHN"), "Cote d'Ivoire": ("231", "CIV"),
    "Deutschland": ("000", "DEU"), "Dänemark": ("126", "DNK"),
    "Eritrea": ("224", "ERI"), "Finnland": ("128", "FIN"),
    "Frankreich": ("129", "FRA"), "Gambia": ("237", "GMB"),
    "Georgien": ("430", "GEO"), "Ghana": ("238", "GHA"),
    "Griechenland": ("134", "GRC"), "Großbritannien/Nordirland": ("168", "GBR"),
    "Guinea": ("261", "GIN"), "Indien": ("436", "IND"),
    "Indonesien": ("437", "IDN"), "Irak": ("438", "IRQ"),
    "Iran": ("439", "IRN"), "Irland": ("135", "IRL"),
    "Israel": ("441", "ISR"), "Italien": ("137", "ITA"),
    "Japan": ("442", "JPN"), "Jemen": ("421", "YEM"),
    "Jordanien": ("445", "JOR"), "Kamerun": ("262", "CMR"),
    "Kanada": ("348", "CAN"), "Kasachstan": ("444", "KAZ"),
    "Kenia": ("243", "KEN"), "Kirgisistan": ("450", "KGZ"),
    "Kolumbien": ("349", "COL"), "Kongo, Demokratische Republik": ("246", "COD"),
    "Korea, Republik": ("467", "KOR"), "Kosovo": ("150", "XKX"),
    "Kroatien": ("130", "HRV"), "Lettland": ("139", "LVA"),
    "Libanon": ("451", "LBN"), "Libyen": ("248", "LBY"),
    "Litauen": ("142", "LTU"), "Luxemburg": ("143", "LUX"),
    "Marokko": ("252", "MAR"), "Mexiko": ("353", "MEX"),
    "Moldau": ("146", "MDA"), "Montenegro": ("140", "MNE"),
    "Nepal": ("458", "NPL"), "Niederlande": ("148", "NLD"),
    "Nigeria": ("232", "NGA"), "Nordmazedonien": ("144", "MKD"),
    "Pakistan": ("461", "PAK"), "Peru": ("361", "PER"),
    "Philippinen": ("462", "PHL"), "Polen": ("152", "POL"),
    "Portugal": ("153", "PRT"), "Rumänien": ("154", "ROU"),
    "Russische Föderation": ("160", "RUS"), "Schweden": ("157", "SWE"),
    "Schweiz": ("158", "CHE"), "Serbien": ("170", "SRB"),
    "Slowakei": ("155", "SVK"), "Slowenien": ("131", "SVN"),
    "Somalia": ("273", "SOM"), "Spanien": ("161", "ESP"),
    "Sri Lanka": ("431", "LKA"), "Sudan": ("277", "SDN"),
    "Syrien": ("475", "SYR"), "Tadschikistan": ("470", "TJK"),
    "Taiwan": ("465", "TWN"), "Thailand": ("476", "THA"),
    "Togo": ("283", "TGO"), "Tschechische Republik": ("164", "CZE"),
    "Tunesien": ("285", "TUN"), "Türkei": ("163", "TUR"),
    "USA": ("368", "USA"), "Ukraine": ("166", "UKR"),
    "Ungarn": ("165", "HUN"), "Usbekistan": ("477", "UZB"),
    "Venezuela": ("367", "VEN"), "Vietnam": ("432", "VNM"),
    "Ägypten": ("287", "EGY"), "Äthiopien": ("225", "ETH"),
    "Österreich": ("151", "AUT"),
}
AGGREGATE = ("Deutschland", "Ausländer")

KONTINENTE = {"0": "Europa", "1": "Europa", "2": "Afrika", "3": "Amerika",
              "4": "Asien", "5": "Ozeanien"}
# Weltregionen für Tabellen mit allen Staatsangehörigkeiten (T62). Die Staaten aus LAENDER haben ihren
# Kontinent in laender.csv (Kaukasus und Zentralasien: Asien); hier stehen die übrigen. Die Türkei zählt
# auf Entscheidung des Nutzers nicht zu Europa, sondern zum Nahen Osten
NAHER_OSTEN = ("Türkei", "Syrien", "Irak", "Iran", "Libanon", "Jordanien", "Israel", "Jemen", "Bahrain", "Katar", "Kuwait",
               "Oman", "Vereinigte Arabische Emirate", "Saudi-Arabien")
NORDAFRIKA = ("Marokko", "Algerien", "Tunesien", "Libyen", "Ägypten")
WEITERE_EU = ("Estland", "Malta", "Zypern")  # EU-Staaten, die in LAENDER fehlen
WEITERE_REGIONEN = {
    "Europa": (*WEITERE_EU, "Andorra", "Island", "Liechtenstein", "Monaco", "Norwegen", "San Marino"),
    "Afrika südlich der Sahara": ("Angola", "Lesotho", "Botsuana", "Benin", "Dschibuti", "Simbabwe", "Gabun", "Mauretanien", "Kap Verde",
               "Komoren", "Kongo, Republik", "Liberia", "Madagaskar", "Mali", "Mauritius", "Mosambik", "Niger", "Malawi",
               "Sambia", "Burkina Faso", "Guinea-Bissau", "Südafrika", "Ruanda", "Namibia", "Sao Tome und Principe",
               "Senegal", "Seychellen", "Sierra Leone", "Äquatorialguinea", "Südsudan", "Swasiland", "Tansania", "Tschad",
               "Uganda", "Zentralafrikanische Republik", "Burundi"),
    "Übriges Asien": ("Bhutan", "Myanmar", "Korea, Volksrepublik", "Kambodscha", "Laos", "Malediven", "Mongolei",
                      "Turkmenistan", "Singapur", "Malaysia", "Timor-Leste"),
    # Amerika, Ozeanien, ohne bekannte Staatsangehörigkeit
    "Übrige": ("Antigua und Barbuda", "Barbados", "Bahamas", "Bolivien", "Guyana", "Belize", "Dominica", "Costa Rica",
               "Dominikanische Republik", "Ecuador", "El Salvador", "Grenada", "Guatemala", "Haiti", "Honduras", "Kuba",
               "Nicaragua", "Jamaika", "Panama", "Paraguay", "Suriname", "Uruguay", "St. Lucia", "St. Vincent",
               "St. Kitts und Nevis", "Trinidad und Tobago", "Salomonen", "Fidschi", "Kiribati", "Neuseeland",
               "Papua-Neuguinea", "Tonga", "Samoa", "Mikronesien", "Staatenlos", "Ungeklärt", "Ohne Angabe"),
}


def region(land: str, bekannte) -> str:
    """Weltregion eines Staats; `bekannte`: laender.csv mit dem Land als Index. Unbekannte Namen: KeyError"""
    if land in NAHER_OSTEN + NORDAFRIKA:
        return "Naher Osten und Nordafrika"
    if land in bekannte.index:
        return {"Europa": "Europa", "Asien": "Übriges Asien", "Afrika": "Afrika südlich der Sahara",
                "Amerika": "Übrige", "Ozeanien": "Übrige"}[bekannte.kontinent[land]]
    return {x: name for name, liste in WEITERE_REGIONEN.items() for x in liste}[land]


# EU-Mitglieder 2023–2025 (unverändert in diesem Zeitraum)
EU = set("AUT BEL BGR HRV CYP CZE DNK EST FIN FRA DEU GRC HUN IRL ITA LVA LTU "
         "LUX MLT NLD POL PRT ROU SVK SVN ESP SWE".split())
# Gruppen nach Abgrenzung der Bundesagentur für Arbeit
ASYLHERKUNFT = set("AFG ERI IRQ IRN NGA PAK SOM SYR".split())
WESTBALKAN = set("ALB BIH XKX MNE MKD SRB".split())

# abweichende Schreibweisen in anderen Quellen
ALIASE = {
    "Ausländer": ["Ausländer insgesamt"],
    "Deutschland": ["Deutsche", "dav.: Deutsche"],
    "Cote d'Ivoire": ["Côte d’Ivoire", "Cote d´Ivoire"],
    "Großbritannien/Nordirland": ["Vereinigtes Königreich", "Großbritannien und Nordirland"],
    "Iran": ["Islamische Republik Iran"],
    "Kongo, Demokratische Republik": ["Demokratische Republik Kongo", "Kongo, Dem. Republik"],
    "Korea, Republik": ["Republik Korea"],
    "Moldau": ["Republik Moldau"],
    "Niederlande": ["Königreich der Niederlande"],
    "Syrien": ["Arabische Republik Syrien"],
    "Tschechische Republik": ["Tschechien"],
    "USA": ["Vereinigte Staaten", "Vereinigte Staaten (USA)"],
    "Venezuela": ["Bolivarische Republik Venezuela"],
}


def normalisiere(name) -> str:
    """Vereinheitlicht Namen (Umlaute, Akzente, Satzzeichen, Unterstriche)."""
    s = str(name).lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        s = s.replace(alt, neu)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z]", "", s)


def namensindex() -> dict:
    """normalisierter Fremdname -> Land in PKS-Schreibweise"""
    index = {}
    for land in [*LAENDER, "Ausländer"]:
        for name in [land, *ALIASE.get(land, [])]:
            index[normalisiere(name)] = land
    return index


def tabelle() -> pd.DataFrame:
    zeilen = [
        {"land": land, "schluessel": s, "iso3": iso, "kontinent": KONTINENTE[s[0]],
         "eu": iso in EU, "asylherkunftsland": iso in ASYLHERKUNFT,
         "westbalkan": iso in WESTBALKAN}
        for land, (s, iso) in LAENDER.items()
    ]
    return pd.DataFrame(zeilen)
