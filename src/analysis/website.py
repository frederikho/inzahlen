"""Übergibt Grafiken an die Website.

    python src/analysis/website.py entwurf [slug …]          # nach output/website
    python src/analysis/website.py veroeffentlichen slug …   # nach src/website/charts
    python src/analysis/website.py veroeffentlichen --freigegebene  # alle freigegebenen
    python src/analysis/website.py uebersetzen slug …        # Englisch zu Veröffentlichtem ergänzen
    python src/analysis/website.py pruefen                   # veröffentlichte Stände prüfen

„entwurf“ stellt aus output/charts alles zusammen, was die Website je Grafik
braucht. Entwürfe sieht nur die Vorschau; sie liegen nicht im Repository.

Ohne slug baut „entwurf“ nur neu, was sich geändert hat (Bilder, Daten, Texte,
Katalogeintrag, Quellenregister oder dieses Skript); mit slug immer.

„veroeffentlichen“ kopiert einen Entwurf nach src/website/charts. Dort ist die
Grafik eingefroren: Die Website baut nur, was dort liegt, und erzeugt nichts neu.
Ist eine Quelle der Grafik im Register data/lizenzen.toml nicht als weitergabefähig
eingetragen, erscheint die Grafik nur als Bild (PNG): ohne CSV-Datei, ohne
Datentabelle und ohne SVG, aus der sich die Werte ablesen ließen. Einen veröffentlichten Stand ersetzt nur
--ersetzen zusammen mit --grund "…"; die Gründe werden in meta.json gesammelt
und auf der Website angezeigt. Je Upload gibt es nur einen Eintrag: Wird eine
Grafik vor dem Hochladen noch einmal geändert, ersetzt --statt-letztem den letzten
Eintrag; --grund beschreibt dann alle Änderungen seit dem Stand, der online ist.
export.py lehnt mehr als einen neuen Eintrag ab.

Liegt in output/charts/en eine englische Fassung (grafiken.py --sprache en),
nimmt der Entwurf sie mit. „uebersetzen“ ergänzt sie bei einer schon
veröffentlichten Grafik. Das ist keine Korrektur: Die deutschen Dateien und die
Daten bleiben, wie sie sind; weichen die Zahlen ab, bricht der Befehl ab.
"""
import argparse
import csv
import datetime
import hashlib
import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

from PIL import Image

from pfade import OUTPUT, PROJEKT
from vergleich import gleiche_daten

CHARTS = OUTPUT / "charts"
WEBSITE = PROJEKT / "src" / "website"
KATALOG = WEBSITE / "grafiken.toml"
REGISTER = PROJEKT / "data" / "lizenzen.toml"
ENTWUERFE = OUTPUT / "website"
VEROEFFENTLICHT = WEBSITE / "charts"

SPRACHE = "de"  # Sprache der Texte, die auf den Grafiken stehen
UEBERSETZUNGEN = ("en",)  # je ein Ordner in output/charts
FREI = ("ja", "entfaellt")
TEILEN = (1200, 630)  # Vorschaubild in sozialen Netzwerken
VORSCHAU_BREITE = 1100

# Nennt die Quellenzeile einer Grafik einen Anbieter, muss die Quelle eingetragen sein
ERKENNUNG = {
    "bka_pks": ("PKS Bundeskriminalamt", "Polizeiliche Kriminalstatistik"),
    "bka_lagebild": ("Lagebild",),
    "destatis": ("Bevölkerungsfortschreibung", "Ausländerzentralregister"),
    "destatis_strafverfolgung": ("Bericht Strafverfolgung",),
    "koelbel_2026": ("Kölbel",),
    "arbeitsagentur": ("Bundesagentur für Arbeit",),
    "weltbank": ("Weltbank",),
    "natural_earth": ("Natural Earth",),
    "pew_religion": ("Pew",),
    "us_census": ("Census Bureau",),
}
# dasselbe für Spalten der gezeigten Daten
SPALTEN = {
    "muslim_anteil_prozent": "pew_religion",
    "medianentgelt": "arbeitsagentur",
    "arbeitslose_je_100": "arbeitsagentur",
    "toetungsrate": "unodc",
    "bne_pro_kopf_kkp": "weltbank",
    "entfernung_km": "weltbank",
    "grenzentfernung_km": "natural_earth",
}


