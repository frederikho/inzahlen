"""Quellenangaben auf den Grafiken, an einer Stelle und je Sprache.

Was genannt werden muss, steht in data/lizenzen.toml (namensnennung,
bedingungen). „Eigene Berechnungen“ hängt stil.Grafik an.
"""
from .stil import t

LIZENZ_PKS = "dl-de/by-2-0, www.govdata.de/dl-de/by-2-0"
VERSION_PKS = "V1.0"  # Tabellenkopf aller verwendeten Tabellen; geprüft in tests/test_quellen.py
FORTSCHREIBUNG = "Bevölkerungsfortschreibung auf Basis Zensus 2022"


def pks(jahre, tabellen: str, ohne_lizenz=False) -> str:
    """Pflichtangabe des BKA: PKS Bundeskriminalamt, Berichtsjahr, Version"""
    mehrere = "–" in str(jahre)
    angabe = t(f"PKS Bundeskriminalamt, {'Berichtsjahre' if mehrere else 'Berichtsjahr'} {jahre}, {VERSION_PKS}, "
               f"{tabellen}",
               f"PKS Bundeskriminalamt (police crime statistics), reporting year{'s' if mehrere else ''} {jahre}, "
               f"{VERSION_PKS}, {tabellen}")
    return angabe if ohne_lizenz else f"{angabe} ({LIZENZ_PKS})"


def bundestag(nummer: str) -> str:
    """Belastungszahlen je Staatsbürgerschaft aus einer Antwort der Bundesregierung (nur Wohnsitz in Deutschland)"""
    return t(f"Raten: Bundesregierung, Bundestagsdrucksache {nummer}",
             f"Rates: German Federal Government, Bundestag printed paper (Bundestagsdrucksache) {nummer}")


def destatis(*berichte: str) -> str:
    return t("Statistisches Bundesamt (Destatis), ",
             "Federal Statistical Office of Germany (Destatis), ") + t(" und ", " and ").join(berichte)


def _berichtsjahr(jahr) -> str:
    return (t("Berichtsjahre", "reporting years") if "–" in str(jahr) else t("Berichtsjahr", "reporting year")) + f" {jahr}"


def fortschreibung(jahr) -> str:
    return f"{FORTSCHREIBUNG}, {_berichtsjahr(jahr)}"


def register(jahr) -> str:
    return f"Ausländische Bevölkerung (Ausländerzentralregister), {_berichtsjahr(jahr)}"


def bevoelkerung_je_staat(jahr: int) -> str:
    """Ausländer nach dem Register, Deutsche nach der Fortschreibung"""
    return destatis(register(jahr), fortschreibung(jahr))


def entgelte(jahr: int) -> str:
    return (f"Statistik der Bundesagentur für Arbeit, Entgelte Dezember {jahr} (statistik.arbeitsagentur.de)")


LAGEBILD = ("Bundeskriminalamt, Lagebild „Geschlechtsspezifisch gegen Frauen gerichtete Straftaten 2025“, S. 23, "
            "32 und 60")
# Hinweis für die Website bei allen Grafiken mit dieser Deliktgruppe
LEBEN = ("„Straftaten gegen das Leben“ umfasst Mord, Totschlag, Tötung auf Verlangen, fahrlässige Tötung (ohne "
         "Verkehrsunfälle) und strafbaren Schwangerschaftsabbruch. Die meisten Tatverdächtigen entfallen auf "
         "Mord und Totschlag.")
