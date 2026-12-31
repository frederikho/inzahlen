"""Historische Kriminalität: Verurteilte im Kaiserreich (Ausländer und Deutsche, vier
Straftaten), Tötungsrate seit 1873; dieselben vier Straftaten seit 2007.

Die Zahlen der Reichsstatistik sind am Scan gelesen und von Hand übertragen. Geprüft
wird rechnerisch: Der Ausländeranteil an der Bevölkerung muss dem amtlich gedruckten
entsprechen. Ist `pdftotext` installiert, wird zusätzlich geprüft, ob die Zahlen in
der Texterkennung der Scans stehen; was sie nicht lesbar liefert, wird genannt.
"""
import re
import shutil
import subprocess
import warnings
import zipfile

import openpyxl
import pandas as pd

import quellen_strafverfolgung as strafverfolgung
from download import hole
from pfade import CACHE, PROCESSED

_MANNHEIM = "https://digi.bib.uni-mannheim.de/fileadmin"
JAHRBUCH_1939 = (f"{_MANNHEIM}/statjahrb/514401303_1939/pdf/514401303_0677.pdf", "reichsstatistik_jahrbuch_1939_s625.pdf")
JAHRBUCH_1914 = (f"{_MANNHEIM}/statjahrb/514401303_1914/pdf/514401303_0039.pdf", "reichsstatistik_jahrbuch_1914_s2.pdf")
BAND_451 = (f"{_MANNHEIM}/gv/364900261_19330451/pdf/364900261_0510.pdf", "reichsstatistik_band451_auslaender.pdf")
OWID = ("https://ourworldindata.org/grapher/homicide-rates-across-western-europe.csv", "owid_toetungsraten_lang.csv")
DEUTSCHLAND_IN_DATEN = ("https://ndownloader.figshare.com/files/39324185", "deutschland_in_daten_1834-2018.zip")
_WHO = "https://cdn.who.int/media/docs/default-source/world-health-data-platform/mortality-raw-data"
WHO_WESTDEUTSCHLAND = 4100
# 1932, ganzes Reich: 901 Männer und 485 Frauen (Jahrbuch 1934, S. 42 f.); 2,1 gilt für 64,5 bis 67,6 Millionen Einwohner
MORD_1932 = (f"{_MANNHEIM}/statjahrb/514401303_1934/pdf/514401303_0090.pdf", "reichsstatistik_jahrbuch_1934_s42.pdf")
MORD_1932_FRAUEN = (f"{_MANNHEIM}/statjahrb/514401303_1934/pdf/514401303_0091.pdf", "reichsstatistik_jahrbuch_1934_s43.pdf")
RATE_1932 = 2.1

# Jahrbücher mit den Todesursachen: 1936 S. 52 f., 56 f. (für 1934), 1937 S. 54 f. (1935), 1938 S. 58 f. (1936),
# 1941/42 S. 84 f., 88 f. (1939); Jahrbuch der Bundesrepublik 1952 S. 13 (Einwohner 1935 und 1936)
JAHRBUECHER_TODESURSACHEN = [(f"{_MANNHEIM}/statjahrb/514401303_{jahr}/pdf/514401303_{bild}.pdf",
                              f"reichsstatistik_jahrbuch_{jahr}_s{seite}.pdf")
                             for jahr, bild, seite in (
                                 (1936, "0105", 52), (1936, "0106", 53), (1936, "0109", 56), (1936, "0110", 57),
                                 (1937, "0105", 54), (1937, "0106", 55), (1938, "0110", 58), (1938, "0111", 59),
                                 (1941, "0136", 84), (1941, "0137", 85), (1941, "0140", 88), (1941, "0141", 89))]
JAHRBUCH_BRD_1952 = (f"{_MANNHEIM}/statjahrb/514402342_1952/pdf/514402342_0044.pdf", "statistik_brd_jahrbuch_1952_s13.pdf")
_STAT_BRD = "https://www.statistischebibliothek.de/mir/servlets/MCRFileNodeServlet"
STATISTIK_BRD = [(f"{_STAT_BRD}/DEHeft_derivate_00064814/StatBRD_61.pdf", "statistik_brd_band_61.pdf"),
                 (f"{_STAT_BRD}/DEHeft_derivate_00064815/StatBRD_74.pdf", "statistik_brd_band_74.pdf")]
