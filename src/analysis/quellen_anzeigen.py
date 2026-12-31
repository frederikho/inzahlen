"""Wie oft Taten bekannt werden, nach vermuteter Herkunft von Täter und Opfer:
die deutschen Befragungswerte zum Gedankenexperiment über das Dunkelfeld.

Drei Tabellen entstehen:
  anzeigequoten.csv   von Hand übertragene Anteile angezeigter Taten
  opferanteile.csv    wen Taten treffen, nach Herkunft des Täters
  anzeigefaktoren.csv daraus berechnet: wie viel häufiger Taten nichtdeutscher
                      Täter bekannt werden als Taten deutscher Täter

Die Zahlen sind von Hand aus Berichten übertragen. Ist `pdftotext` installiert,
wird geprüft, ob jede Zahl auf der angegebenen PDF-Seite steht. Das prüft nicht,
ob sie der richtigen Zeile und Spalte zugeordnet ist; die Zuordnung wurde am
29. und 30.11.2026 am Seitenbild bzw. Text verglichen, von einer Person.

Auswahl der Faktoren: deutsche Erhebungen ab 1995, im Original gelesen, mit
Vergleich nach Herkunft des Täters. Je Erhebung der Wert für Gewalt insgesamt
oder die gemessene Straftat. Nicht als Faktor verwendet werden Teilauswertungen
mit weniger als 20 Fällen je Gruppe und Werte aus zweiter Hand.

Zwei Dokumente lassen sich nicht automatisch laden (Aufsatz bei JSTOR, Buch).
Zur Gegenprüfung müssen sie unter den unten genannten Namen in data/raw liegen;
fehlt eines, entstehen die Tabellen ohne Gegenprüfung.

„Taeter a“ ist die Vergleichsgruppe ohne, „Taeter b“ die mit nichtdeutscher
Herkunft. Was das jeweils heißt (Migrationshintergrund, Herkunft der Eltern
oder vom Opfer vermutete Nationalität), steht in der Spalte `herkunft`. Keine
Erhebung kennt die Staatsangehörigkeit.
"""
import re
import shutil
import subprocess

import pandas as pd

from download import hole, von_hand

KFN = "https://kfn.de/wp-content/uploads/"
# Kennung: (Dateiname, Adresse, von Hand zu laden)
DOKUMENTE = {
    "fb107": ("kfn_fb107.pdf", KFN + "Forschungsberichte/FB_107.pdf", False),
    "gutachten": ("gutachten_gewalt_2018.pdf",
                  "https://www.bmbfsfj.bund.de/resource/blob/121226/0509c2c7fc392aa88766bdfaeaf9d39b/"
                  "gutachten-zur-entwicklung-der-gewalt-in-deutschland-data.pdf", False),
    "fb144": ("kfn_fb144.pdf", KFN + "Forschungsberichte/FB_144.pdf", False),
    "fb171": ("kfn_fb171.pdf", KFN + "2025/10/FB_171.pdf", False),
    "mansel": ("mansel_albrecht_2003.pdf", "https://www.jstor.org/stable/40878419", True),
    "schwind": ("schwind_2001.pdf", "urn:isbn:3-472-04550-7", True),
}

# Studie: (Kurzname, Befragte, Gebiet, Delikte, Herkunft, Fundstelle)
STUDIEN = {
    "kfn2007": ("KFN-Schülerbefragung 2007/08", "Neuntklässler", "Deutschland (Gebiet der Abbildung "
                "nicht angegeben)", "Gewalt insgesamt", "vom Opfer vermutete Herkunft (deutsch/nichtdeutsch)",
                "Baier u. a. 2009, KFN-Forschungsbericht 107, S. 45"),
    "kfn2015": ("KFN-Schülerbefragung 2015", "Neuntklässler", "Niedersachsen", "Gewalt insgesamt",
                "vom Opfer vermutete Herkunft (deutsch/nichtdeutsch)",
                "Pfeiffer/Baier/Kliem 2018, Zur Entwicklung der Gewalt in Deutschland, S. 75"),
    "kfn2017": ("Niedersachsensurvey 2017", "Neuntklässler", "Niedersachsen", "Gewalt insgesamt",
                "mit oder ohne Migrationshintergrund",
                "Bergmann u. a. 2019, KFN-Forschungsbericht 144, S. 40"),
    "kfn2024": ("Niedersachsensurvey 2024", "Neuntklässler", "Niedersachsen", "Gewalt insgesamt",
                "mit oder ohne Migrationsgeschichte",
                "Krieg u. a. 2025, KFN-Forschungsbericht 171, S. 89–90"),
    "bochum": ("Bochum III, 1998", "Erwachsene Bevölkerung", "Bochum", "verschiedene, auch Diebstahl",
               "vom Opfer vermutete Nationalität (deutsch/nichtdeutsch)",
               "Schwind u. a. 2001, Übersicht 61, S. 200"),
    "mansel": ("Mansel/Albrecht, veröffentlicht 2003", "Erwachsene ab 18", "Deutschland",
               "verschiedene, auch Eigentum; Opfer, Haushaltsmitglieder, Zeugen",
               "vom Opfer oder Zeugen vermutete Nationalität (deutsch/nichtdeutsch)",
               "Mansel/Albrecht 2003, Soziale Welt 54, Tab. 2, S. 347–348"),
}

