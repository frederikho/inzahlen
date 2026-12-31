"""Erzeugt die bereinigte PKS-Datei neu aus der Originaldatei und den
amtlichen Quellen (BKA T61 und T62, Destatis).

    python src/analysis/bereinigen.py [--ziel DATEI]

Ohne --ziel entsteht output/PKS_2025_2024_2023_bereinigt.xlsx und wird Zelle für
Zelle mit der vorhandenen Datei in data/processed verglichen. Weder die Originaldatei
noch eine vorhandene Datei wird überschrieben (außer einer früheren Ausgabe
dieses Skripts unter output/).

Vorgehen:
  1. Originaldatei prüfen (innere Stimmigkeit, Abgleich mit BKA und Destatis)
  2. Bevölkerung neu setzen, sechs Staaten ergänzen, Fallzahlen aus T62
  3. Excel-Datei mit Formeln und Dokumentationsblatt schreiben
  4. Formeln mit LibreOffice neu berechnen und mit Python vergleichen
  5. mit der vorhandenen Datei vergleichen
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path
from types import SimpleNamespace

import openpyxl
import pandas as pd

import bereinigung_dokument as dokument
import quellen_destatis
from download import hole
from pfade import OUTPUT, PKS_DATEIEN, PROJEKT

JAHRE = (2025, 2024, 2023)
SCHWELLE = 20            # „kleine Fallzahl“, in der Excel-Datei änderbar
MINDESTBEVOELKERUNG = 10_000
DELIKTE = [("Raub", "210000"), ("Straftaten gegen das Leben", "000000"), ("Körperverletzung", "220000"),
           ("Gefährliche Körperverletzung", "222000"), ("Sexualdelikte", "110000")]
# in der Originaldatei fehlend: Name in der Tabelle -> Name bei Destatis
NEUE = {"Russische Föderation": "Russische Foederation", "Moldau": "Moldau", "Montenegro": "Montenegro",
        "Belarus": "Belarus", "Venezuela": "Venezuela", "Sudan": "Sudan (mit und ohne Suedsudan)"}
AZR_NAMEN = {"Ausländer": "Insgesamt", "Großbritannien/Nordirland": "Vereinigtes Koenigreich",
             "USA": "Vereinigte Staaten", "Tschechische Republik": "Tschechien", "Cote d'Ivoire": "Côte d'Ivoire",
             "Ägypten": "Aegypten", "Äthiopien": "Aethiopien", "Türkei": "Tuerkei", "Rumänien": "Rumaenien",
             "Dänemark": "Daenemark", "Österreich": "Oesterreich", **NEUE}


def erwarte(bedingung, meldung):
    if not bedingung:
        raise SystemExit(f"Prüfung fehlgeschlagen: {meldung}")


# ---------- Quellen ----------
def lies_azr(jahr):
    """Destatis, ausländische Bevölkerung: Name -> (Anzahl, Schlüssel)"""
    pfad = hole(quellen_destatis.AZR_URL.format(jj=str(jahr)[2:]), f"destatis_azr_{jahr}.xlsx")
    mappe = openpyxl.load_workbook(pfad, read_only=True)
    zeilen = list(mappe["csv-12521-10"].iter_rows(values_only=True))[1:]
    return {str(z[4]).strip().replace("_", " "): (z[6], str(z[5]).strip()) for z in zeilen if z[4]}


def lies_t62(jahr):
    pfad = hole(dokument.T62_URL.format(jahr=jahr), f"bka_t62_{jahr}.xlsx")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        t = pd.read_excel(pfad, header=4, dtype=str)
    t.columns = [str(c).strip() for c in t.columns]
    return t.set_index("Schlüssel")


def t62_spalte(land, tabelle):
    name = {"Ausländer": "Nichtdeutsche insgesamt", "Belarus": "Weißrussland (Belarus)",
            "Sudan": "Sudan (ohne Südsudan)"}.get(land, land)
    if name == "Äthiopien" and name not in tabelle.columns:
        name = "Athiopien"      # Schreibfehler in der Quelle
    return name


def lies_t61():
    """Je Delikt: nichtdeutsche Verdächtige, ohne Aufenthalt, unerlaubt, Anteil beider"""
    pfad = hole(dokument.T61_URL, "bka_t61_2025.xlsx")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        zeilen = list(openpyxl.load_workbook(pfad, read_only=True).worksheets[0].iter_rows(values_only=True))
    ergebnis = []
    for name, schluessel in DELIKTE:
        z = next(z for z in zeilen if z[0] == schluessel and z[2] == "X")
        ergebnis.append([name, z[4], z[6], z[7], (z[6] + z[7]) / z[4]])
    return ergebnis


# ---------- Prüfung der Originaldatei (Schritte 1 bis 5 der Dokumentation) ----------
def pruefe_original(original, azr, t62, deutsche):
    raten = bevoelkerung = bevoelkerungszeilen = maskiert = unmaskiert = 0
    abweichend = set()
    for jahr in JAHRE:
        blatt = original[str(jahr)]
        erwarte(not blatt.Land.duplicated().any(), f"{jahr}: Länder doppelt")
        erwarte(blatt.notna().all().all(), f"{jahr}: fehlende Werte")
        blatt = blatt.set_index("Land")
        for land, zeile in blatt.iterrows():
            if land != "Deutschland":
                bevoelkerungszeilen += 1
                if zeile["Bevölkerung"] == azr[jahr][AZR_NAMEN.get(land, land)][0]:
                    bevoelkerung += 1
                else:
                    abweichend.add(land)
            erwarte(zeile["Gefährliche Körperverletzung – Rate"] <= zeile["Körperverletzung – Rate"] + 1e-9,
                    f"{jahr} {land}: gefährliche KV größer als KV")
            for delikt, schluessel in DELIKTE:
                rate = zeile[f"{delikt} – Rate"]
                tv = int(float(t62[jahr].loc[schluessel, t62_spalte(land, t62[jahr])]))
                erwarte(abs(rate - tv / zeile["Bevölkerung"] * 1e5) <= 0.00501,
                        f"{jahr} {land} {delikt}: Rate passt nicht zu T62")
                raten += 1
                if land == "Deutschland":
                    continue
                deutsch = blatt.loc["Deutschland", f"{delikt} – Rate"]
                abweichung = zeile[f"{delikt} – Abweichung ggü. Deutschland"]
                if str(abweichung) == "n < 5":
                    erwarte(1 <= tv <= 4 and rate > deutsch, f"{jahr} {land} {delikt}: „n < 5“ anders als beschrieben")
                    maskiert += 1
                else:
                    # aus den ungerundeten Raten: die gerundeten reichen bei kleinen Nennern nicht
                    genau = (tv / zeile["Bevölkerung"]) / (
                        int(float(t62[jahr].loc[schluessel, "Deutschland"])) / blatt.loc["Deutschland", "Bevölkerung"]) - 1
                    erwarte(abs(float(abweichung) - genau) <= 0.00501,
                            f"{jahr} {land} {delikt}: Abweichung falsch ({abweichung} statt {genau:.4f})")
                    if 1 <= tv <= 4:
                        erwarte(rate <= deutsch + 0.01, f"{jahr} {land} {delikt}: „n < 5“ fehlt")
                        unmaskiert += 1
    erwartet = {"Raten": (raten, 1300), "Ausländerzeilen exakt": (bevoelkerung, 251),
                "Ausländerzeilen": (bevoelkerungszeilen, 257), "„n < 5“": (maskiert, 75),
                "1–4 Verdächtige ohne „n < 5“": (unmaskiert, 69)}
    for name, (ist, soll) in erwartet.items():
        erwarte(ist == soll, f"{name}: {ist} statt {soll} – Dokumentationstext anpassen")
    erwarte(abweichend == {"Serbien", "Schweiz"}, f"Bevölkerung abweichend: {sorted(abweichend)}")
    erwarte(deutsche[2023] != original["2023"].set_index("Land").loc["Deutschland", "Bevölkerung"],
            "Deutsche 2023 stimmen schon überein")
    print(f"Originaldatei geprüft: {raten} Raten passen zu T62, {bevoelkerung} von {bevoelkerungszeilen} "
          "Ausländerzeilen exakt")


# ---------- Rechnen ----------
def rechne():
    original = pd.read_excel(PKS_DATEIEN["original"], sheet_name=None)
    azr = {j: lies_azr(j) for j in JAHRE}
    t62 = {j: lies_t62(j) for j in JAHRE}
    zeitreihe = quellen_destatis.zeitreihe(max(JAHRE))
    zeitreihe = zeitreihe[zeitreihe.alter.astype(str) == "insgesamt"].set_index(["jahr", "gruppe"]).anzahl
    deutsche = {j: int(zeitreihe[j, "deutsch"]) for j in JAHRE}
    pruefe_original(original, azr, t62, deutsche)

    daten = {}
    for jahr in JAHRE:
        alt = original[str(jahr)].set_index("Land")
        laender = list(alt.index) + list(NEUE)
        # Auswahlregel: alle Staaten mit mindestens 10.000 Personen im Register
        regel = {n for n, (v, k) in azr[jahr].items()
                 if k[:1].isdigit() and isinstance(v, int) and v >= MINDESTBEVOELKERUNG}
        vorhanden = {AZR_NAMEN.get(x, x) for x in laender if x not in ("Deutschland", "Ausländer")}
        erwarte(regel == vorhanden, f"{jahr}: Länderauswahl weicht ab: {regel ^ vorhanden}")
        zeilen = []
        for land in laender:
            bev = deutsche[jahr] if land == "Deutschland" else azr[jahr][AZR_NAMEN.get(land, land)][0]
            tv = [int(float(t62[jahr].loc[k, t62_spalte(land, t62[jahr])])) for _, k in DELIKTE]
            hinweise = []
            if land in NEUE:
                hinweise.append("neu ergänzt")
            elif bev != alt.loc[land, "Bevölkerung"]:
                hinweise.append(f"Bevölkerung korrigiert (vorher {int(alt.loc[land, 'Bevölkerung'])})")
            if land == "Sudan":
                hinweise.append("Bevölkerung: AZR-Schlüssel 276+277; Tatverdächtige: nur 277")
            if land == "Serbien":
                hinweise.append("Bevölkerung: AZR-Schlüssel 133+170; Tatverdächtige: nur 170")
            zeilen.append(dict(land=land, pop=int(bev), tv=tv, rate=[n / bev * 1e5 for n in tv],
                               note="; ".join(hinweise)))
        de = next(z for z in zeilen if z["land"] == "Deutschland")
        for z in zeilen:
            z["dev"] = [a / b - 1 for a, b in zip(z["rate"], de["rate"])]
        zeilen.sort(key=lambda z: -z["rate"][2])      # Körperverletzung absteigend
        daten[jahr] = zeilen

    geaendert, neu, maskiert, statistik = vergleiche_mit_original(original, daten)

    def zeile(jahr, land):
        return next(z for z in daten[jahr] if z["land"] == land)

    ausl, de = zeile(2025, "Ausländer"), zeile(2025, "Deutschland")
    fortschreibung = int(zeitreihe[2025, "nichtdeutsch"])
    empfindlichkeit = [[name, round(ausl["rate"][i] / de["rate"][i], 2),
                        round(ausl["rate"][i] / de["rate"][i] * ausl["pop"] / fortschreibung, 2)]
                       for i, (name, _) in enumerate(DELIKTE)]
    stichtag = []
    for jahr in (2024, 2025):
        aenderung = sorted((z["pop"] / azr[jahr - 1][AZR_NAMEN.get(z["land"], z["land"])][0] - 1, z["land"])
                           for z in daten[jahr] if z["land"] not in ("Deutschland", "Ausländer"))
        gesamt = zeile(jahr, "Ausländer")["pop"] / azr[jahr - 1]["Insgesamt"][0] - 1
        stichtag.append([jahr, gesamt, aenderung[0][1], aenderung[0][0], aenderung[-1][1], aenderung[-1][0]])

    return SimpleNamespace(
        schwelle=SCHWELLE, jahre=JAHRE, delikte=DELIKTE, neue=NEUE, daten=daten, statistik=statistik,
        geaendert=geaendert, neu=neu, maskiert=maskiert, empfindlichkeit=empfindlichkeit, stichtag=stichtag,
        nicht_ansaessig=lies_t61(), bezeichnung={k: t62[2025].loc[k, "Straftat"].strip() for _, k in DELIKTE})


def vergleiche_mit_original(original, daten):
    geaendert, neu, maskiert, statistik = [], [], [], {}
    for jahr in JAHRE:
        alt = original[str(jahr)].set_index("Land")
        s = dict(rs=0, rc=0, ds=0, dc=0)     # Raten/Abweichungen: gleich (s) oder geändert (c)
        for z in daten[jahr]:
            land = z["land"]
            if land in NEUE:
                neu.append([jahr, land, z["pop"]] + [round(v, 2) for v in z["rate"]])
                continue
            for i, (delikt, _) in enumerate(DELIKTE):
                rate_alt = alt.loc[land, f"{delikt} – Rate"]
                abw_alt = alt.loc[land, f"{delikt} – Abweichung ggü. Deutschland"]
                gleich = abs(z["rate"][i] - rate_alt) <= 0.00501
                s["rs" if gleich else "rc"] += 1
                if not gleich:
                    geaendert.append([jahr, land, delikt, int(alt.loc[land, "Bevölkerung"]), z["pop"],
                                      float(rate_alt), round(z["rate"][i], 2)])
                if str(abw_alt) == "n < 5":
                    maskiert.append([jahr, land, delikt, z["tv"][i], round(z["rate"][i], 2), round(z["dev"][i], 2)])
                else:
                    gleich_abw = abs(z["dev"][i] - float(abw_alt)) <= 0.00501
                    s["ds" if gleich_abw else "dc"] += 1
                    # Abweichungen dürfen sich nur durch geänderte Bevölkerung ändern
                    erwarte(gleich_abw or z["pop"] != alt.loc[land, "Bevölkerung"] or jahr == 2023,
                            f"{jahr} {land}: Abweichung unerwartet geändert")
                if z["pop"] == alt.loc[land, "Bevölkerung"]:
                    erwarte(gleich, f"{jahr} {land}: Rate unerwartet geändert")
        statistik[jahr] = s
    return geaendert, neu, maskiert, statistik


# ---------- Kontrolle der erzeugten Datei ----------
def pruefe_formeln(datei, ergebnis):
    """Lässt LibreOffice eine Kopie ohne gespeicherte Ergebnisse neu berechnen."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        print("LibreOffice fehlt: Formeln nicht nachgerechnet")
        return
    with tempfile.TemporaryDirectory() as ordner:
        ordner = Path(ordner)
        ein, aus = ordner / "ein", ordner / "aus"
        ein.mkdir()
        openpyxl.load_workbook(datei).save(ein / "x.xlsx")     # verwirft gespeicherte Ergebnisse
        subprocess.run([soffice, f"-env:UserInstallation=file://{ordner}/profil", "--headless", "--convert-to",
                        "xlsx", "--outdir", str(aus), str(ein / "x.xlsx")], check=True, capture_output=True,
                       timeout=300)
        mappe = openpyxl.load_workbook(aus / "x.xlsx", data_only=True)
    anzahl = 0
    for jahr, zeilen in ergebnis.daten.items():
        blatt = mappe[str(jahr)]
        for i, z in enumerate(zeilen, 2):
            erwarte(blatt.cell(i, 1).value == z["land"], f"{jahr} Zeile {i}: falsches Land")
            for j in range(len(DELIKTE)):
                soll = [z["tv"][j], z["rate"][j], z["dev"][j], "ja" if z["tv"][j] < SCHWELLE else ""]
                for k, wert in enumerate(soll):
                    ist = blatt.cell(i, 3 + 4 * j + k).value
                    passt = (ist or "") == wert if k == 3 else ist is not None and abs(ist - wert) < 1e-6
                    erwarte(passt, f"{jahr} {z['land']}: Formel ergibt {ist!r} statt {wert!r}")
                    anzahl += 1
    print(f"Formeln mit LibreOffice nachgerechnet: {anzahl} Zellen stimmen")