# Jahr: Opfer von Mord und Totschlag, Männer und Frauen; Einwohner. Wo keine Einwohnerzahl zum selben Gebiet gedruckt ist,
# folgt sie aus Gestorbenen und gedruckter Sterbeziffer je 10.000 derselben Tabelle
GETOETETE_NS_ZEIT = {
    1933: (849, 449, 1e4 * 729499 / 111.61),  # Band 74, S. 46 und 48
    1934: (531, 397, 1e4 * (362884 / 113.8 + 354073 / 105.1)),
    1935: (479, 375, 66871e3),
    1936: (428, 357, 67349e3),
    1938: (379, 332, 1e4 * 799220 / 116.58),  # Band 74, S. 46 und 48
    1939: (402, 343, 1e4 * (515707 / 133.0 + 487863 / 120.1)),  # mit Österreich und Sudetenland
}
GETOETETE_NACH_1945 = {  # 1946 bis 1948: Band 61, S. 54 bis 57, 1946 und 1947 ohne Rheinland-Pfalz und Baden; dann Band 74, S. 21 und 47
    1946: (790, 376, 1e4 * 481764 / 122.33),
    1947: (336, 217, 1e4 * 474337 / 114.87),
    1948: (363, 228, 46356.3e3),
    1949: (309, 235, 47119.6e3),
    1950: (279, 208, 47674.4e3),
    1951: (292, 204, 48117.5e3),
}
# gedruckte Raten je 10.000, auf zwei Stellen gerundet
GEDRUCKTE_RATEN = {1933: 0.20, 1938: 0.10, 1946: 0.30, 1947: 0.13, 1948: 0.13, 1949: 0.12, 1950: 0.10}

# Jahr: Verurteilte, davon Ausländer (Jahrbuch 1939/40, S. 625); Einwohner in 1.000 (Jahrbuch 1914, S. 2);
#       Ausländer, ihr gedruckter Anteil in % (Statistik des Deutschen Reichs, Band 451, Heft 4, S. 4 und 6)
VOLKSZAEHLUNGEN = {
    1885: (325122, 3722, 46858, 372792, 0.8),
    1890: (362163, 4495, 49428, 433254, 0.88),
    1895: (436319, 5648, 52280, 486190, 0.93),
    1900: (456479, 8684, 56367, 778698, 1.38),
    1905: (508102, 12776, 60641, 1028560, 1.7),
    1910: (538225, 15786, 64926, 1259873, 1.94),
}


# Jahrbücher mit den Verurteilten nach Straftat: 1903 S. 206 f. (1882–1901), 1908 S. 258 f. (1902–1906), 1914 S. 332 f. (1907–1912)
JAHRBUECHER_STRAFTATEN = [(f"{_MANNHEIM}/statjahrb/514401303_{jahr}/pdf/514401303_{bild}.pdf",
                           f"reichsstatistik_jahrbuch_{jahr}_s{seite}.pdf")
                          for jahr, bild, seite in ((1903, "0215", 206), (1903, "0216", 207), (1908, "0293", 258),
                                                    (1908, "0294", 259), (1914, "0369", 332), (1914, "0370", 333))]
