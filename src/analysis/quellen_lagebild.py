"""Weibliche Opfer nach Staatsangehörigkeit: BKA-Bundeslagebild
„Geschlechtsspezifisch gegen Frauen gerichtete Straftaten 2025“.

Die Tabelle T911 trennt nicht nach Geschlecht, deshalb stammen diese Zahlen aus
dem Lagebild (PDF). Sie sind von Hand übertragen; ist `pdftotext` installiert,
wird geprüft, ob jede Zahl im Text vorkommt. „Häuslich“ heißt: Partnerschafts-
oder innerfamiliäre Gewalt.
"""
import shutil
import subprocess

import pandas as pd

from download import hole

URL = ("https://www.bka.de/SharedDocs/Downloads/DE/Publikationen/JahresberichteUndLagebilder/"
       "StraftatenGegenFrauen/StraftatengegenFrauenBLB2025.pdf?__blob=publicationFile&v=2")
JAHR = 2025
# Anteil nichtdeutscher an allen Mädchen und Frauen, den das Lagebild als Vergleich nennt
BEVOELKERUNGSANTEIL = 14.0

# Fallgruppe: (weibliche Opfer insgesamt, Anteil nichtdeutsch in %)       Abbildungen 6, 13, 35
FALLGRUPPEN = {
    "Häusliche Gewalt": (197667, 31.9),
    "Partnerschaftsgewalt": (142830, 33.4),
    "Innerfamiliäre Gewalt": (54837, 28.2),
    "Tötungsdelikte": (1176, 24.1),
    "Tötungsdelikte in Partnerschaften": (330, 35.8),
    "Sexualstraftaten": (54675, 18.0),
}
# Delikt: (alle: Opfer, Anteil nichtdeutsch %; häuslich: Opfer, davon nichtdeutsch)
#                                                                Abbildung 6, Tabelle 2
SEXUALDELIKTE = {
    "Vergewaltigung, sexuelle Nötigung, schwerer Übergriff": (20123, 20.6, 5920, 1635),
    "Sexuelle Belästigung": (19083, 15.8, 913, 163),
    "Missbrauch von Kindern, Jugendlichen, Schutzbefohlenen": (15219, 16.5, 3279, 292),
}


def _pruefe(text: str) -> None:
    de = lambda v: f"{v:,.1f}".replace(",", " ").replace(".", ",") if isinstance(v, float) \
        else f"{v:,}".replace(",", ".")
    werte = [w for z in FALLGRUPPEN.values() for w in z] + [w for z in SEXUALDELIKTE.values() for w in z]
    if fehlend := [de(w) for w in werte if de(w) not in text]:
        raise ValueError(f"Lagebild: Zahlen nicht im Text gefunden: {fehlend}")


def erhebe() -> pd.DataFrame:
    pdf = hole(URL, "bka_lagebild_frauen_2025.pdf")
    if shutil.which("pdftotext"):
        _pruefe(subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True,
                               text=True, check=True).stdout)
    else:
        print("  pdftotext fehlt: übertragene Zahlen nicht gegen das PDF geprüft")
    zeilen = [(JAHR, name, "alle", n, anteil / 100 * n) for name, (n, anteil) in FALLGRUPPEN.items()]
    for name, (n, anteil, n_haus, nd_haus) in SEXUALDELIKTE.items():
        nd = anteil / 100 * n
        zeilen += [(JAHR, name, "alle", n, nd), (JAHR, name, "häuslich", n_haus, nd_haus),
                   (JAHR, name, "außerhalb", n - n_haus, nd - nd_haus)]
    return pd.DataFrame(zeilen, columns=["jahr", "gruppe", "bereich", "opfer", "opfer_nichtdeutsch"])
