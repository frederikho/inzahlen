"""Prüft das Lizenzregister und erzeugt daraus DATENQUELLEN.md.

    python src/analysis/lizenzen.py [--streng]

Das Register data/lizenzen.toml wird von Hand gepflegt. Der Aufruf endet mit
Fehler, wenn eine Quelldatei oder eine Datentabelle darin fehlt oder ein
Eintrag unvollständig ist. Mit --streng (vor einer Veröffentlichung) auch dann,
wenn im Repository Daten liegen, deren Weitergabe nicht geklärt ist. Tabellen,
die die .gitignore ausschließt, liegen nicht im Repository.
"""
import argparse
import fnmatch
import subprocess
import sys
import tomllib

import pandas as pd

from pfade import CACHE, ORIGINAL, PROCESSED, PROJEKT, RAW

REGISTER = PROJEKT / "data" / "lizenzen.toml"
BERICHT = PROJEKT / "DATENQUELLEN.md"
PROTOKOLL = PROCESSED / "quellen.csv"
# vom schlechtesten zum besten Stand
STATUS = {"nein": "**nein**", "ungeklaert": "**ungeklärt**", "ja": "ja", "entfaellt": "eigene Daten"}
PFLICHT = ("id", "anbieter", "inhalt", "rohdateien", "tabellen", "roh", "auszuege", "lizenz",
           "begruendung", "namensnennung", "belege", "geprueft")


def vorgesehen() -> set:
    """Namen der Tabellen aus data/processed, die im Register stehen. Der öffentliche
    Stand führt nur die Tabellen, die seine Grafiken brauchen."""
    quellen = tomllib.loads(REGISTER.read_text(encoding="utf-8"))["quelle"]
    return {t.rsplit("/", 1)[1] for q in quellen for t in q["tabellen"]}


def _rohdateien() -> set:
    """protokollierte und vorhandene Quelldateien"""
    namen = set(pd.read_csv(PROTOKOLL).datei) if PROTOKOLL.exists() else set()
    for ordner in (RAW, CACHE):
        if ordner.exists():
            namen |= {p.name for p in ordner.iterdir()
                      if p.is_file() and p.suffix not in (".part", ".abweichend", ".gz")}
    return namen


def _tabellen() -> set:
    return {p.relative_to(PROJEKT).as_posix()
            for ordner in (ORIGINAL, PROCESSED) for p in ordner.rglob("*")
            if p.is_file() and p != PROTOKOLL and not p.name.startswith((".", "~"))}


def _ausgeschlossen(pfade: set) -> set:
    """Pfade, die Git wegen der .gitignore nicht aufnimmt (vorgemerkte und
    committete Dateien zählen nicht dazu); ohne Git gilt alles als öffentlich"""
    try:
        lauf = subprocess.run(["git", "check-ignore", "--stdin"], cwd=PROJEKT, text=True,
                              input="\n".join(sorted(pfade)), capture_output=True)
    except FileNotFoundError:
        return set()
    return set(lauf.stdout.splitlines())


def _passt(datei: str, eintrag: dict) -> bool:
    return any(fnmatch.fnmatchcase(datei, muster) for muster in eintrag["rohdateien"])


def pruefe(quellen: list, rohdateien: set, tabellen: set, ausgeschlossen: set = frozenset()) -> list:
    probleme = []
    for q in quellen:
        if fehlt := [f for f in PFLICHT if f not in q]:
            probleme.append(f"Eintrag {q.get('id', '?')}: Felder fehlen: {', '.join(fehlt)}")
    if probleme:
        return probleme
    ids = [q["id"] for q in quellen]
    probleme += [f"Kennung doppelt: {i}" for i in sorted(set(ids)) if ids.count(i) > 1]
    for q in quellen:
        for feld in ("roh", "auszuege"):
            if q[feld] not in STATUS:
                probleme.append(f"{q['id']}: unbekannter Wert {feld} = {q[feld]!r}")
        if "ja" in (q["roh"], q["auszuege"]) and not any("wortlaut" in b for b in q["belege"]):
            probleme.append(f"{q['id']}: „ja“ ohne Beleg mit Wortlaut")
        probleme += [f"{q['id']}: Muster ohne Datei: {m}" for m in q["rohdateien"]
                     if not fnmatch.filter(rohdateien, m)]
        probleme += [f"{q['id']}: Tabelle fehlt: {t}" for t in q["tabellen"]
                     if t not in tabellen | ausgeschlossen]
    for datei in sorted(rohdateien):
        treffer = [q["id"] for q in quellen if _passt(datei, q)]
        if len(treffer) != 1:
            probleme.append(f"Quelldatei {datei}: {len(treffer)} Einträge im Register {treffer}")
    erfasst = {t for q in quellen for t in q["tabellen"]}
    probleme += [f"Tabelle ohne Eintrag im Register: {t}" for t in sorted(tabellen - erfasst)]
    return probleme