STRAFTATEN = ["gefaehrliche_koerperverletzung", "urkundenfaelschung", "betrug", "sachbeschaedigung"]
# Jahr: alle Verurteilten, davon je 100.000 strafmündige Zivilpersonen (Jahrbuch 1939/40, S. 625); Verurteilte je Straftat
KAISERREICH = {
    1882: (315849, 996, 38291, 2899, 11969, 11639),
    1883: (314096, 984, 40933, 2933, 12387, 11153),
    1884: (328492, 1025, 48118, 2973, 12690, 12379),
    1885: (325122, 1006, 51449, 2895, 12618, 12812),
    1886: (333420, 1020, 53759, 2948, 13609, 12798),
    1887: (336189, 1020, 55821, 3130, 14560, 13099),
    1888: (329244, 984, 55223, 3119, 14978, 12239),
    1889: (349961, 1030, 57191, 3430, 16848, 12880),
    1890: (362163, 1049, 60948, 3631, 17364, 13959),
    1891: (373240, 1073, 61896, 3856, 18949, 13839),
    1892: (403592, 1149, 65666, 4265, 20711, 14768),
    1893: (411118, 1158, 72919, 4387, 20583, 15969),
    1894: (428554, 1195, 77401, 4517, 21923, 16719),
    1895: (436319, 1200, 80096, 4758, 22392, 16258),
    1896: (439664, 1197, 85032, 4556, 21775, 17485),
    1897: (447925, 1204, 86624, 4820, 23075, 17486),
    1898: (461506, 1219, 90826, 4911, 24198, 18213),
    1899: (463076, 1201, 94657, 5189, 24169, 18858),
    1900: (456479, 1164, 93079, 4963, 23374, 18261),
    1901: (484262, 1223, 98110, 5356, 25255, 19077),
    1902: (499000, 1246, 97376, 5817, 26634, 19721),
    1903: (492468, 1208, 96177, 5882, 26234, 19543),
    1904: (505158, 1218, 98985, 5788, 25803, 19496),
    1905: (508102, 1205, 97673, 5747, 25827, 20051),
    1906: (524113, 1229, 97943, 6123, 26242, 20362),
    1907: (520787, 1207, 94471, 6272, 26234, 19919),
    1908: (540083, 1230, 97235, 6496, 26584, 19865),
    1909: (536603, 1202, 93175, 6772, 27881, 19579),
    1910: (538225, 1184, 92193, 7243, 28507, 19492),
    1911: (544861, 1180, 90881, 7451, 28922, 18895),
    1912: (573976, 1225, 96848, 7974, 30086, 19934),
}
# Für diese Jahre stehen Verurteilte und Rate auch in den Straftatentabellen selbst; daraus folgt der genauere Nenner
NENNER = {1882: (329968, 1040), 1901: (497310, 1256), 1906: (533767, 1252), 1912: (581185, 1239)}
# gedruckt: Mittel 1882–1891 und 1892–1901; Raten der gefährlichen Körperverletzung und Sachbeschädigung 1882–1901, aller vier 1906 und 1912
MITTEL = {1882: (52363, 3181, 14597, 12680), 1892: (84441, 4772, 22746, 17309)}
RATEN_KV = [121, 128, 150, 159, 165, 169, 165, 168, 177, 178, 187, 205, 216, 220, 231, 233, 240, 245, 237, 248]
RATEN_SACH = [37, 35, 39, 40, 39, 40, 37, 38, 40, 40, 42, 45, 47, 45, 48, 47, 48, 49, 47, 48]
RATEN = {1906: (230, 14, 62, 48), 1912: (206, 17, 64, 42)}

# Fachserie 10 Reihe 3, Strafverfolgung: Jahresbände (PDF). Ab 2007 für ganz Deutschland; ab 2022 Excel-Berichte
_BIBLIOTHEK = "https://www.statistischebibliothek.de/mir/servlets/MCRFileNodeServlet/"
_DESTATIS = "https://www.destatis.de/GPStatistik/servlets/MCRFileNodeServlet/"
BAENDE = {
    2007: _DESTATIS + "DEHeft_derivate_00006766/2100300077004.pdf",
    2008: _DESTATIS + "DEHeft_derivate_00006767/2100300087004.pdf",
    2009: _BIBLIOTHEK + "DEHeft_derivate_00006768/2100300097004.pdf",
    2010: _BIBLIOTHEK + "DEHeft_derivate_00101641/2100300107004.pdf",
    2011: _BIBLIOTHEK + "DEHeft_derivate_00010112/2100300117004.pdf",
    2012: _DESTATIS + "DEHeft_derivate_00012444/2100300127004.pdf",
    2013: _BIBLIOTHEK + "DEHeft_derivate_00101643/2100300137004.pdf",
    2014: _BIBLIOTHEK + "DEHeft_derivate_00101645/2100300147004.pdf",
    2015: _BIBLIOTHEK + "DEHeft_derivate_00101647/2100300157004.pdf",
    2016: _BIBLIOTHEK + "DEHeft_derivate_00034869/2100300167004.pdf",
    2017: _BIBLIOTHEK + "DEHeft_derivate_00040937/2100300177004.pdf",
    2018: _BIBLIOTHEK + "DEHeft_derivate_00058751/FS10_R3_2018_Shop.pdf",
    2019: _BIBLIOTHEK + "DEHeft_derivate_00062210/FS10_R3_2019.pdf",
    2020: _BIBLIOTHEK + "DEHeft_derivate_00064300/2100300207004_korr19012022.pdf",
    2021: _BIBLIOTHEK + "DEHeft_derivate_00074064/2100300217004.pdf",
}
BERICHTE = {2022: _BIBLIOTHEK + "DEHeft_derivate_00089452/2100300227005_SB.xlsx"} | strafverfolgung.DATEIEN
# Kennung in Tabelle 2.4 der Bände und 24311-10 der Berichte. Sachbeschädigung (§§ 303–305a) steht nur in der
# Langfassung, in den Berichten also in 24311-11
PARAGRAFEN = {"gefaehrliche_koerperverletzung": r"224 Abs\. ?1", "urkundenfaelschung": r"267-28[12]", "betrug": "263",
              "sachbeschaedigung": "303-305a"}


