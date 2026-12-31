"""Statistisches Bundesamt: rechtskräftig Verurteilte nach Staatsangehörigkeit
(Statistischer Bericht Strafverfolgung), neben den Tatverdächtigen der PKS.

Verglichen werden nur Straftaten, die beide Statistiken fast gleich abgrenzen
(DELIKTE). Trotzdem sind es nicht dieselben Fälle: Verurteilt wird oft in einem
späteren Jahr. Die PKS zählt eine Person je Straftat und Jahr einmal, die
Strafverfolgungsstatistik in jedem Verfahren neu und nur mit der schwersten Tat.

Tatverdächtige unter 14 Jahren sind abgezogen, denn sie können nicht verurteilt werden.

Zeitreihe ab 2009: Seitdem zählt die PKS jede Person bundesweit nur einmal. Destatis
veröffentlicht sie im Bericht nur für alle Straftaten zusammen. Für zwei Straftaten kommen einzelne Jahre aus
Kölbel, KriPoZ 3/2026, Tab. 4, S. 189, von Hand übertragen; sein Wert für 2024 wird
gegen Destatis geprüft, alle gegen das Dokument, wenn `pdftotext` installiert ist.
"""
import re
import shutil
import subprocess
import warnings

import openpyxl
import pandas as pd

import quellen_bka as bka
from download import hole, von_hand
from pfade import CACHE

STATISCH = "https://www.destatis.de/static/DE/dokumente/"
DATEIEN = {
    2023: STATISCH + "2100300237005_SB.xlsx",
    2024: STATISCH + "2100300247005_SBb.xlsx",
    2025: "https://www.destatis.de/DE/Themen/Staat/Justiz-Rechtspflege/Publikationen/Downloads-Strafverfolgung-"
          "Strafvollzug/statistischer-bericht-strafverfolgung-2100300257005.xlsx?__blob=publicationFile&v=3",
}
KURZ, LANG = "24311-46", "24311-47"  # Kurz- und Langfassung nach Staatsangehörigkeit
REIHE = "24311-45"  # Zeitreihe nach Staatsangehörigkeit
BEGINN = 2009

VERGEWALTIGUNG = "Vergewaltigung, sexuelle Nötigung und Übergriff"
GEFAEHRLICHE_KV = "Gefährliche Körperverletzung"
KOELBEL_SEITE = 22  # der PDF-Datei; gedruckt 189
# Verurteilte (Spalte „Alle VU“): Jahr → (Deutsche, Nichtdeutsche)
KOELBEL = {
    VERGEWALTIGUNG: {2009: (1182, 480), 2012: (861, 400), 2015: (690, 348), 2018: (869, 615), 2021: (960, 637),
                     2024: (961, 713)},
    GEFAEHRLICHE_KV: {2009: (25530, 7170), 2012: (19357, 6258), 2015: (13480, 5430), 2018: (11478, 7305),
                      2021: (10202, 6402), 2024: (10349, 7232)},
}
# Zeitreihe: PKS-Schlüssel (112000 hieß bis 2017, was seit 2018 112100 heißt)
REIHEN = {
    "Alle Straftaten": ["------"],
    "Alle Straftaten ohne Ausländerrecht": ["890000"],
    VERGEWALTIGUNG: ["111000", "112000", "112100"],
    GEFAEHRLICHE_KV: ["222000"],
}
AUSLAENDERRECHT = ("Aufenthaltsgesetz insgesamt", "Asylgesetz insgesamt", "Gesetz über die allgemeine Freizügigkeit")

