"""Kriminalität in früheren Jahrhunderten und zum Vergleich seit 2007."""
from charts import daten as d
from charts import stil as s


def auslaender_im_kaiserreich():
    t = d.lies("kaiserreich_auslaender").set_index("jahr")
    t["rate_auslaender"] = 1000 * t.verurteilte_auslaender / t.auslaender
    t["rate_deutsche"] = 1000 * (t.verurteilte - t.verurteilte_auslaender) / (t.einwohner - t.auslaender)
    faktor = t.rate_auslaender / t.rate_deutsche
    if faktor.min() <= 1:
        raise ValueError("Grafik 54: Titel stimmt nicht in allen Jahren")
    von, bis = t.index.min(), t.index.max()
    g = s.Grafik(
        "54_auslaender_im_kaiserreich",
        "Schon im Kaiserreich wurden Ausländer häufiger verurteilt",
        f"Verurteilte je 1.000 Einwohner im Deutschen Reich, {von} bis {bis}.",
        "Statistik des Deutschen Reichs, Band 451; Statistische Jahrbücher für das Deutsche Reich 1914 und 1939/40. "
        "Eigene Berechnungen.",
        hinweise=["Nicht nach Alter und Geschlecht bereinigt."],
        hinweise_website=[
            f"Auf 1.000 Ausländer kamen je nach Jahr {s.zahl(100 * (faktor.min() - 1))} bis "
            f"{s.zahl(100 * (faktor.max() - 1))} % mehr Verurteilte als auf 1.000 Deutsche. Gezählt sind rechtskräftige "
            "Verurteilungen, nicht alle begangenen Taten.",
            # Statistisches Jahrbuch 1914, S. 11: 542.879 von 1.259.873 Ausländern waren weiblich
            f"Alter und Geschlecht sind nicht berücksichtigt. 1910 waren rund {s.zahl(100 * (1 - 542879 / t.auslaender[1910]))} "
            "% der Ausländer männlich. Wie stark Alter und Geschlecht den Abstand beeinflussen, lässt sich aus diesen "
            "Quellen nicht berechnen.",
            "Die Bevölkerung wurde im Dezember gezählt. Fehlten dabei Saisonarbeiter, ist die Rate der Ausländer überschätzt.",
            "Gezeigt sind die sechs Jahre mit Volkszählung. Verglichen wird mit der ganzen Bevölkerung einschließlich der "
            "Kinder. Bei den Volkszählungen im Dezember waren "
            f"{s.zahl(100 * t.auslaender[von] / t.einwohner[von], 1)} % ({von}) bis "
            f"{s.zahl(100 * t.auslaender[bis] / t.einwohner[bis], 1)} % ({bis}) der Einwohner Ausländer."],
        breite=s.SCHMAL, hoehe=600)
    ax = g.achse(g.RAND + 64, g.oben + 8, s.SCHMAL - 2 * g.RAND - 64 - 150, g.unten - g.oben - 38)
    reihen = (("rate_auslaender", "Ausländer", s.farbe("auslaender")), ("rate_deutsche", "Deutsche", s.DEUTSCH))
    for spalte, _, farbe in reihen:
        ax.plot(t.index, t[spalte], color=farbe, lw=s.pt(3), marker="o", ms=s.pt(9), mec="white", mew=s.pt(1.3))
        ax.annotate(s.zahl(t[spalte][von], 1), (von, t[spalte][von]), xytext=s.versatz(0, 16), textcoords="offset points",
                    ha="center", va="center", fontsize=s.pt(13.5), fontweight="bold")
    ax.set_xlim(von - 1.5, bis + 1)
    ax.set_ylim(0, 15)
    ax.set_yticks(range(0, 16, 5))
    ax.set_xticks(t.index)
    s.gitter(ax)
    s.endbeschriftung(ax, [(bis, t[c][bis], f"{name}: {s.zahl(t[c][bis], 1)}", farbe) for c, name, farbe in reihen])
    unten, oben = t.rate_deutsche[bis], t.rate_auslaender[bis]
    ax.annotate("", (bis, oben - 0.45), xytext=(bis, unten + 0.45),
                arrowprops={"arrowstyle": "<|-|>", "color": s.LAND, "lw": s.pt(1), "mutation_scale": s.pt(9), "shrinkA": 0,
                            "shrinkB": 0})
    ax.annotate(f"{s.zahl(faktor[bis], 1)}-mal so häufig", (bis, unten + 0.27 * (oben - unten)), xytext=s.versatz(-10, 0),
                textcoords="offset points", ha="right", va="center", fontsize=s.pt(13), color=s.TEXT2)
    g.speichern(t.reset_index())


STRAFTATEN = {"betrug": "Betrug", "sachbeschaedigung": "Sachbeschädigung",  # Reihenfolge wie in den Titeln
              "gefaehrliche_koerperverletzung": "Gefährliche Körperverletzung", "urkundenfaelschung": "Urkundenfälschung"}


