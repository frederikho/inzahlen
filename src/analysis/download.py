"""Lädt Quelldateien einmalig herunter (meist nach data/raw, sehr große nach
data/cache) und protokolliert Herkunft, Abrufzeit und Prüfsumme in
data/processed/quellen.csv.

Die protokollierte Prüfsumme legt die verwendete Fassung fest. Weicht eine neu
geladene oder vorhandene Datei davon ab, bricht das Skript ab. Eine neue Fassung
wird nur übernommen, wenn ihr Name in der Umgebungsvariable NEUE_FASSUNG steht
(mehrere durch Komma getrennt):

    NEUE_FASSUNG=bka_t62_2025.xlsx python src/analysis/erheben.py
"""
import datetime as dt
import fnmatch
import hashlib
import os
import shutil
import urllib.request
from pathlib import Path

import pandas as pd

from pfade import PROCESSED, RAW

KENNUNG = "Mozilla/5.0 (compatible; research-script)"
PROTOKOLL = PROCESSED / "quellen.csv"


def hole(url: str, dateiname: str, neu: bool = False, ordner: Path = RAW) -> Path:
    ziel = ordner / dateiname
    bisher = _protokollierte_pruefsumme(dateiname)
    annehmen = dateiname in os.environ.get("NEUE_FASSUNG", "").split(",")
    if ziel.exists() and not neu:
        if bisher and _pruefsumme(ziel) != bisher:
            if not annehmen:
                raise SystemExit(_meldung(dateiname, f"{ziel} wurde seit dem Abruf verändert."))
            _protokolliere(url, ziel)
        return ziel
    ziel.parent.mkdir(parents=True, exist_ok=True)
    teil = ziel.with_name(ziel.name + ".part")
    print(f"  lade {dateiname} …", flush=True)
    anfrage = urllib.request.Request(url, headers={"User-Agent": KENNUNG})
    with urllib.request.urlopen(anfrage, timeout=300) as antwort, teil.open("wb") as f:
        shutil.copyfileobj(antwort, f)
    with teil.open("rb") as f:
        kopf = f.read(200)
    if ziel.suffix == ".xlsx" and not kopf.startswith(b"PK"):
        raise RuntimeError(f"{url} lieferte keine Excel-Datei")
    if kopf.lstrip().lower().startswith((b"<!doctype", b"<html")):
        raise RuntimeError(f"{url} lieferte eine HTML-Seite statt Daten")
    geaendert = bool(bisher) and _pruefsumme(teil) != bisher
    if geaendert and not annehmen:
        abweichend = ziel.with_name(ziel.name + ".abweichend")
        teil.replace(abweichend)
        raise SystemExit(_meldung(dateiname, f"Die Quelle liefert eine andere Fassung als protokolliert "
                                             f"(gespeichert unter {abweichend}).\n{url}"))
    teil.replace(ziel)
    # bei unveränderter Fassung bleibt der Eintrag samt erstem Abrufdatum stehen
    if geaendert or not bisher:
        _protokolliere(url, ziel)
    return ziel


def von_hand(muster: str, url: str, ordner: Path = RAW) -> Path | None:
    """Datei, die sich nur von Hand laden lässt (etwa nach Zustimmung zu Bedingungen).

    Sucht im Ordner nach dem Namensmuster, prüft die Prüfsumme wie bei `hole` und
    protokolliert sie beim ersten Mal. Fehlt die Datei, gibt es None zurück.
    """
    treffer = sorted(ordner.glob(muster))
    if not treffer:
        return None
    if len(treffer) > 1:
        raise SystemExit(f"Mehrere Dateien passen zu {muster}: {', '.join(p.name for p in treffer)}")
    ziel = treffer[0]
    bisher = _protokollierte_pruefsumme(ziel.name)
    if not bisher:
        # unter anderem Namen schon aufgenommen: es muss derselbe Inhalt sein
        protokoll = pd.read_csv(PROTOKOLL) if PROTOKOLL.exists() else pd.DataFrame(columns=["datei", "sha256"])
        frueher = protokoll[[fnmatch.fnmatchcase(n, muster) for n in protokoll.datei]]
        if not len(frueher):
            _protokolliere(url, ziel)
        elif _pruefsumme(ziel) not in set(frueher.sha256):
            raise SystemExit(_meldung(ziel.name, f"Inhalt weicht von {', '.join(frueher.datei)} ab."))
    elif _pruefsumme(ziel) != bisher:
        if ziel.name not in os.environ.get("NEUE_FASSUNG", "").split(","):
            raise SystemExit(_meldung(ziel.name, f"{ziel} wurde seit der Aufnahme verändert."))
        _protokolliere(url, ziel)
    return ziel


def _meldung(dateiname: str, befund: str) -> str:
    return (f"Abweichende Prüfsumme bei {dateiname}: {befund}\n"
            f"Nach Prüfung übernehmen mit NEUE_FASSUNG={dateiname} vor dem Befehl.")


def _protokollierte_pruefsumme(dateiname: str) -> str | None:
    if not PROTOKOLL.exists():
        return None
    t = pd.read_csv(PROTOKOLL)
    treffer = t.sha256[t.datei == dateiname]
    return treffer.iloc[0] if len(treffer) else None


def _pruefsumme(datei: Path) -> str:
    with datei.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _protokolliere(url: str, datei: Path) -> None:
    eintrag = {
        "datei": datei.name, "url": url,
        "abgerufen": dt.datetime.now().isoformat(timespec="seconds"),
        "bytes": datei.stat().st_size,
        "sha256": _pruefsumme(datei),
    }
    PROTOKOLL.parent.mkdir(parents=True, exist_ok=True)
    alt = pd.read_csv(PROTOKOLL) if PROTOKOLL.exists() else pd.DataFrame(columns=list(eintrag))
    alt = alt[alt.datei != datei.name]
    neu = pd.concat([alt, pd.DataFrame([eintrag])], ignore_index=True) if len(alt) else pd.DataFrame([eintrag])
    neu.sort_values("datei").to_csv(PROTOKOLL, index=False)