# Straftat: PKS-Schlüssel (werden addiert), Paragrafen der Verurteilten, Zeilen dafür.
# „kurz“ und „lang“ sind Kennungen in den Tabellen; ein Minus zieht ab.
DELIKTE = {
    "Alle Straftaten ohne Verkehr und Ausländerrecht": (
        ["890000"], "ohne Straßenverkehr, AufenthG, AsylG, FreizügG/EU",
        ["kurz InsgoV"] + [f"-lang {z}" for z in AUSLAENDERRECHT]),
    "Mord und Totschlag": (
        ["010000", "020000"], "§§ 211–213, 216 StGB, mit Versuchen",
        ["lang StGB § 211", "lang StGB § 211 i.V.m. §§ 22, 23", "lang StGB §§ 212, 213", "lang StGB § 216"]),
    "Vergewaltigung, sexuelle Nötigung und Übergriff": (
        ["111000", "112100"], "§§ 177, 178 StGB",
        ["lang StGB § 177 Abs. 1", "lang StGB § 177 Abs. 2 Nr. 1, Abs. 4", "lang StGB § 177 Abs. 2 Nr. 2,3,4,5",
         "lang StGB § 177 Abs. 5", "lang StGB § 177 Abs. 6 Nr. 1", "lang StGB § 177 Abs. 6 Nr. 2, Abs. 7,8",
         "lang StGB § 178"]),
    "Sexualdelikte insgesamt": (["100000"], "§§ 174–184l StGB", ["kurz 174-184l"]),
    "Raub": (
        ["210000"], "§§ 249–252, 255, 316a StGB",
        [f"lang StGB § {p}" for p in ("249", "250", "251", "252", "255", "316 a")]),
    "Gefährliche und schwere Körperverletzung": (
        ["222000"], "§§ 224, 226, 226a, 231 StGB",
        ["kurz 224 Abs.1", "lang StGB § 226 Abs. 1", "lang StGB § 226 Abs. 2", "lang StGB § 226 a",
         "lang StGB § 231"]),
    "Einfache Körperverletzung": (["224000"], "§ 223 StGB", ["kurz 223"]),
    "Diebstahl": (["****00"], "§§ 242–244a, 247–248c StGB", ["kurz 242-248c", "-lang StGB § 246"]),
    "Erschleichen von Leistungen": (["515000"], "§ 265a StGB", ["lang StGB § 265 a"]),
    "Urkundenfälschung": (["540000"], "§§ 267–281 StGB", ["kurz 267-281"]),
    "Beleidigung": (["673000"], "§§ 185–200 StGB", ["kurz 185-200"]),
}


def _anzahl(wert) -> int:
    """„-“ heißt in der Tabelle: genau null. Andere Zeichen (etwa Geheimhaltung) sind ein Fehler."""
    if str(wert).strip() == "-":
        return 0
    if not isinstance(wert, (int, float)) or wert != int(wert):
        raise ValueError(f"Strafverfolgung: keine Anzahl: {wert!r}")
    return int(wert)


def verurteilte(jahr: int) -> dict:
    """Kennung → (Deutsche, Ausländer); Kennung wie in DELIKTE"""
    pfad = hole(DATEIEN[jahr], f"strafverfolgung_destatis_{jahr}.xlsx", ordner=CACHE)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mappe = openpyxl.load_workbook(pfad, read_only=True, data_only=True)
        titel = " ".join(str(z[0]) for z in mappe["Titel"].iter_rows(values_only=True) if z[0] is not None)
        kurz = list(mappe[KURZ].iter_rows(values_only=True))
        lang = list(mappe[LANG].iter_rows(values_only=True))
    mappe.close()
    if str(jahr) not in titel:
        raise ValueError(f"Strafverfolgung {jahr}: anderes Berichtsjahr: {titel[:120]}")
    werte = {}

    def nimm(kennung, insgesamt, deutsch, auslaender):
        d, a = _anzahl(deutsch), _anzahl(auslaender)
        if d + a != _anzahl(insgesamt):
            raise ValueError(f"Strafverfolgung {jahr}, {kennung}: Deutsche + Ausländer ≠ insgesamt")
        werte[kennung] = (d, a)

    for z in kurz:
        if str(z[0] or "").startswith("Darunter"):  # danach folgen nur die Männer
            break
        if z[0] and z[3] is not None and isinstance(z[2], (int, float)):
            kennung = f"kurz {str(z[0]).strip()}"
            if kennung not in werte:  # Verkehr und Diebstahl haben Unterzeilen mit gleicher Kennung
                nimm(kennung, *z[2:5])
    name = None
    for z in lang:
        if z[3] == "M":  # erste Zeile jedes Blocks: Männer; die letzte ist „Insgesamt“
            name = " ".join(str(z[2] or "").split())
        elif z[3] == "I" and name and f"lang {name}" not in werte:
            nimm(f"lang {name}", *z[4:7])
    return werte