def _text(pdf) -> str:
    return re.sub(r"[^\d]", "", subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True,
                                                check=True).stdout)


def auslaender_kaiserreich() -> pd.DataFrame:
    dateien = {name: hole(*quelle) for name, quelle in
               (("jahrbuch_1939", JAHRBUCH_1939), ("jahrbuch_1914", JAHRBUCH_1914), ("band_451", BAND_451))}
    t = pd.DataFrame.from_dict(VOLKSZAEHLUNGEN, orient="index", columns=[
        "verurteilte", "verurteilte_auslaender", "einwohner", "auslaender", "anteil_gedruckt"]).rename_axis("jahr")
    if shutil.which("pdftotext"):
        fundort = {"verurteilte": "jahrbuch_1939", "verurteilte_auslaender": "jahrbuch_1939",
                   "einwohner": "jahrbuch_1914", "auslaender": "band_451"}
        fehlend = [f"{jahr} {spalte} {t[spalte][jahr]}" for spalte, quelle in fundort.items()
                   for text in [_text(dateien[quelle])] for jahr in t.index if str(t[spalte][jahr]) not in text]
        if fehlend:
            print(f"  nicht in der Texterkennung, nur am Scan gelesen: {'; '.join(fehlend)}")
    else:
        print("  pdftotext fehlt: übertragene Zahlen nicht gegen die Scans geprüft")
    t["einwohner"] *= 1000
    if not ((100 * t.auslaender / t.einwohner - t.anteil_gedruckt).abs() < .0051).all():
        raise ValueError("Ausländeranteil weicht vom amtlich gedruckten ab")
    return t.drop(columns="anteil_gedruckt").reset_index()


def _who_westdeutschland() -> pd.Series:
    """Mord und Totschlag (Ursache A149 der ICD-7) je 100.000 Einwohner aus den Rohdaten der WHO"""
    tote = pd.read_csv(hole(f"{_WHO}/morticd07.zip", "who_morticd07.zip", ordner=CACHE), compression="zip",
                       dtype={"Cause": str, "List": str}, low_memory=False)
    menschen = pd.read_csv(hole(f"{_WHO}/mort_pop.zip", "who_mort_pop.zip", ordner=CACHE), compression="zip", low_memory=False)
    tote = tote[(tote.Country == WHO_WESTDEUTSCHLAND) & (tote.Cause == "A149")].groupby("Year").Deaths1.sum()
    menschen = menschen[(menschen.Country == WHO_WESTDEUTSCHLAND) & menschen.Year.isin(tote.index)].groupby("Year").Pop1.sum()
    return 1e5 * tote / menschen