def _lies_toml(pfad):
    return tomllib.loads(pfad.read_text(encoding="utf-8"))


def katalog() -> dict:
    """slug → Eintrag aus src/website/grafiken.toml"""
    eintraege = _lies_toml(KATALOG)["grafik"]
    for feld in ("slug", "name"):
        werte = [e[feld] for e in eintraege]
        if doppelt := sorted({w for w in werte if werte.count(w) > 1}):
            raise SystemExit(f"{KATALOG.name}: {feld} doppelt: {', '.join(doppelt)}")
    return {e["slug"]: e for e in eintraege}


def register() -> dict:
    return {q["id"]: q for q in _lies_toml(REGISTER)["quelle"]}


def pruefe_quellen(eintrag: dict, quellenzeile: str, spalten: list, bekannt: dict) -> list:
    """Probleme in der Quellenangabe eines Katalogeintrags"""
    angegeben = set(eintrag["quellen"])
    probleme = [f"unbekannte Quelle {q}" for q in sorted(angegeben - set(bekannt))]
    probleme += [f"Quellenzeile nennt „{w}“, aber {q} fehlt im Katalog"
                 for q, woerter in ERKENNUNG.items() for w in woerter
                 if w in quellenzeile and q not in angegeben]
    probleme += [f"Datenspalte {sp} stammt aus {q}, das im Katalog fehlt"
                 for sp, q in SPALTEN.items() if sp in spalten and q not in angegeben]
    return probleme


def gesperrt(quellen: list) -> list:
    """Quellen, deren abgeleitete Daten wir nicht (nachweislich) weitergeben dürfen;
    ihre Grafiken erscheinen nur als Bild"""
    return [q["id"] for q in quellen if q["auszuege"] not in FREI]


def _quelle(q: dict) -> dict:
    # Adressen aus der Namensnennung (Lizenz, Anbieter) und der erste Beleg (Nutzungsbedingungen)
    belege = [b["quelle"].split(" ")[0] for b in q.get("belege", []) if b["quelle"].startswith("https://")]
    links = re.findall(r"https://[^\s,;)<>]+", q["namensnennung"]) + belege[:1]
    return {"id": q["id"], "anbieter": q["anbieter"], "inhalt": q["inhalt"], "lizenz": q["lizenz"],
            "auszuege": q["auszuege"], "bedingungen": q.get("bedingungen", []),
            "links": list(dict.fromkeys(links)),
            **{feld: q[feld] for feld in ("datenseite", "pflichthinweis") if feld in q}}


def _ohne_daten(ordner, dateien: dict) -> dict:
    """entfernt CSV und SVG; übrig bleiben die Bilder"""
    for art in ("csv", "svg"):
        if art in dateien:
            (ordner / dateien[art]).unlink(missing_ok=True)
    return {a: n for a, n in dateien.items() if a not in ("csv", "svg")}


def _pruefsumme(pfad) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def _uebersetzung(slug, name, csv_deutsch, ziel, sprache):
    """kopiert Bilder und Texte einer Übersetzung; gibt (texte, namen, masse, probleme) zurück.
    Die CSV-Datei ist dieselbe wie bei der deutschen Fassung."""
    ordner = CHARTS / sprache
    if not (ordner / f"{name}.png").exists():
        return None, None, None, []
    if not gleiche_daten(csv_deutsch, ordner / "data" / f"{name}.csv"):
        return None, None, None, [f"{slug}: Zahlen der Fassung „{sprache}“ weichen ab; beide Sprachen neu zeichnen"]
    namen = {a: f"{slug}_{sprache}.{a}" for a in ("png", "svg")}
    for art, datei in namen.items():
        shutil.copyfile(ordner / f"{name}.{art}", ziel / datei)
    # enthält auch Adresse, Suchtitel und Beschreibung aus charts/englisch.toml
    texte = json.loads((ordner / "meta" / f"{name}.json").read_text(encoding="utf-8"))
    ausschnitt = texte.pop("ausschnitt")
    (breite, hoehe), vorschau = _bilder(ordner / f"{name}.png", ziel, f"{slug}_{sprache}", ausschnitt)
    namen |= {"csv": f"{slug}.csv", "vorschau": f"{slug}_{sprache}_vorschau.webp",
              "teilen": f"{slug}_{sprache}_teilen.png"}
    # Titel und Hinweise brechen je Sprache anders um, deshalb ist auch die Höhe verschieden
    return texte, namen, _masse(breite, hoehe, vorschau, ausschnitt), []