def tatverdaechtige(schluessel: set, jahre) -> dict:
    """(Schlüssel, Jahr) → (Deutsche, Nichtdeutsche) ab 14 Jahren"""
    zahlen = {}
    for gruppe in bka.GRUPPEN:
        for z in bka._zeilen(f"{bka.STAND}/{bka.ZEITREIHEN[gruppe]}", f"bka_zeitreihe_tv_{gruppe}.xlsx"):
            if z and bka._schluessel(z[0]) in schluessel and z[2] in jahre:
                kinder = [int(k or 0) for k in z[4:10]]  # fünf Altersgruppen und ihre Summe
                if sum(kinder[:5]) != kinder[5]:
                    raise ValueError(f"PKS {z[0]} {z[2]}: Kinder ergeben nicht die Zwischensumme")
                zahlen[bka._schluessel(z[0]), z[2], gruppe] = z[3] - kinder[5]
    paare = {}
    for s, jahr in {k[:2] for k in zahlen}:
        alle, deutsch, nicht = (zahlen[s, jahr, g] for g in bka.GRUPPEN)
        if deutsch + nicht != alle:
            raise ValueError(f"PKS {s} {jahr}: Deutsche + Nichtdeutsche ≠ insgesamt")
        paare[s, jahr] = deutsch, nicht
    return paare


def erhebe() -> pd.DataFrame:
    verdacht = tatverdaechtige({s for liste, *_ in DELIKTE.values() for s in liste}, DATEIEN)
    zeilen = []
    for jahr in DATEIEN:
        urteile = verurteilte(jahr)
        for name, (schluessel, paragrafen, kennungen) in DELIKTE.items():
            tv = [sum(verdacht[s, jahr][i] for s in schluessel) for i in (0, 1)]
            vu = [sum((-1 if k[0] == "-" else 1) * urteile[k.lstrip("-")][i] for k in kennungen) for i in (0, 1)]
            zeilen.append((jahr, name, "+".join(schluessel), paragrafen, *tv, *vu))
    return pd.DataFrame(zeilen, columns=["jahr", "straftat", "pks_schluessel", "paragrafen_verurteilte",
                                         "verdaechtige_deutsch", "verdaechtige_nichtdeutsch",
                                         "verurteilte_deutsch", "verurteilte_nichtdeutsch"])


def _reihe_ohne_verkehr() -> dict:
    """Jahr → (Deutsche, Ausländer): Verurteilte ohne Straftaten im Straßenverkehr, ganz Deutschland"""
    pfad = hole(DATEIEN[max(DATEIEN)], f"strafverfolgung_destatis_{max(DATEIEN)}.xlsx", ordner=CACHE)
    mappe = openpyxl.load_workbook(pfad, read_only=True, data_only=True)
    zeilen = [z for z in mappe[REIHE].iter_rows(values_only=True) if z and z[0] is not None]
    mappe.close()
    texte = [str(z[0]).strip() for z in zeilen]
    start = texte.index("Straftaten insgesamt ohne Straftaten im Straßenverkehr")
    start = texte.index("Deutschland", start)
    werte = {}
    for text, z in zip(texte[start + 2:], zeilen[start + 2:]):  # +2: Überschrift „Insgesamt“
        if not re.match(r"\d{4}", text):
            break
        d, a = _anzahl(z[2]), _anzahl(z[6])
        if d + a != _anzahl(z[1]) or sum(map(_anzahl, z[3:6])) != d or sum(map(_anzahl, z[7:10])) != a:
            raise ValueError(f"Strafverfolgung, Zeitreihe {text}: Summen stimmen nicht")
        if int(text[:4]) >= BEGINN:
            werte[int(text[:4])] = d, a
    if sorted(werte) != list(range(BEGINN, max(DATEIEN) + 1)):
        raise ValueError(f"Strafverfolgung: Zeitreihe unvollständig: {sorted(werte)}")
    return werte