def unterschiede(neu, vorhanden):
    """Zellweiser Vergleich: Inhalt, Formeln, gespeicherte Ergebnisse, Zahlenformat, verbundene Zellen"""
    funde = {}      # Zelle -> Beschreibung
    for nur_werte in (False, True):
        a, b = (openpyxl.load_workbook(p, data_only=nur_werte) for p in (neu, vorhanden))
        if a.sheetnames != b.sheetnames:
            return [f"Blätter: {a.sheetnames} / {b.sheetnames}"]
        for name in a.sheetnames:
            x, y = a[name], b[name]
            for zeile in range(1, max(x.max_row, y.max_row) + 1):
                for spalte in range(1, max(x.max_column, y.max_column) + 1):
                    p, q = x.cell(zeile, spalte), y.cell(zeile, spalte)
                    gleich = p.value == q.value
                    if isinstance(p.value, float) and isinstance(q.value, (int, float)):
                        gleich = abs(p.value - q.value) <= 1e-9 * max(1, abs(q.value))
                    if not gleich or p.number_format != q.number_format:
                        funde.setdefault(f"{name}!{p.coordinate}", f"neu {p.value!r} / vorhanden {q.value!r}")
            if not nur_werte and {str(r) for r in x.merged_cells.ranges} != {str(r) for r in y.merged_cells.ranges}:
                funde[name] = "verbundene Zellen verschieden"
    return [f"{zelle}: {text}" for zelle, text in funde.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--ziel", type=Path, default=OUTPUT / PKS_DATEIEN["bereinigt"].name)
    ziel = parser.parse_args().ziel.resolve()
    vorgabe = (OUTPUT / PKS_DATEIEN["bereinigt"].name).resolve()
    if ziel.exists() and ziel != vorgabe:
        parser.error(f"{ziel} existiert bereits und wird nicht überschrieben")

    ergebnis = rechne()
    ziel.parent.mkdir(parents=True, exist_ok=True)
    dokument.schreibe(ziel, ergebnis)
    print(f"geschrieben: {ziel.relative_to(PROJEKT) if ziel.is_relative_to(PROJEKT) else ziel}")
    pruefe_formeln(ziel, ergebnis)

    vorhanden = PKS_DATEIEN["bereinigt"]
    if vorhanden.exists() and vorhanden.resolve() != ziel:
        if funde := unterschiede(ziel, vorhanden):
            print(f"{len(funde)} Unterschiede zu {vorhanden.name}:")
            print("\n".join(funde[:40]))
            sys.exit(1)
        print(f"Zellweiser Vergleich mit {vorhanden.name}: keine Unterschiede")


if __name__ == "__main__":
    main()