def toetungsrate() -> pd.DataFrame:
    """Opfer von Mord und Totschlag laut Todesursachenstatistik: bis 2017 Oberwittler in Rahlf (Hg.), Deutschland in
    Daten, Tabelle K09.3, Reihe x0439; 1932 bis 1951 amtliche Bände (1937 und 1940
    bis 1945 fehlen); 1952 bis 1959 und ab 2018 WHO Mortality Database"""
    with zipfile.ZipFile(hole(*DEUTSCHLAND_IN_DATEN)) as archiv:
        name = next(n for n in archiv.namelist() if n.endswith("K09-03_KRIM.xls"))
        with archiv.open(name) as datei:
            roh = pd.read_excel(datei, sheet_name="daten", header=None)
    zeile = roh.index[(roh == "x0439").any(axis=1)][0]
    spalten = roh.columns[roh.loc[zeile] == "x0439"]
    jahr = pd.to_numeric(roh[0], errors="coerce")
    teile = []
    for spalte, gebiet in zip(spalten, ("Preußen", "Westdeutschland", "Deutschland"), strict=True):
        rate = pd.to_numeric(roh[spalte].where(jahr.notna()), errors="coerce")
        teile.append(pd.DataFrame({"jahr": jahr, "getoetete_je_100000": rate, "gebiet": gebiet}).dropna())
    t = pd.concat(teile).assign(quelle="Oberwittler, Deutschland in Daten")
    t["jahr"] = t.jahr.astype(int)
    if list(t.jahr) != [*range(1873, 1932), *range(1960, 2018)] or not t.getoetete_je_100000.between(0.3, 4).all():
        raise ValueError("Tötungsrate: unerwarteter Aufbau")
    who = pd.read_csv(hole(*OWID))
    who.columns = ["land", "code", "jahr", "getoetete_je_100000"]
    who = who[(who.land == "Germany") & (who.jahr >= 1990)].set_index("jahr").getoetete_je_100000
    if (who - t.set_index("jahr").getoetete_je_100000).abs().max() > 0.06:
        raise ValueError("Tötungsrate: Die beiden Quellen passen ab 1990 nicht zusammen")
    neu = who[who.index > t.jahr.max()].reset_index().assign(gebiet="Deutschland", quelle="WHO Mortality Database")
    for seite in (MORD_1932, MORD_1932_FRAUEN):  # am Scan gelesen; hier nur geladen und protokolliert
        hole(*seite)
    reich = pd.DataFrame([{"jahr": 1932, "getoetete_je_100000": RATE_1932, "gebiet": "Deutsches Reich",
                           "quelle": "Statistisches Jahrbuch für das Deutsche Reich 1934"}])
    for quelle in (*JAHRBUECHER_TODESURSACHEN, JAHRBUCH_BRD_1952):  # am Scan gelesen
        hole(*quelle)
    for quelle in STATISTIK_BRD:
        hole(*quelle, ordner=CACHE)
    amtlich = pd.DataFrame(
        [{"jahr": jahr, "getoetete_je_100000": 1e5 * (maenner + frauen) / einwohner, "gebiet": gebiet, "quelle": quelle}
         for werte, gebiet, quelle in (
             (GETOETETE_NS_ZEIT, "Deutsches Reich", "Statistische Jahrbücher; Statistik der Bundesrepublik Deutschland"),
             (GETOETETE_NACH_1945, "Westdeutschland", "Statistik der Bundesrepublik Deutschland"))
         for jahr, (maenner, frauen, einwohner) in werte.items()])
    amtlich.loc[amtlich.jahr == 1939, "gebiet"] = "Deutsches Reich mit Österreich und Sudetenland"
    raten = amtlich.set_index("jahr").getoetete_je_100000
    if any(abs(raten[jahr] / 10 - gedruckt) > 0.0051 for jahr, gedruckt in GEDRUCKTE_RATEN.items()):
        raise ValueError("Tötungsrate: Werte 1933 bis 1951 weichen von den gedruckten Raten ab")
    west = _who_westdeutschland()
    if (west - t.set_index("jahr").getoetete_je_100000).abs().max() > 0.06 or not {*range(1952, 1960)} <= {*west.index}:
        raise ValueError("Tötungsrate: WHO-Werte für Westdeutschland passen ab 1960 nicht zur Reihe")
    west = west.loc[1952:1959].rename_axis("jahr").rename("getoetete_je_100000").reset_index()
    west = west.assign(gebiet="Westdeutschland", quelle="WHO Mortality Database")
    return pd.concat([t, reich, amtlich, west, neu]).sort_values("jahr", ignore_index=True)


def straftaten_kaiserreich() -> pd.DataFrame:
    for quelle in (JAHRBUCH_1939, *JAHRBUECHER_STRAFTATEN):  # am Scan gelesen; hier nur geladen und protokolliert
        hole(*quelle)
    t = pd.DataFrame.from_dict(KAISERREICH, orient="index", columns=["alle", "rate_alle", *STRAFTATEN]).rename_axis("jahr")
    t["strafmuendige"] = 1e5 * t.alle / t.rate_alle
    for jahr, (alle, rate) in NENNER.items():
        t.loc[jahr, "strafmuendige"] = 1e5 * alle / rate
    raten = t[STRAFTATEN].div(t.strafmuendige, axis=0) * 1e5
    stimmt = [list(t.index) == list(range(1882, 1913)),
              *((t.loc[a:a + 9, STRAFTATEN].mean() - m).abs().max() <= .6 for a, m in MITTEL.items()),
              (raten.gefaehrliche_koerperverletzung.loc[:1901] - RATEN_KV).abs().max() < 1,
              (raten.sachbeschaedigung.loc[:1901] - RATEN_SACH).abs().max() < 1,
              *((raten.loc[a] - m).abs().max() < 1 for a, m in RATEN.items())]
    if not all(stimmt):
        raise ValueError(f"Straftaten im Kaiserreich weichen von gedruckten Werten ab: {stimmt}")
    return t[["strafmuendige", *STRAFTATEN]].round({"strafmuendige": 0}).reset_index()