# (Kennung, Studie, Delikt, Opfer, Variante, Täter a %, Täter b %, Dokument, PDF-Seite, Anmerkung)
_AUCH_2013 = "für die Konstellation mit Täter aus anderer oder gleicher Gruppe wurden auch Daten von 2013 einbezogen"
_OHNE, _MIT = "ohne Migrationshintergrund", "mit Migrationshintergrund"
_ANDERE, _GLEICHE = "Täter b aus anderer Gruppe als das Opfer", "Täter b aus gleicher Gruppe wie das Opfer"
WERTE = [
    ("j2007", "kfn2007", "Gewalt insgesamt", _OHNE, "", 19.5, 29.3, "fb107", 45, ""),
    ("raub2007", "kfn2007", "Raub", _OHNE, "", 34.9, 43.7, "fb107", 46, ""),
    ("schwer2007", "kfn2007", "schwere Körperverletzung", _OHNE, "", 37.6, 39.0, "fb107", 46, ""),
    ("leicht2007", "kfn2007", "leichte Körperverletzung", _OHNE, "", 15.7, 23.9, "fb107", 46, ""),
    ("j2015", "kfn2015", "Gewalt insgesamt", _OHNE, "", 13.0, 27.2, "gutachten", 75, ""),
    ("j2017", "kfn2017", "Gewalt insgesamt", _OHNE, "", 12.4, 29.3, "fb144", 46, ""),
    ("j2024", "kfn2024", "Gewalt insgesamt", _OHNE, "", 7.9, 22.4, "fb171", 96, ""),
    ("m2007fremd", "kfn2007", "Gewalt insgesamt", _MIT, _ANDERE, 18.9, 27.2, "fb107", 45, ""),
    ("m2007eigen", "kfn2007", "Gewalt insgesamt", _MIT, _GLEICHE, 18.9, 21.2, "fb107", 45, ""),
    ("m_raub_fremd", "kfn2007", "Raub", _MIT, _ANDERE, 40.3, 45.2, "fb107", 46, ""),
    ("m_raub_eigen", "kfn2007", "Raub", _MIT, _GLEICHE, 40.3, 21.1, "fb107", 46, ""),
    ("m_schwer_fremd", "kfn2007", "schwere Körperverletzung", _MIT, _ANDERE, 43.8, 38.7, "fb107", 46, ""),
    ("m_schwer_eigen", "kfn2007", "schwere Körperverletzung", _MIT, _GLEICHE, 43.8, 33.3, "fb107", 46, ""),
    ("m_leicht_fremd", "kfn2007", "leichte Körperverletzung", _MIT, _ANDERE, 12.3, 21.8, "fb107", 46, ""),
    ("m_leicht_eigen", "kfn2007", "leichte Körperverletzung", _MIT, _GLEICHE, 12.3, 21.1, "fb107", 46, ""),
    ("m2015fremd", "kfn2015", "Gewalt insgesamt", _MIT, _ANDERE, 13.4, 28.6, "gutachten", 75, _AUCH_2013),
    ("m2015eigen", "kfn2015", "Gewalt insgesamt", _MIT, _GLEICHE, 13.4, 10.2, "gutachten", 75, _AUCH_2013),
    ("m2017", "kfn2017", "Gewalt insgesamt", _MIT, "", 20.0, 20.2, "fb144", 46, ""),
    ("m2024", "kfn2024", "Gewalt insgesamt", _MIT, "", 10.9, 15.9, "fb171", 96, ""),
    ("bochum", "bochum", "Diebstahl, Raub, Körperverletzung", "deutsch (laut Tabellentext)", "", 29.8, 34.2,
     "schwind", 210, "67 und 35 Fälle; p = 0,35. Die Fallzahlen entsprechen allen Opfern mit Täterangabe, "
     "obwohl laut Text nur deutsche Opfer enthalten sind"),
    ("mansel", "mansel", "verschiedene, auch Eigentum", _OHNE, "", 38.3, 56.4, "mansel", 11,
     "345 und 204 Fälle; p < 0,001. Unter Kontrolle von Tatmerkmalen Odds Ratio 1,37, p = 0,129 "
     "(Tab. 11, S. 360)"),
    # für den Faktor: wie bei den Jugendbefragungen mit Opfern jeder Herkunft
    ("mansel_alle", "mansel", "verschiedene, auch Eigentum", "alle Befragten", "", 38.6, 52.0, "mansel", 10,
     "376 und 248 Fälle; p < 0,001. Die Rechnung mit Tatmerkmalen gibt es nur für Befragte ohne "
     "Migrationshintergrund (Tab. 11, S. 360)"),
]
# Zahlen aus Anmerkungen, die ebenfalls auf der Seite stehen müssen: (Dokument, PDF-Seite, Texte)
ZUSATZ = [
    ("schwind", 210, ["(67)", "(35)"]),
    ("schwind", 211, ["0,35"]),
    ("mansel", 10, ["376", "248", ".001"]),
    ("mansel", 11, ["345", "204", ".001"]),
    ("mansel", 23, ["137", ".129"]),  # Odds Ratio 1,37; der Texterkennung des Scans fehlt der Punkt
    # Absicherung der Unterschiede nach Herkunft von Opfer und Täter (siehe GESICHERT)
    ("fb144", 46, ["alle Unterschiede signifikant bei p < .001"]),
    ("fb171", 96, ["44.77"]),
]
# Berichte, die die Unterschiede der Anzeigequoten nach Herkunft von Opfer und Täter
# insgesamt als signifikant ausweisen. Zum hier berechneten Faktor selbst sagen sie nichts.
GESICHERT = ("gewalt2017", "gewalt2024")

