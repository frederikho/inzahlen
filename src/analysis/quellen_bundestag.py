"""Deutscher Bundestag: Tatverdächtigenbelastungszahlen einzelner Staatsbürgerschaften.

Antworten der Bundesregierung auf Kleine Anfragen. Gezählt sind nur Tatverdächtige mit
Wohnsitz in Deutschland, geteilt durch die Einwohner ab 8 Jahren (Bevölkerungsfortschreibung
auf Basis des Zensus 2022, Ende des Vorjahres). Die PKS-Tabelle T62 trennt nicht nach
Wohnsitz; Raten je Staat aus T62 sind deshalb je nach Staat zu hoch oder zu niedrig.
Genannt sind je Straftat 15 Staaten (21/6365: die mit den meisten Tatverdächtigen laut T62) oder
10 Staaten (21/5881: nicht genau die zehn größten, bei Gewaltkriminalität fehlt etwa Italien).
"""
import re
import shutil
import subprocess

import pandas as pd

from download import hole

BASIS = "https://dserver.bundestag.de/btd/"
JAHR = 2025
# Drucksache → (Pfad, Zahl der Staaten je Straftat ohne Deutschland)
DRUCKSACHEN = {"21/5881": ("21/058/2105881.pdf", 10), "21/6365": ("21/063/2106365.pdf", 15)}
SCHLUESSEL = {
    "21/5881": ("892000", "892500", "111000", "210000", "222000", "------", "890000"),
    "21/6365": ("899000", "****00", "*26*00", "435*00", "*50*00", "*90*00", "510000", "515000"),
}
ALTER = {"Kinder 8<14": "08-13", "Jugendliche 14<18": "14-17", "Heranwachsende 18<21": "18-20", "Erwachsene ab 21": "21+"}
_ZAHL = r"(\d{1,3}(?:[ .]?\d{3})*)"
_ZEILE = re.compile(
    r"^\s*(?:(?P<schluessel>[\d*]{6})\s+)?(?:\d{1,2}\s+)?(?:(?P<alter>" + "|".join(map(re.escape, ALTER)) + r")\s+)?"
    r"(?P<land>[A-ZÄÖÜ][A-Za-zäöüß ]*?)\s{2,}" + r"\s{2,}".join([_ZAHL] * 3) + r"\s*$")


def _text(pfad: str, name: str) -> list:
    if not shutil.which("pdftotext"):
        raise SystemExit("Drucksachen des Bundestags: pdftotext (Poppler) fehlt")
    datei = hole(BASIS + pfad, name)
    return subprocess.run(["pdftotext", "-layout", str(datei), "-"], capture_output=True, text=True,
                          check=True).stdout.splitlines()


def _zahl(text: str) -> int:
    return int(re.sub(r"[ .]", "", text))


def erhebe() -> pd.DataFrame:
    zeilen = []
    for nummer, (pfad, staaten) in DRUCKSACHEN.items():
        reihe, aktuell = list(SCHLUESSEL[nummer]), None
        for text in _text(pfad, f"bundestag_{nummer.replace('/', '_')}.pdf"):
            if re.match(r"\s*Die TVBZ zum PKS", text):
                aktuell = reihe.pop(0)  # die Antworten folgen der Reihenfolge in SCHLUESSEL
            # Versehen in der Quelle: 21/5881 zählt Altersgrenzen hoch („14<19“, „14<20“ …), 21/6365 nennt einmal den
            # Schlüssel statt Kosovo (Reihenfolge wie in den übrigen Altersgruppen)
            text = re.sub(r"(Jugendliche 14<)\d\d", r"\g<1>18  ", re.sub(r"(Heranwachsende 18<)\d\d", r"\g<1>21  ", text))
            text = re.sub(r"^\s+(Erwachsene ab 21\s+)\*50\*00", r"\1Kosovo", text)
            text = text.replace("Bosnien und  ", "Bosnien und Herzegowina  ")
            if aktuell and (m := _ZEILE.match(text)):
                if m["schluessel"] and m["schluessel"] != aktuell:
                    raise ValueError(f"{nummer}: Zeile für {m['schluessel']} unter {aktuell}: {text}")
                zeilen.append((JAHR, aktuell, m["land"].strip(), ALTER.get(m["alter"], "ab_8"),
                               *(_zahl(m[i]) for i in (4, 5, 6)), f"Bundestagsdrucksache {nummer}"))
        if reihe:
            raise ValueError(f"{nummer}: keine Tabelle zu {reihe}")
    t = pd.DataFrame(zeilen, columns=["jahr", "schluessel", "land", "altersgruppe", "insgesamt", "maennlich", "weiblich",
                                      "fundstelle"])
    anzahl = t.groupby(["fundstelle", "schluessel", "altersgruppe"]).land.nunique()
    soll = anzahl.index.get_level_values(0).map({f"Bundestagsdrucksache {n}": a + 1 for n, (_, a) in DRUCKSACHEN.items()})
    if len(anzahl) != 5 * sum(map(len, SCHLUESSEL.values())) or (anzahl != soll).any() or t.duplicated(
            ["schluessel", "land", "altersgruppe"]).any():
        raise ValueError(f"Drucksachen: Zeilen fehlen oder stehen doppelt:\n{anzahl[anzahl != soll]}")
    # „insgesamt“ liegt zwischen den Werten der Geschlechter
    if not t.insgesamt.between(t[["maennlich", "weiblich"]].min(axis=1), t[["maennlich", "weiblich"]].max(axis=1)).all():
        raise ValueError("Drucksachen: Gesamtwert liegt nicht zwischen Männern und Frauen")
    return t