def stand_der_tabellen(quellen: list) -> dict:
    """je Tabelle der schlechteste Stand ihrer Quellen und deren Kennungen"""
    rang = list(STATUS)
    ergebnis = {}
    for t in sorted({t for q in quellen for t in q["tabellen"]}):
        beteiligt = [q for q in quellen if t in q["tabellen"]]
        ergebnis[t] = (min((q["auszuege"] for q in beteiligt), key=rang.index),
                       [(q["id"], q["auszuege"]) for q in beteiligt])
    return ergebnis


def bericht(quellen: list, ausgeschlossen: set) -> str:
    protokoll = pd.read_csv(PROTOKOLL)
    protokoll["stand"] = [next(q["roh"] for q in quellen if _passt(d, q)) for d in protokoll.datei]
    anbieten = protokoll[protokoll.stand == "ja"]
    z = ["# Datenquellen und Weitergaberechte", "",
         "Automatisch erzeugt aus `data/lizenzen.toml` – Änderungen dort vornehmen, nicht hier.", "",
         "Hier steht, welche Daten wir öffentlich anbieten und warum. Es ist unsere Einschätzung, "
         "keine Rechtsberatung. „Ungeklärt“ behandeln wir wie „nein“. Die Daten bleiben unter den "
         "Bedingungen ihrer Anbieter.", "",
         "## Überblick", "",
         "| Quelle | Originaldateien anbieten | Auszüge anbieten | Lizenz | geprüft |",
         "|---|---|---|---|---|"]
    z += [f"| [{q['anbieter']}: {q['inhalt']}](#{q['id']}) | {STATUS[q['roh']]} | {STATUS[q['auszuege']]} "
          f"| {q['lizenz']} | {q['geprueft']} |" for q in quellen]
    z += ["", "## Datentabellen", "",
          "Tabellen, die nicht im Repository liegen, erzeugt `src/analysis/erheben.py` aus den Quellen.", "",
          "| Datei | Weitergabe | im Repository | Quellen |", "|---|---|---|---|"]
    for t, (stand, beteiligt) in stand_der_tabellen(quellen).items():
        namen = ", ".join(f"[{i}](#{i})" + ("" if s in ("ja", "entfaellt") else f" ({STATUS[s]})")
                          for i, s in beteiligt)
        z.append(f"| `{t}` | {STATUS[stand]} | {'nein' if t in ausgeschlossen else 'ja'} | {namen} |")
    z += ["", "## Originaldateien, die wir anbieten dürfen", "",
          f"{len(anbieten)} von {len(protokoll)} protokollierten Dateien "
          f"({anbieten.bytes.sum() / 1e6:.0f} MB). Adressen und Prüfsummen aller Dateien stehen in "
          "`data/processed/quellen.csv`.", ""]
    z += [f"- `{d}`" for d in anbieten.datei]
    z += ["", "## Quellen im Einzelnen"]
    for q in quellen:
        z += ["", f'<a id="{q["id"]}"></a>', f"### {q['anbieter']}: {q['inhalt']}", "",
              f"- **Originaldateien:** {STATUS[q['roh']]}",
              f"- **Auszüge:** {STATUS[q['auszuege']]}",
              f"- **Lizenz:** {q['lizenz']}",
              f"- **Warum:** {q['begruendung']}",
              f"- **Namensnennung:** {q['namensnennung']}"]
        if q.get("pflichthinweis"):
            z.append(f"- **Pflichthinweis:** „{q['pflichthinweis']}“")
        for feld, titel in (("bedingungen", "Bedingungen"), ("offen", "Offen")):
            if q.get(feld):
                z += [f"- **{titel}:**"] + [f"  - {p}" for p in q[feld]]
        if q["belege"]:
            z.append("- **Belege:**")
            z += [f"  - {b['quelle']}" + (f": „{b['wortlaut']}“" if "wortlaut" in b else "")
                  for b in q["belege"]]
        z.append(f"- **Geprüft am:** {q['geprueft']}")
    return "\n".join(z) + "\n"


def baue(streng: bool = False) -> list:
    quellen = tomllib.loads(REGISTER.read_text(encoding="utf-8"))["quelle"]
    ausgeschlossen = _ausgeschlossen({t for q in quellen for t in q.get("tabellen", [])})
    if probleme := pruefe(quellen, _rohdateien(), _tabellen(), ausgeschlossen):
        return probleme
    BERICHT.write_text(bericht(quellen, ausgeschlossen), encoding="utf-8")
    offen = [f"{t}: {STATUS[s].strip('*')}" for t, (s, _) in stand_der_tabellen(quellen).items()
             if s in ("nein", "ungeklaert") and t not in ausgeschlossen]
    print(f"-> DATENQUELLEN.md: {len(quellen)} Quellen")
    if offen:
        print("Achtung, vor einer Veröffentlichung klären:\n  " + "\n  ".join(offen))
    return offen if streng else []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--streng", action="store_true", help="Fehler bei ungeklärten Daten im Repository")
    if probleme := baue(parser.parse_args().streng):
        sys.exit("\n".join(probleme))