# Wen die Taten treffen. KFN 2007/08, Tab. 4.4 (West, Opferangaben): Anteile an
# allen Vorfällen in Prozent, je (Opfer, Täter); o = ohne, m = mit Migrationshintergrund
KFN_KONSTELLATIONEN = {("o", "o"): 36.2, ("o", "m"): 36.2, ("m", "o"): 10.4,
                       ("m", "m_andere"): 12.2, ("m", "m_gleiche"): 4.9}
# Gutachten 2018, Tab. 14: aufgeklärte Fälle von Gewaltkriminalität, Niedersachsen 2016.
# Tatverdächtige: (deutsche Opfer, Flüchtlinge als Opfer, sonstige nichtdeutsche Opfer, zusammen)
NDS_2016 = {"deutsch": (9818, 102, 1228, 11148), "fluechtlinge": (720, 674, 697, 2091),
            "sonstige": (1434, 90, 953, 2477)}


def _seitentext(datei, seite: int) -> str:
    return subprocess.run(["pdftotext", "-f", str(seite), "-l", str(seite), "-layout", str(datei), "-"],
                          capture_output=True, text=True, errors="replace", check=True).stdout


def _steht_in(wert: str, text: str) -> bool:
    """Zahl mit Komma oder Punkt, nicht als Teil einer längeren Zahl"""
    muster = re.escape(wert).replace(",", "[.,]").replace(r"\.", "[.,]")
    vorn = r"(?<![\d.,])" if wert[0].isdigit() else ""
    return re.search(vorn + muster + r"(?!\d)", text) is not None