def _pruefe_koelbel(amtlich: dict) -> None:
    for straftat, jahre in KOELBEL.items():
        if jahre[2024] != amtlich[2024][straftat]:
            raise ValueError(f"Kölbel 2024, {straftat}: {jahre[2024]} statt {amtlich[2024][straftat]} bei Destatis")
    datei = von_hand("koelbel_2026*.pdf", "https://kripoz.de")
    if not (datei and shutil.which("pdftotext")):
        print("  Kölbel 2026: übertragene Zahlen nicht gegen das Dokument geprüft")
        return
    text = subprocess.run(["pdftotext", "-f", str(KOELBEL_SEITE), "-l", str(KOELBEL_SEITE), "-layout", str(datei),
                           "-"], capture_output=True, text=True, check=True).stdout
    zahlen = set(re.findall(r"\d+", text.replace(".", "")))
    if fehlt := [n for jahre in KOELBEL.values() for paar in jahre.values() for n in paar if str(n) not in zahlen]:
        raise ValueError(f"Kölbel 2026, S. 189: nicht gefunden: {fehlt}")


def zeitreihe() -> pd.DataFrame:
    """Je Jahr und Straftat Verdächtige und, soweit bekannt, Verurteilte.

    „Alle Straftaten“ bei den Verurteilten: ohne Verkehr, aber mit Ausländerrecht; der
    Bericht trennt es in der Zeitreihe nicht."""
    ohne_verkehr = _reihe_ohne_verkehr()
    amtlich = {}
    for jahr in DATEIEN:
        u = verurteilte(jahr)
        if u["kurz InsgoV"] != ohne_verkehr[jahr]:
            raise ValueError(f"Strafverfolgung {jahr}: Zeitreihe und Jahrestabelle verschieden")
        zeilen = DELIKTE[VERGEWALTIGUNG][2]
        amtlich[jahr] = {VERGEWALTIGUNG: tuple(sum(u[k][i] for k in zeilen) for i in (0, 1)),
                         GEFAEHRLICHE_KV: u["kurz 224 Abs.1"]}
    _pruefe_koelbel(amtlich)
    verdacht = tatverdaechtige({s for liste in REIHEN.values() for s in liste}, ohne_verkehr)
    ergebnis = []
    for straftat, schluessel in REIHEN.items():
        for jahr in ohne_verkehr:
            tv = [sum(verdacht.get((s, jahr), (0, 0))[i] for s in schluessel) for i in (0, 1)]
            quelle, vu = None, (None, None)
            if straftat == "Alle Straftaten":
                quelle, vu = "Destatis", ohne_verkehr[jahr]
            elif straftat in KOELBEL and jahr in amtlich:
                quelle, vu = "Destatis", amtlich[jahr][straftat]
            elif straftat in KOELBEL and jahr in KOELBEL[straftat]:
                quelle, vu = "Kölbel 2026, Tab. 4", KOELBEL[straftat][jahr]
            ergebnis.append((straftat, jahr, "+".join(schluessel), *tv, *vu, quelle))
    t = pd.DataFrame(ergebnis, columns=["straftat", "jahr", "pks_schluessel", "verdaechtige_deutsch",
                                        "verdaechtige_nichtdeutsch", "verurteilte_deutsch",
                                        "verurteilte_nichtdeutsch", "quelle_verurteilte"])
    return t.astype({"verurteilte_deutsch": "Int64", "verurteilte_nichtdeutsch": "Int64"})
