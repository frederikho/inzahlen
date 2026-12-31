"""Ausländer unter Tatverdächtigen und unter Verurteilten.

Gezeigt werden zwei Anteile, keine „Verurteilungsquote“: Beide Statistiken zählen
verschieden und erfassen nicht dieselben Fälle (siehe quellen_strafverfolgung).
"""
import pandas as pd

from charts import daten as d
from charts import quellen as q
from charts import stil as s

VERDACHT, URTEIL = s.farbe("verdaechtige"), s.farbe("verurteilte")
ALLE = "Alle Straftaten ohne Verkehr und Ausländerrecht"
ZAEHLUNG = ("Nicht dieselben Fälle: Verurteilt wird oft erst in einem späteren Jahr. Die Polizeiliche "
            "Kriminalstatistik zählt eine Person je Straftat und Jahr einmal, die Verurteiltenstatistik in jedem "
            "Verfahren neu und nur mit der schwersten Tat.")
GRENZEN = ("Aus dem Abstand folgt weder, wie oft ein Verdacht berechtigt war, noch ob Gerichte ungleich urteilen. "
           "Nicht nach Alter, Geschlecht, Vorstrafen oder Schwere der Tat bereinigt.")
AB_14 = "Tatverdächtige ab 14 Jahren, auch ohne Wohnsitz in Deutschland."


def _strafverfolgung(jahre) -> str:
    return q.destatis(f"Statistischer Bericht Strafverfolgung {jahre}")


def _anteile(t: pd.DataFrame) -> pd.DataFrame:
    for art in ("verdaechtige", "verurteilte"):
        deutsch, nicht = t[f"{art}_deutsch"].astype(float), t[f"{art}_nichtdeutsch"].astype(float)
        t = t.assign(**{f"anteil_{art}": 100 * nicht / (deutsch + nicht)})
    return t


# Grafik 45: Straftaten mit in allen Jahren gleicher Richtung, je Gruppe nach Abstand; Name auf der Grafik
HOEHER = {"Diebstahl": "Diebstahl",
          "Vergewaltigung, sexuelle Nötigung und Übergriff": "Vergewaltigung und\nsexuelle Übergriffe",
          "Einfache Körperverletzung": "Einfache Körperverletzung"}
NIEDRIGER = {"Erschleichen von Leistungen": "Fahren ohne Fahrschein u. Ä.",
             "Raub": "Raub",
             "Gefährliche und schwere Körperverletzung": "Gefährliche und schwere\nKörperverletzung"}