def _pruefe(dateien: dict) -> None:
    gesucht = [(dok, seite, f"{w:.1f}") for *_, a, b, dok, seite, _ in WERTE for w in (a, b)]
    gesucht += [(dok, seite, w) for dok, seite, werte in ZUSATZ for w in werte]
    gesucht += [("fb107", 45, f"{w:.1f}") for w in KFN_KONSTELLATIONEN.values()]
    # im Text mit und ohne Tausenderpunkt
    gesucht += [("gutachten", 76, str(n)) for zeile in NDS_2016.values() for n in zeile]
    fehlend = [f"{wert} ({dateien[dok].name}, PDF-Seite {seite})" for dok, seite, wert in gesucht
               if not _steht_in(wert, _seitentext(dateien[dok], seite))]
    if fehlend:
        raise ValueError(f"Anzeigequoten: Zahlen nicht gefunden: {fehlend}")


def dateien() -> dict | None:
    gefunden, fehlen = {}, []
    for kennung, (name, url, hand) in DOKUMENTE.items():
        pfad = von_hand(name, url) if hand else hole(url, name)
        if pfad is None:
            fehlen.append(f"{name} ({url})")
        else:
            gefunden[kennung] = pfad
    if fehlen:
        print(f"  fehlt in data/raw: {', '.join(fehlen)}; Gegenprüfung entfällt")
        return None
    return gefunden


def _quoten() -> pd.DataFrame:
    zeilen = []
    for kennung, studie, delikt, opfer, variante, a, b, _, _, anmerkung in WERTE:
        name, befragte, gebiet, _, herkunft, fundstelle = STUDIEN[studie]
        if studie == "kfn2007" and delikt != "Gewalt insgesamt":
            fundstelle = "Baier u. a. 2009, KFN-Forschungsbericht 107, Abb. 4.7, S. 46"
        zeilen.append((kennung, name, befragte, gebiet, "angezeigte Taten", delikt, herkunft, opfer, variante,
                       a, b, round(b / a, 3), fundstelle, anmerkung))
    return pd.DataFrame(zeilen, columns=[
        "kennung", "studie", "befragte", "gebiet", "mass", "delikt", "herkunft", "opfer", "variante",
        "anteil_taeter_a", "anteil_taeter_b", "verhaeltnis_b_zu_a", "fundstelle", "anmerkung"])


def _opferanteile() -> pd.DataFrame:
    """Anteil nichtdeutscher Opfer an den Taten deutscher (q_i) und nichtdeutscher (q_a) Täter"""
    k = KFN_KONSTELLATIONEN
    mit_taeter = k["o", "m"] + k["m", "m_andere"] + k["m", "m_gleiche"]
    nds = {}
    for gruppe, (deutsch, fluechtlinge, sonstige, zusammen) in NDS_2016.items():
        if deutsch + fluechtlinge + sonstige != zusammen:
            raise ValueError(f"Niedersachsen 2016: Summe passt nicht ({gruppe})")
        nds[gruppe] = (fluechtlinge + sonstige, zusammen)
    nichtdeutsch = [sum(x) for x in zip(nds["fluechtlinge"], nds["sonstige"])]
    return pd.DataFrame([
        ("kfn2007", "KFN-Schülerbefragung 2007/08", "Dunkelfeld: berichtete Gewalttaten", "Jugendliche",
         "alte Bundesländer", "Migrationshintergrund", k["m", "o"] / (k["o", "o"] + k["m", "o"]),
         (k["m", "m_andere"] + k["m", "m_gleiche"]) / mit_taeter,
         k["m", "m_gleiche"] / mit_taeter, "gleiche Herkunftsgruppe wie der Täter",
         "Baier u. a. 2009, KFN-Forschungsbericht 107, Tab. 4.4, S. 45"),
        ("nds2016", "Polizeistatistik Niedersachsen 2016", "Hellfeld: aufgeklärte Fälle von Gewaltkriminalität",
         "alle Alter", "Niedersachsen", "Staatsangehörigkeit", nds["deutsch"][0] / nds["deutsch"][1],
         nichtdeutsch[0] / nichtdeutsch[1],
         NDS_2016["fluechtlinge"][1] / NDS_2016["fluechtlinge"][3], "Flüchtlinge als Opfer tatverdächtiger Flüchtlinge",
         "Pfeiffer/Baier/Kliem 2018, Tab. 14, S. 76"),
    ], columns=["kennung", "studie", "art", "alter", "gebiet", "herkunft", "opfer_bei_deutschen",
                "opfer_bei_nichtdeutschen", "eigene_gruppe", "eigene_gruppe_bedeutet", "fundstelle"]).round(4)