def _aus_band(pdf) -> dict:
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    werte = {}
    for seite in text.split("\f"):
        if not re.search(r"2\.4 +Verurteilte nach dem Jahr", seite):
            continue
        for zeile in seite.split("\n"):
            for name, kennung in PARAGRAFEN.items():
                # Kennung, Name der Straftat, Verurteilte insgesamt; die erste Fundstelle gilt für beide Geschlechter
                m = re.match(rf"\s*{kennung}\s{{2,}}.*?[a-zß)]\s{{3,}}(?:i\s+)?(\d{{1,3}}(?: \d{{3}})*)\s{{2,}}", zeile)
                if m and name not in werte:
                    werte[name] = int(m[1].replace(" ", ""))
    return werte


def _aus_bericht(xlsx) -> dict:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mappe = openpyxl.load_workbook(xlsx, read_only=True, data_only=True)
    werte = {}
    for zeile in mappe["24311-10"].iter_rows(values_only=True):
        for name, kennung in PARAGRAFEN.items():
            if re.fullmatch(kennung, str(zeile[0]).strip()) and name not in werte:
                werte[name] = int(zeile[2])
    # Langfassung: ab Zeile (27) je Geschlecht (M, F, ab 2025 auch D und O) eine Zeile, zuletzt insgesamt (I)
    zeilen = list(mappe["24311-11"].iter_rows(values_only=True))
    nr = next(i for i, z in enumerate(zeilen) if str(z[1]).strip() == "(27)")
    gruppe = {}
    for zeile in zeilen[nr:nr + 6]:
        gruppe[str(zeile[3]).strip()] = 0 if str(zeile[4]).strip() == "-" else int(zeile[4])
        if "I" in gruppe:
            break
    werte["sachbeschaedigung"] = gruppe.pop("I")
    if sum(gruppe.values()) != werte["sachbeschaedigung"] or not {"M", "F"} <= set(gruppe):
        raise ValueError(f"{xlsx}: Sachbeschädigung nach Geschlecht ergibt nicht die Summe")
    mappe.close()
    return werte


def straftaten_seit_2007() -> pd.DataFrame:
    """Verurteilte und Einwohner ab 14 Jahren (Mittel aus Jahresanfang und -ende)"""
    if not shutil.which("pdftotext"):
        raise SystemExit("Für die Jahresbände 2007 bis 2021 wird pdftotext gebraucht (Paket poppler-utils)")
    werte = {jahr: _aus_band(hole(url, f"strafverfolgung_band_{jahr}.pdf", ordner=CACHE)) for jahr, url in BAENDE.items()}
    werte |= {jahr: _aus_bericht(hole(url, f"strafverfolgung_destatis_{jahr}.xlsx", ordner=CACHE))
              for jahr, url in BERICHTE.items()}
    t = pd.DataFrame.from_dict(werte, orient="index")[STRAFTATEN].rename_axis("jahr").sort_index()
    if list(t.index) != list(range(2007, max(BERICHTE) + 1)) or t.isna().any().any():
        raise ValueError("Straftaten seit 2007: Lücken")
    for jahr, paar in strafverfolgung.KOELBEL[strafverfolgung.GEFAEHRLICHE_KV].items():
        if t.gefaehrliche_koerperverletzung[jahr] != sum(paar):
            raise ValueError(f"Gefährliche Körperverletzung {jahr} weicht von Kölbel 2026 ab")
    b = pd.read_csv(PROCESSED / "bevoelkerung_zeitreihe.csv")
    b = b[(b.gruppe == "insgesamt") & (pd.to_numeric(b.alter, errors="coerce") >= 14)].groupby("jahr").anzahl.sum()
    t["einwohner_ab_14"] = ((b + b.shift()) / 2)[t.index]
    return t.reset_index()