def _masse(breite, hoehe, vorschau, ausschnitt) -> dict:
    """ausschnitt: Anfang und Ende des Diagramms ohne Titel und Fußzeilen, als Anteil der Höhe"""
    return {"breite": breite, "hoehe": hoehe, "vorschau": {"breite": vorschau[0], "hoehe": vorschau[1]},
            "ausschnitt": ausschnitt}


def _bilder(png, ziel, slug, ausschnitt):
    """Vorschaubild und Bild zum Teilen; gibt die Maße der Grafik und der Vorschau zurück.
    Die Vorschau zeigt nur den Teil zwischen Untertitel und Fußzeilen: Den Titel setzt die
    Website als Text darüber, weil er im verkleinerten Bild nicht lesbar wäre."""
    with Image.open(png) as bild:
        bild = bild.convert("RGB")
        breite, hoehe = bild.size
        klein = bild.crop((0, round(ausschnitt[0] * hoehe), breite, round(ausschnitt[1] * hoehe)))
        klein = klein.resize((VORSCHAU_BREITE, round(klein.height * VORSCHAU_BREITE / breite)), Image.LANCZOS)
        klein.save(ziel / f"{slug}_vorschau.webp", quality=86, method=6)
        faktor = min(TEILEN[0] / breite, TEILEN[1] / hoehe)
        passend = bild.resize((round(breite * faktor), round(hoehe * faktor)), Image.LANCZOS)
        flaeche = Image.new("RGB", TEILEN, "white")
        flaeche.paste(passend, ((TEILEN[0] - passend.width) // 2, (TEILEN[1] - passend.height) // 2))
        flaeche.save(ziel / f"{slug}_teilen.png", optimize=True)
        return (breite, hoehe), klein.size


def _eingang(eintrag: dict, bekannt: dict) -> str:
    """Prüfsumme über alles, woraus ein Entwurf entsteht"""
    summe = hashlib.sha256(Path(__file__).read_bytes())
    summe.update(json.dumps([eintrag, [bekannt.get(q) for q in eintrag["quellen"]]],
                            sort_keys=True, default=str).encode())
    name = eintrag["name"]
    for ordner in (CHARTS, *(CHARTS / s for s in UEBERSETZUNGEN)):
        for pfad in (ordner / f"{name}.png", ordner / f"{name}.svg", ordner / "data" / f"{name}.csv",
                     ordner / "meta" / f"{name}.json"):
            summe.update(_pruefsumme(pfad).encode() if pfad.exists() else b"fehlt")
    return summe.hexdigest()


def ist_aktuell(slug: str, eintrag: dict, bekannt: dict) -> bool:
    """Gibt es den Entwurf schon, unverändert und aus genau diesen Dateien?"""
    ordner = ENTWUERFE / slug
    if not (ordner / "meta.json").exists():
        return False
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    return meta.get("eingang") == _eingang(eintrag, bekannt) and not pruefe_stand(ordner)


def baue_entwurf(slug: str, eintrag: dict, bekannt: dict) -> list:
    """schreibt output/website/<slug>; gibt Probleme zurück"""
    name = eintrag["name"]
    dateien = {"png": CHARTS / f"{name}.png", "svg": CHARTS / f"{name}.svg",
               "csv": CHARTS / "data" / f"{name}.csv"}
    texte_pfad = CHARTS / "meta" / f"{name}.json"
    eingang = _eingang(eintrag, bekannt)  # vor dem Kopieren, damit spätere Änderungen auffallen
    if fehlt := [p for p in (*dateien.values(), texte_pfad) if not p.exists()]:
        return [f"{slug}: fehlt: {p.relative_to(PROJEKT)} (zuerst grafiken.py ausführen)" for p in fehlt]
    texte = json.loads(texte_pfad.read_text(encoding="utf-8"))
    with dateien["csv"].open(encoding="utf-8", newline="") as f:
        spalten = next(csv.reader(f))
    if probleme := pruefe_quellen(eintrag, texte["quelle"], spalten, bekannt):
        return [f"{slug}: {p}" for p in probleme]
    if "titel" in eintrag:
        texte["titel"] = eintrag["titel"]

    ziel = ENTWUERFE / slug
    if ziel.exists():
        shutil.rmtree(ziel)  # keine Dateien aus früheren Läufen mitnehmen
    ziel.mkdir(parents=True)
    namen = {"png": f"{slug}.png", "svg": f"{slug}.svg", "csv": f"{slug}.csv"}
    for art, quelle in dateien.items():
        shutil.copyfile(quelle, ziel / namen[art])
    ausschnitt = texte.pop("ausschnitt")
    (breite, hoehe), vorschau = _bilder(dateien["png"], ziel, slug, ausschnitt)
    namen |= {"vorschau": f"{slug}_vorschau.webp", "teilen": f"{slug}_teilen.png"}
    alle_texte, alle_dateien, masse = {SPRACHE: texte}, {SPRACHE: namen}, {}
    for sprache in UEBERSETZUNGEN:
        t, n, m, probleme = _uebersetzung(slug, name, dateien["csv"], ziel, sprache)
        if probleme:
            shutil.rmtree(ziel)
            return probleme
        if t:
            alle_texte[sprache], alle_dateien[sprache], masse[sprache] = t, n, m
    if gesperrt([bekannt[q] for q in eintrag["quellen"]]):
        alle_dateien = {s: _ohne_daten(ziel, d) for s, d in alle_dateien.items()}
    meta = {
        "slug": slug,
        "name": name,
        "stand": datetime.date.today().isoformat(),
        "eingang": eingang,  # nur im Entwurf, siehe ist_aktuell
        "veroeffentlicht": None,
        **_masse(breite, hoehe, vorschau, ausschnitt),
        "masse": masse,  # abweichende Maße der Übersetzungen
        "texte": alle_texte,
        "quellen": [_quelle(bekannt[q]) for q in eintrag["quellen"]],
        "dateien": alle_dateien,
        "pruefsummen": {n: _pruefsumme(ziel / n)
                        for n in sorted({n for d in alle_dateien.values() for n in d.values()})},
    }
    _schreibe_meta(ziel, meta)
    return []


def _schreibe_meta(ordner, meta):
    (ordner / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def pruefe_stand(ordner) -> list:
    """Stimmen die Dateien eines Ordners noch mit seiner meta.json überein?"""
    meta = json.loads((ordner / "meta.json").read_text(encoding="utf-8"))
    erwartet = meta["pruefsummen"]
    vorhanden = {p.name for p in ordner.iterdir() if p.name != "meta.json"}
    probleme = [f"{ordner.name}: Datei fehlt: {n}" for n in sorted(set(erwartet) - vorhanden)]
    probleme += [f"{ordner.name}: unbekannte Datei: {n}" for n in sorted(vorhanden - set(erwartet))]
    probleme += [f"{ordner.name}: verändert: {n}" for n in sorted(vorhanden & set(erwartet))
                 if _pruefsumme(ordner / n) != erwartet[n]]
    return probleme


def uebersetze(slug: str) -> list:
    """ergänzt fehlende Sprachen; an dem, was schon veröffentlicht ist, ändert sich nichts"""
    quelle, ziel = ENTWUERFE / slug, VEROEFFENTLICHT / slug
    if not (ziel / "meta.json").exists():
        return [f"{slug}: noch nicht veröffentlicht; 'veroeffentlichen' nimmt die Übersetzung mit"]
    if not (quelle / "meta.json").exists():
        return [f"{slug}: kein Entwurf (zuerst 'website.py entwurf' ausführen)"]
    if probleme := pruefe_stand(quelle) + pruefe_stand(ziel):
        return probleme
    neu, alt = (json.loads((o / "meta.json").read_text(encoding="utf-8")) for o in (quelle, ziel))
    sprachen = [s for s in neu["texte"] if s not in alt["texte"]]
    if not sprachen:
        return [f"{slug}: der Entwurf enthält keine neue Sprache"]
    if (ziel / f"{slug}.csv").exists():
        gleich = (quelle / f"{slug}.csv").exists() and gleiche_daten(quelle / f"{slug}.csv", ziel / f"{slug}.csv")
    else:  # nur als Bild veröffentlicht: Dann muss das deutsche Bild dasselbe sein
        gleich = neu["pruefsummen"].get(f"{slug}.png") == alt["pruefsummen"].get(f"{slug}.png")
    if not gleich:
        return [f"{slug}: Zahlen weichen vom veröffentlichten Stand ab; dafür --ersetzen mit --grund"]
    for sprache in sprachen:
        alt["texte"][sprache] = neu["texte"][sprache]
        alt["dateien"][sprache] = neu["dateien"][sprache]
        alt.setdefault("masse", {})[sprache] = neu["masse"][sprache]
        for datei in set(neu["dateien"][sprache].values()) - set(alt["pruefsummen"]):
            shutil.copyfile(quelle / datei, ziel / datei)
            alt["pruefsummen"][datei] = neu["pruefsummen"][datei]
    alt["pruefsummen"] = dict(sorted(alt["pruefsummen"].items()))
    _schreibe_meta(ziel, alt)
    print(f"  übersetzt: {slug} ({', '.join(sprachen)})")
    return []


def _enthaelt_daten(meta: dict) -> bool:
    return any(n.endswith((".csv", ".svg")) for n in meta["pruefsummen"])


def veroeffentliche(slug: str, eintrag: dict, bekannt: dict, ersetzen: bool, grund: str | None = None,
                    grund_en: str | None = None, statt_letztem: bool = False) -> list:
    quelle, ziel = ENTWUERFE / slug, VEROEFFENTLICHT / slug
    if ziel.exists() and not ersetzen:
        return [f"{slug}: bereits veröffentlicht; ein neuer Stand braucht --ersetzen"]
    status = eintrag.get("status", "erster Entwurf")
    if status == "intern" or (status != "freigegeben" and not ziel.exists()):
        return [f"{slug}: nicht zur Veröffentlichung freigegeben (Stand: {status})"]
    grund = (grund or "").strip()
    if ziel.exists() and not grund:
        return [f"{slug}: Ersetzen braucht --grund \"…\" (wird auf der Website angezeigt)"]
    if not (quelle / "meta.json").exists():
        return [f"{slug}: kein Entwurf (zuerst 'website.py entwurf' ausführen)"]
    if probleme := pruefe_stand(quelle):
        return probleme
    meta = json.loads((quelle / "meta.json").read_text(encoding="utf-8"))
    meta.pop("eingang", None)
    if sorted(q["id"] for q in meta["quellen"]) != sorted(eintrag["quellen"]):
        return [f"{slug}: Entwurf passt nicht mehr zum Katalog; Entwurf neu erzeugen"]
    if (offen := gesperrt([bekannt[q] for q in eintrag["quellen"]])) and _enthaelt_daten(meta):
        return [f"{slug}: enthält Daten, die nicht frei sind ({', '.join(offen)}); Entwurf neu erzeugen"]
    heute = datetime.date.today().isoformat()
    erstmals = heute
    if ziel.exists():
        alt = json.loads((ziel / "meta.json").read_text(encoding="utf-8"))
        gruende = {SPRACHE: grund}
        if fehlt := set(alt.get("texte", {})) - set(meta.get("texte", {})):
            return [f"{slug}: Übersetzung fehlt im Entwurf, würde verschwinden: {', '.join(sorted(fehlt))}"]
        if "en" in alt.get("texte", {}):
            if not (grund_en or "").strip():
                return [f"{slug}: auch englisch veröffentlicht; Ersetzen braucht zusätzlich --grund-en \"…\""]
            gruende["en"] = grund_en.strip()
        bisher = alt.get("korrekturen", [])
        if statt_letztem:
            if not bisher:
                return [f"{slug}: --statt-letztem, aber es gibt noch keinen Eintrag"]
            bisher = bisher[:-1]
        elif bisher:
            print(f"  {slug}: schon ein Eintrag vom {bisher[-1]['datum']}; ist er noch nicht online, "
                  "mit --statt-letztem zusammenfassen")
        erstmals = alt["veroeffentlicht"]
        meta["geaendert"] = heute
        meta["korrekturen"] = bisher + [{"datum": heute, "grund": gruende}]
        shutil.rmtree(ziel)
    shutil.copytree(quelle, ziel)
    meta["veroeffentlicht"] = erstmals
    _schreibe_meta(ziel, meta)
    print(f"  veröffentlicht: {slug}")
    return []


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("befehl", choices=("entwurf", "veroeffentlichen", "uebersetzen", "pruefen"))
    parser.add_argument("slugs", nargs="*")
    parser.add_argument("--freigegebene", action="store_true",
                        help="alle in grafiken.toml freigegebenen, noch nicht veröffentlichten Grafiken")
    parser.add_argument("--ersetzen", action="store_true", help="veröffentlichten Stand überschreiben")
    parser.add_argument("--grund", help="warum der veröffentlichte Stand ersetzt wird (nur mit --ersetzen)")
    parser.add_argument("--grund-en", help="derselbe Grund auf Englisch, wenn es die Grafik englisch gibt")
    parser.add_argument("--statt-letztem", action="store_true",
                        help="letzten, noch nicht hochgeladenen Eintrag ersetzen (nur mit --ersetzen)")
    a = parser.parse_args()
    if a.statt_letztem and not a.ersetzen:
        parser.error("--statt-letztem gilt nur zusammen mit --ersetzen")
    eintraege, bekannt = katalog(), register()
    if unbekannt := [s for s in a.slugs if s not in eintraege]:
        parser.error(f"nicht im Katalog: {', '.join(unbekannt)}")

    probleme = []
    if a.befehl == "entwurf":
        neu = a.slugs or [s for s, e in eintraege.items() if not ist_aktuell(s, e, bekannt)]
        for slug in neu:
            probleme += baue_entwurf(slug, eintraege[slug], bekannt)
        if not a.slugs and ENTWUERFE.exists():  # Entwürfe, die nicht mehr im Katalog stehen
            for ordner in ENTWUERFE.iterdir():
                if ordner.name not in eintraege and (ordner / "meta.json").exists():
                    shutil.rmtree(ordner)
        if not a.slugs:  # wer einzelne Grafiken nennt, will nichts über andere wissen
            ohne = {p.stem for p in CHARTS.glob("*.png")} - {e["name"] for e in eintraege.values()}
            probleme += [f"Grafik ohne Katalogeintrag: {n}" for n in sorted(ohne)]
        sperren = {s: o for s, e in eintraege.items() if s in (a.slugs or eintraege)
                   if (o := gesperrt([bekannt[q] for q in e["quellen"] if q in bekannt]))}
        print(f"-> output/website: {len(neu)} Entwürfe gebaut" + ("" if a.slugs else f", {len(eintraege) - len(neu)} unverändert"))
        if sperren:
            print("Nur als Bild, ohne Daten (Lizenz):\n  "
                  + "\n  ".join(f"{s}: {', '.join(o)}" for s, o in sorted(sperren.items())))
    elif a.befehl == "veroeffentlichen":
        if a.freigegebene:
            if a.slugs or a.ersetzen:
                parser.error("--freigegebene steht allein")
            a.slugs = [s for s, e in eintraege.items() if e.get("status") == "freigegeben" and not (VEROEFFENTLICHT / s).exists()]
            if not a.slugs:
                print("-> nichts freigegeben")
                return
        if not a.slugs:
            parser.error("bitte die Grafiken einzeln nennen")
        for slug in a.slugs:
            probleme += veroeffentliche(slug, eintraege[slug], bekannt, a.ersetzen, a.grund, a.grund_en, a.statt_letztem)
    elif a.befehl == "uebersetzen":
        if not a.slugs:
            parser.error("bitte die Grafiken einzeln nennen")
        for slug in a.slugs:
            probleme += uebersetze(slug)
    else:
        ordner = sorted(p.parent for p in VEROEFFENTLICHT.glob("*/meta.json"))
        for o in ordner:
            probleme += pruefe_stand(o)
            meta = json.loads((o / "meta.json").read_text(encoding="utf-8"))
            if o.name not in eintraege:
                probleme.append(f"{o.name}: veröffentlicht, aber nicht im Katalog")
            offen = [q["id"] for q in meta["quellen"] if bekannt.get(q["id"], {}).get("auszuege") not in FREI]
            if offen and _enthaelt_daten(meta):
                probleme.append(f"{o.name}: Weitergabe laut Register nicht (mehr) frei: {', '.join(offen)}")
        print(f"-> {len(ordner)} veröffentlichte Grafiken geprüft")
    if probleme:
        sys.exit("\n".join(probleme))


if __name__ == "__main__":
    main()