def _faktoren(quoten: pd.DataFrame, opfer: pd.DataFrame) -> pd.DataFrame:
    """Faktor = Anteil bekannt werdender Taten nichtdeutscher Täter / deutscher Täter.

    Mit allen vier Anzeigequoten und den Opferanteilen:
        ((1 - q_a) r_ai + q_a r_aa) / ((1 - q_i) r_ii + q_i r_ia)
    (erster Buchstabe Täter, zweiter Opfer). Sonst das Verhältnis zweier Anteile.
    Opferanteile gibt es nur aus 2007/08; für spätere Jahre und einzelne Delikte
    werden sie übernommen. Wo die Quote für Täter und Opfer mit
    Migrationshintergrund nach gleicher und anderer Gruppe getrennt ist, wird sie
    mit den Fallanteilen aller Gewalttaten gemittelt.
    """
    wert = quoten.set_index("kennung")
    q = opfer.set_index("kennung").loc["kfn2007"]
    q_i, q_a = q.opfer_bei_deutschen, q.opfer_bei_nichtdeutschen
    andere, gleiche = KFN_KONSTELLATIONEN["m", "m_andere"], KFN_KONSTELLATIONEN["m", "m_gleiche"]

    zeilen = []

    def zeile(kennung, schluessel, kurz, gruppe, delikt, faktor, abgesichert, hinweis, in_grafik=True,
              **weitere):
        zeilen.append({"kennung": kennung, "schluessel": schluessel, "erhebung": kurz, "gruppe": gruppe,
                       "delikt": delikt, "faktor": faktor, "abgesichert": abgesichert, "hinweis": hinweis,
                       "in_grafik": "ja" if in_grafik else "nein", **weitere})

    # (Kennung, Quote ohne-Opfer, Quote(n) mit-Opfer, PKS-Schlüssel, Erhebung, Delikt, Hinweis, Grafik)
    voll = [
        ("gewalt2007", "j2007", ("m2007fremd", "m2007eigen"), "220000", "KFN 2007/08", "Gewalt insgesamt",
         "nur Anzeige", True),
        ("leicht2007", "leicht2007", ("m_leicht_fremd", "m_leicht_eigen"), "220000", "KFN 2007/08",
         "leichte Körperverletzung", "Teilmenge von „Gewalt insgesamt“", False),
        ("gewalt2015", "j2015", ("m2015fremd", "m2015eigen"), "220000", "KFN 2015", "Gewalt insgesamt",
         "nur Anzeige; Niedersachsen", True),
        ("gewalt2017", "j2017", ("m2017",), "220000", "KFN 2017", "Gewalt insgesamt",
         "nur Anzeige; Niedersachsen", True),
        ("gewalt2024", "j2024", ("m2024",), "220000", "KFN 2024", "Gewalt insgesamt",
         "nur Anzeige; Niedersachsen", True),
        ("schwer2007", "schwer2007", ("m_schwer_fremd", "m_schwer_eigen"), "222000", "KFN 2007/08",
         "schwere Körperverletzung", "nur Anzeige", True),
        ("raub2007", "raub2007", ("m_raub_fremd", "m_raub_eigen"), "210000", "KFN 2007/08", "Raub",
         "nur Anzeige", True),
    ]
    for kennung, ohne, mit, schluessel, kurz, delikt, hinweis, grafik in voll:
        r_ii, r_ai = wert.anteil_taeter_a[ohne], wert.anteil_taeter_b[ohne]
        r_ia = wert.anteil_taeter_a[mit[0]]
        if len(mit) == 2:
            r_andere, r_gleiche = wert.anteil_taeter_b[mit[0]], wert.anteil_taeter_b[mit[1]]
            r_aa = (andere * r_andere + gleiche * r_gleiche) / (andere + gleiche)
            quoten_a = (r_ai, r_andere, r_gleiche)
        else:
            r_gleiche = None  # nicht nach Gruppen getrennt erhoben
            r_aa = wert.anteil_taeter_b[mit[0]]
            quoten_a = (r_ai, r_aa)
        deutsche = (1 - q_i) * r_ii + q_i * r_ia  # Anteil bekannt werdender Taten deutscher Täter
        faktor = ((1 - q_a) * r_ai + q_a * r_aa) / deutsche
        # Ab welchem Anteil der Taten an Opfern aus der Gruppe des Täters kann der Faktor 1 erreichen?
        # Günstigster Fall für diese Möglichkeit: Die übrigen Taten treffen die Gruppe mit der niedrigeren Quote.
        schwelle = None  # nie
        if r_gleiche is not None:
            uebrige = min(r_ai, r_andere)
            if uebrige <= deutsche:
                schwelle = 0.0
            elif r_gleiche < deutsche:
                schwelle = (uebrige - deutsche) / (uebrige - r_gleiche)
        zeile(kennung, schluessel, kurz, "Jugendliche", delikt, faktor,
              "ja" if kennung in GESICHERT else "keine Angabe", hinweis, grafik,
              rechnung="vier Anzeigequoten und Opferanteile", quote_deutsch=deutsche,
              quote_auslaendisch=(1 - q_a) * r_ai + q_a * r_aa,
              faktor_min=min(quoten_a) / max(r_ii, r_ia), faktor_max=max(quoten_a) / min(r_ii, r_ia),
              faktor_alle_opfer_nichtdeutsch=r_aa / deutsche,
              faktor_alle_opfer_eigene_gruppe=None if r_gleiche is None else r_gleiche / deutsche,
              getrennt_nach_gruppe="nein" if r_gleiche is None else "ja", schwelle_eigene_gruppe=schwelle,
              r_ii=r_ii, r_ia=r_ia, r_ai=r_ai, r_aa=r_aa, q_i=q_i, q_a=q_a,
              opferanteile="aus derselben Erhebung" if (kurz, delikt) == ("KFN 2007/08", "Gewalt insgesamt")
              else "übernommen von 2007/08 (Gewalt insgesamt)")
    # (Kennung, Quotenzeile, Schlüssel, Erhebung, Gruppe, Delikt, abgesichert, Hinweis)
    einfach = [
        ("mansel", "mansel_alle", "220000", "Mansel/Albrecht 2003", "Erwachsene", "verschiedene, auch Eigentum",
         "mit Kontrollen nein", "nur Anzeige; mit Kontrollen nicht signifikant"),
        ("bochum", "bochum", "220000", "Bochum 1998", "Erwachsene", "Diebstahl, Raub, Körperverletzung", "nein",
         "nur Anzeige; eine Stadt, wenige Fälle; laut Studie nur deutsche Opfer"),
    ]
    for kennung, quelle, schluessel, kurz, gruppe, delikt, abgesichert, hinweis in einfach:
        zeile(kennung, schluessel, kurz, gruppe, delikt, wert.anteil_taeter_b[quelle] / wert.anteil_taeter_a[quelle],
              abgesichert, hinweis, rechnung="Verhältnis zweier Anteile",
              quote_deutsch=wert.anteil_taeter_a[quelle], quote_auslaendisch=wert.anteil_taeter_b[quelle])
    spalten = ["kennung", "schluessel", "erhebung", "gruppe", "delikt", "quote_deutsch", "quote_auslaendisch", "faktor", "faktor_min", "faktor_max",
               "abgesichert", "hinweis", "in_grafik", "rechnung", "r_ii", "r_ia", "r_ai", "r_aa", "q_i", "q_a",
               "opferanteile", "faktor_alle_opfer_nichtdeutsch", "faktor_alle_opfer_eigene_gruppe",
               "getrennt_nach_gruppe", "schwelle_eigene_gruppe"]
    return pd.DataFrame(zeilen)[spalten].round(4)


def erhebe(gefunden: dict | None) -> dict:
    """Tabellenname → Tabelle. Die Zahlen stehen oben im Code; die Dokumente
    dienen nur der Gegenprüfung und dürfen fehlen."""
    if gefunden is None:
        print("  Dokumente unvollständig: übertragene Zahlen nicht gegen die Dokumente geprüft")
    elif shutil.which("pdftotext"):
        _pruefe(gefunden)
    else:
        print("  pdftotext fehlt: übertragene Zahlen nicht gegen die Dokumente geprüft")
    quoten, opfer = _quoten(), _opferanteile()
    return {"anzeigequoten.csv": quoten, "opferanteile.csv": opfer,
            "anzeigefaktoren.csv": _faktoren(quoten, opfer)}