def nach_straftat():
    alle_jahre = _anteile(d.lies("verurteilte"))
    jahr = alle_jahre.jahr.max()
    abstand = (alle_jahre.anteil_verurteilte - alle_jahre.anteil_verdaechtige).groupby(alle_jahre.straftat)
    if not ((abstand.min()[[ALLE, *HOEHER]] > 0).all() and (abstand.max()[[*NIEDRIGER]] < 0).all()):
        raise ValueError("Grafik 45: Die Richtung ist nicht mehr in allen Jahren gleich")
    # Jahre zusammengezählt: mehr Fälle, und Urteile aus dem Folgejahr fallen weniger ins Gewicht
    zeitraum = f"{alle_jahre.jahr.min()}–{jahr}"
    summe = _anteile(alle_jahre.groupby(["straftat", "pks_schluessel", "paragrafen_verurteilte"], sort=False)[
        [f"{a}_{b}" for a in ("verdaechtige", "verurteilte") for b in ("deutsch", "nichtdeutsch")]].sum().reset_index())
    if len(summe) != alle_jahre.straftat.nunique():
        raise ValueError("Grafik 45: Abgrenzung einer Straftat wechselt zwischen den Jahren")
    t = summe.set_index("straftat")
    verurteilte = t.verurteilte_deutsch + t.verurteilte_nichtdeutsch
    namen = {k: n.replace("\n", " ") for k, n in {**HOEHER, **NIEDRIGER}.items()}
    wenigste = verurteilte[list(namen)].idxmin()
    bloecke = [(None, {ALLE: "Alle Straftaten"}), ("Unter Verurteilten höher", HOEHER),
               ("Unter Verurteilten niedriger", NIEDRIGER)]
    zeile, kopf = 50, 48
    g = s.Grafik(
        "45_verurteilte_nach_straftat",
        "Unter Verurteilten ist der Ausländeranteil mal höher, mal niedriger als unter Verdächtigen",
        f"Anteil der Ausländer an Tatverdächtigen und rechtskräftig Verurteilten, {zeitraum} zusammen.",
        f"{q.pks(zeitraum, 'Zeitreihen T40 und T50')}; {_strafverfolgung(zeitraum)}; eigene Berechnung.",
        hinweise=["Ohne Verkehrsdelikte und Ausländerrecht. Nicht dieselben Fälle: Verurteilt wird oft erst in einem "
                  "späteren Jahr."],
        hinweise_website=[
            ZAEHLUNG, GRENZEN,
            f"Die Jahre {zeitraum} sind zusammengezählt, damit der Zufall weniger ausmacht. Wer in mehreren Jahren "
            "verdächtigt oder verurteilt wurde, zählt mehrfach.",
            "Gezeigt sind Straftaten, die beide Statistiken ähnlich abgrenzen und bei denen der Ausländeranteil unter "
            "Verurteilten in allen drei Jahren höher oder in allen drei Jahren niedriger war. Weitere Straftaten stehen in "
            "der Datentabelle.",
            "„Alle Straftaten“ enthält auch Taten, die hier nicht einzeln stehen, etwa Betrug und Rauschgiftdelikte.",
            f"Insgesamt gab es {zeitraum} {s.zahl(verurteilte[ALLE])} Verurteilte. Von den gezeigten "
            f"Straftaten hat „{namen[wenigste]}“ die wenigsten ({s.zahl(verurteilte[wenigste])}).",
            "„Fahren ohne Fahrschein u. Ä.“ heißt amtlich „Erschleichen von Leistungen“.",
            AB_14 + " Zählt man nur Tatverdächtige [mit Wohnsitz in Deutschland](grafik:anteil-deutsche-und-auslaender), "
            "ist der Ausländeranteil niedriger."],
        breite=s.SCHMAL, hoehe=774,
        legende=[("unter Tatverdächtigen", VERDACHT, "punkt"), ("unter Verurteilten", URTEIL, "punkt")])
    hoehe = g.unten - g.oben - 8
    ax = g.achse(300, g.oben, 506, hoehe)
    ax.set_xlim(30, 62)
    ax.set_ylim(hoehe, 0)
    ax.set_yticks([])
    ax.set_xticks([])
    for seite in ax.spines.values():
        seite.set_visible(False)
    y = 0
    for ueberschrift, straftaten in bloecke:
        if ueberschrift:
            g.text(g.RAND, g.oben + y + kopf / 2 + 6, ueberschrift, 15, fett=True)
            ax.axhline(y + 4, color=s.GITTER, lw=s.pt(1.5), zorder=0, xmin=(g.RAND - 300) / 506,
                       clip_on=False)
            y += kopf
        for straftat, name in straftaten.items():
            z, mitte = t.loc[straftat], y + zeile / 2
            fett = ueberschrift is None
            g.text(284, g.oben + mitte, name, 15 if fett else 14, fett=fett, ha="right")
            paar = (("anteil_verdaechtige", VERDACHT), ("anteil_verurteilte", URTEIL))
            hoch = max(paar, key=lambda p: z[p[0]])[0]
            ax.plot([z[p] for p, _ in paar], [mitte, mitte], color=s.BLASS, lw=s.pt(3), zorder=2)
            for spalte, farbe in paar:
                ax.plot(z[spalte], mitte, "o", ms=s.pt(14), color=farbe, mec="white", mew=s.pt(1.5), zorder=4)
                rechts = spalte == hoch
                ax.annotate(f"{s.zahl(z[spalte])} %", (z[spalte], mitte), xytext=s.versatz(12 if rechts else -12, 0),
                            textcoords="offset points", va="center", ha="left" if rechts else "right",
                            fontsize=s.pt(14), fontweight="bold" if spalte == "anteil_verurteilte" else "normal")
            y += zeile
    if y > hoehe + 2:  # die Bildhöhe ist gerundet, darunter ist noch Luft
        raise ValueError(f"Grafik 45: Zeilen brauchen {y} Pixel, Platz ist für {hoehe}")
    g.speichern(pd.concat([summe.assign(jahr=zeitraum), alle_jahre])[alle_jahre.columns])


def alle(variante="bereinigt"):
    nach_straftat()  # Grafik: 45_verurteilte_nach_straftat