def _vier_straftaten(g, rate, jahre_px):
    """vier Felder mit eigener Skala ab null; beschriftet sind nur das erste und letzte Jahr"""
    farbe = s.INSGESAMT
    von, bis = rate.index.min(), rate.index.max()
    breite, hoehe = (s.SCHMAL - 2 * g.RAND) / 2, (g.unten - g.oben) / 2
    for i, (spalte, name) in enumerate(STRAFTATEN.items()):
        x, y = g.RAND + (i % 2) * breite, g.oben + (i // 2) * hoehe
        g.text(x, y + 10, name, 14.5, fett=True)
        ax = g.achse(x + 14, y + 34, breite - 62, hoehe - 80)
        werte, rand = rate[spalte], .07 * (bis - von)
        ax.plot(werte.index, werte, color=farbe, lw=s.pt(3), solid_capstyle="round")
        ax.set_xlim(von - rand, bis + rand)
        ax.set_ylim(0, 1.18 * werte.max())
        ax.set_yticks([])
        ax.set_xticks([von, bis])
        ax.tick_params(labelsize=s.pt(jahre_px))
        for jahr, versatz, ha in ((von, (0, -15), "center"), (bis, (8, 0), "left")):
            ax.plot([jahr], [werte[jahr]], "o", ms=s.pt(8), color=farbe, mec="white", mew=s.pt(1.3), clip_on=False)
            ax.annotate(s.zahl(werte[jahr]), (jahr, werte[jahr]), xytext=s.versatz(*versatz), textcoords="offset points",
                        ha=ha, va="center", fontsize=s.pt(14), fontweight="bold", annotation_clip=False)


def _raten(tabelle, nenner):
    t = d.lies(tabelle).set_index("jahr")
    return t[[*STRAFTATEN]].div(t[nenner], axis=0) * 1e5


def straftaten_im_kaiserreich():
    rate = _raten("kaiserreich_straftaten", "strafmuendige")
    if not (rate.loc[1912] > rate.loc[1882]).all():
        raise ValueError("Grafik 57: Titel stimmt nicht")
    g = s.Grafik(
        "57_straftaten_im_kaiserreich",
        "Mehr Betrug, mehr Sachbeschädigung, mehr Schlägereien",
        "Verurteilte je 100.000 strafmündige Zivilpersonen.",
        "Statistische Jahrbücher für das Deutsche Reich 1903, 1908, 1914 und 1939/40; eigene Berechnung.",
        hinweise=["Deutsches Reich, 1882 bis 1912."],  # Zeitraum mit Absicht erst hier und an den Achsen
        hinweise_website=[
            "Die Grafik zeigt das Deutsche Reich von 1882 bis 1912, nicht die Gegenwart. Strafmündig war man damals ab 12 "
            "Jahren.",
            f"Der Titel vergleicht 1882 mit 1912. Bei gefährlicher Körperverletzung lag der Höchststand 1901 "
            f"({s.zahl(rate.gefaehrliche_koerperverletzung[1901])} je 100.000), bei Sachbeschädigung "
            f"{rate.sachbeschaedigung.idxmax()} ({s.zahl(rate.sachbeschaedigung.max())}); danach gingen die Zahlen zurück.",
            "Verurteilungen hängen auch davon ab, was angezeigt und verfolgt wird."],
        breite=s.SCHMAL, hoehe=680)
    _vier_straftaten(g, rate, 10.5)
    g.speichern(rate.reset_index())


def straftaten_seit_2007():
    rate = _raten("straftaten_seit_2007", "einwohner_ab_14")
    von, bis = rate.index.min(), rate.index.max()
    if not (rate.loc[bis] < rate.loc[von]).all():
        raise ValueError("Grafik 58: Titel stimmt nicht")
    kv = rate.gefaehrliche_koerperverletzung
    g = s.Grafik(
        "58_straftaten_seit_2007",
        "Weniger Betrug, weniger Sachbeschädigung, weniger Schlägereien",
        f"Verurteilte je 100.000 strafmündige Einwohner, Deutschland {von} bis {bis}.",
        f"Statistisches Bundesamt (Destatis), Strafverfolgung {von}–{bis} (Fachserie 10 Reihe 3, Statistische Berichte) und "
        "Bevölkerungsfortschreibung; eigene Berechnung.",
        hinweise_website=[
            "Weniger Verurteilte heißt nicht ebenso viel weniger Taten. Verurteilungen hängen auch davon ab, was angezeigt, "
            "aufgeklärt und angeklagt wird. Bei gefährlicher und schwerer "
            "Körperverletzung ging die Zahl der Tatverdächtigen bei der Polizei seit 2009 viel weniger zurück als die der "
            "Verurteilten.",
            f"Bei gefährlicher Körperverletzung lag der niedrigste Wert {kv.idxmin()} ({s.zahl(kv.min(), 1)} je 100.000); seither "
            f"stieg er auf {s.zahl(kv[bis], 1)}. Urkundenfälschung schwankt stark: {s.zahl(rate.urkundenfaelschung[2022])} je "
            f"100.000 im Jahr 2022.",
            f"Die Reihe beginnt {von}, weil die Statistik seitdem alle Bundesländer umfasst. Strafmündig ist man ab 14 Jahren. "
            "Betrug: § 263 StGB, ohne Untreue und Erschleichen von Leistungen. Urkundenfälschung: §§ 267 bis 281 StGB. "
            "Sachbeschädigung: §§ 303 bis 305a StGB."],
        breite=s.SCHMAL, hoehe=720)
    _vier_straftaten(g, rate, 13)
    g.speichern(rate.reset_index())


def alle(variante="bereinigt"):
    auslaender_im_kaiserreich()  # Grafik: 54_auslaender_im_kaiserreich
    straftaten_im_kaiserreich()  # Grafik: 57_straftaten_im_kaiserreich
    straftaten_seit_2007()  # Grafik: 58_straftaten_seit_2007
