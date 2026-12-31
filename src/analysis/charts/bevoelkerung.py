"""Männer und Frauen: Anteile je Staatsbürgerschaft, Kriminalitätsrate der Deutschen nach Alter."""
import pandas as pd
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from matplotlib.transforms import Affine2D

from charts import daten as d
from charts import laendervergleich as l
from charts import quellen as q
from charts import stil as s

MAENNER, FRAUEN = s.farbe("maenner"), s.farbe("frauen")
# Stammländer aus editorial/decisions.toml, dazu Italien und Russland als weitere große Gruppen
LAENDER = ("Gambia", "Algerien", "Afghanistan", "Syrien", "Indien", "Italien", "Polen", "Türkei", "Deutschland",
           "Georgien", "Ukraine", "Russische Föderation", "Indonesien", "Japan", "Thailand")
# Altersgruppen für die Raten der Deutschen, aus den feineren des BKA zusammengefasst: erstes Alter und Beschriftung
PHASEN = {8: "8–13", 14: "14–17", 18: "18–24", 25: "25–39", 40: "40–59", 60: "ab 60"}
STRAFTATEN = {"****00": "Diebstahl", "674000": "Sachbeschädigung", "220000": "Körperverletzung",
              "100000": "Sexualdelikte", "510000": "Betrug", "730000": "Drogendelikte"}
FIGUREN = 20        # je Zeile; eine steht für 5 Prozent
ZEILE = 33          # Pixel
FIGURHOEHE = 23     # Pixel


def _figur(ax, x, oben, frau, hoehe=FIGURHOEHE):
    """x: Mitte; die Achse zählt in Pixeln. Gezeichnet in 28 Einheiten Höhe, dann verkleinert."""
    farbe = FRAUEN if frau else MAENNER
    teile = [Circle((0, 3.7), 3.7)]
    if frau:
        teile.append(Polygon([(-3, 9), (3, 9), (8, 21), (-8, 21)]))
        teile += [Rectangle((k, 20), 3, 8) for k in (-4, 1)]
    else:
        teile.append(FancyBboxPatch((-5.5, 10), 11, 8, boxstyle="round,pad=0,rounding_size=2"))
        teile += [Rectangle((k, 15), 3.4, 13) for k in (-4, 0.6)]
    lage = Affine2D().scale(hoehe / 28).translate(x, oben) + ax.transData
    for teil in teile:
        teil.set(color=farbe, linewidth=0, transform=lage)
        ax.add_patch(teil)


def maenner_frauen(jahr=2025):
    alter = d.lies("bevoelkerung_alter")
    t = (alter[alter.jahr == jahr].groupby(["land", "geschlecht"]).anzahl.sum().unstack()
         .rename(columns={"maennlich": "maenner", "weiblich": "frauen"}))
    t["anteil_maenner"] = 100 * t.maenner / (t.maenner + t.frauen)
    t = t.loc[list(LAENDER)].sort_values("anteil_maenner", ascending=False)
    if (t.index[0], t.index[-1]) != ("Gambia", "Thailand"):
        raise ValueError("Grafik 48: Titel stimmt nicht mehr")
    angaben = dict(
        name="48_maenner_und_frauen_nach_land",
        titel="Unter Gambiern in Deutschland überwiegen Männer, unter Thailändern Frauen",
        untertitel=f"Männer und Frauen in Deutschland nach Staatsbürgerschaft, Ende {jahr}. Ausgewählte Länder.",
        quelle=f"{q.bevoelkerung_je_staat(jahr)}; eigene Berechnung.",
        hinweise=["Jede Figur steht für 5 Prozent, gerundet; rechts der genauere Anteil. Jeden Alters, auch Kinder. Wer auch "
                  "die deutsche Staatsbürgerschaft hat, zählt zu den Deutschen."],
        hinweise_website=[
            "Männer und Frauen jeden Alters, auch Kinder. Jede Figur steht für 5 Prozent, gerundet; rechts steht der "
            "genauere Anteil der Männer.",
            "Gezählt wird nach Staatsbürgerschaft: Eingebürgerte und Menschen, die auch die deutsche haben, zählen als "
            "Deutsche; in Deutschland Geborene ohne deutsche Staatsbürgerschaft zählen als Ausländer.",
            "Die Länder sind ausgewählt: große Gruppen und Beispiele, die auch in anderen Grafiken auffallen. Die Gruppen "
            f"sind sehr verschieden groß, von rund {s.zahl(round(t.insgesamt['Gambia'], -3))} Menschen aus Gambia bis rund "
            f"{s.zahl(t.insgesamt['Türkei'] / 1e6, 1)} Millionen aus der Türkei."],
        breite=s.SCHMAL, legende=[("Männer", MAENNER, "flaeche"), ("Frauen", FRAUEN, "flaeche")])
    probe = s.Grafik(hoehe=2000, **angaben)
    hoehe = len(t) * ZEILE
    rest = probe.hoehe - (probe.unten - probe.oben)
    s.plt.close(probe.fig)
    g = s.Grafik(hoehe=round(rest + hoehe + 12), **angaben)
    ax = g.achse(0, g.oben + 6, g.breite, hoehe)
    ax.set_xlim(0, g.breite)
    ax.set_ylim(hoehe, 0)
    ax.axis("off")
    for i, (land, anteil) in enumerate(t.anteil_maenner.items()):
        oben = i * ZEILE + (ZEILE - FIGURHOEHE) / 2
        name = "Russland" if land == "Russische Föderation" else l.name(land)
        ax.text(146, oben + FIGURHOEHE / 2, name, ha="right", va="center_baseline", fontsize=s.pt(14), color=s.TEXT,
                fontweight="bold" if land == "Deutschland" else "normal")
        for k in range(FIGUREN):  # kleine Lücke in der Mitte zeigt die Hälfte
            _figur(ax, 170 + k * 27.5 + (4 if k >= FIGUREN / 2 else 0), oben, k >= round(anteil * FIGUREN / 100))
        ax.text(g.breite - g.RAND, oben + FIGURHOEHE / 2, f"{s.zahl(anteil)} %", ha="right", va="center_baseline",
                fontsize=s.pt(14), color=MAENNER, fontweight="bold")
    g.text(g.breite - g.RAND, g.oben - 8, "Männer", 12.5, MAENNER, ha="right")
    g.speichern(t.reset_index().assign(jahr=jahr)[["jahr", "land", "insgesamt", "maenner", "frauen", "anteil_maenner"]])


def _raten_deutsche(schluessel, jahr, je):
    """Lebensphase × Geschlecht: Tatverdächtige je `je` Deutsche. Tatverdächtige und Einwohner der
    Altersgruppen des BKA werden addiert, dann geteilt."""
    r = d.lies("tvbz")
    r = r[(r.schluessel == schluessel) & (r.jahr == jahr) & (r.gruppe == "deutsch") & (r.geschlecht != "insgesamt")
          & (r.altersgruppe != "ab_8")]
    r = r.merge(d.lies("tvbz_bevoelkerung"), on=["jahr", "gruppe", "geschlecht", "altersgruppe"], validate="1:1")
    zahl = r.tvbz * r.anzahl / 1e5
    # 2013 passen Rate und Einwohner für Frauen schon beim BKA nicht zusammen (README)
    if len(r) != 26 or (jahr != 2013 and ((zahl - zahl.round()).abs() > 0.01).any()):
        raise ValueError(f"TVBZ {schluessel} {jahr}: Rate und Einwohner passen nicht zusammen")
    von = r.altersgruppe.str.extract(r"^(\d+)", expand=False).astype(int)
    r = r.assign(zahl=zahl, alter=pd.cut(von, [*PHASEN, 200], right=False, labels=list(PHASEN.values())))
    summe = r.groupby(["alter", "geschlecht"], observed=True)[["zahl", "anzahl"]].sum()
    return (je * summe.zahl / summe.anzahl).unstack()


def _flaeche(g):
    """Fläche über das ganze Bild, die in Pixeln zählt"""
    ax = g.achse(0, 0, g.breite, g.hoehe)
    ax.set_xlim(0, g.breite)
    ax.set_ylim(g.hoehe, 0)
    ax.axis("off")
    return ax


def _pyramide(g, ax, t, x, y, breite, zeile, mitte, zahlen, px, nur_hoechste=False, stellen=0):
    """Männer links, Frauen rechts, Älteste oben, gleicher Maßstab auf beiden Seiten.

    mitte: Lücke zwischen den Hälften, zahlen: Platz für die Zahlen je Seite. Gibt die Lage der Mitte zurück."""
    je = (breite - mitte - 2 * zahlen) / t.max().sum()
    achse = x + zahlen + t.maennlich.max() * je + mitte / 2
    for i, (_, werte) in enumerate(t[::-1].iterrows()):
        oben = y + i * zeile
        for art, farbe, seite, ha in (("maennlich", MAENNER, -1, "right"), ("weiblich", FRAUEN, 1, "left")):
            laenge, innen = werte[art] * je, achse + seite * mitte / 2
            ax.add_patch(Rectangle((min(innen, innen + seite * laenge), oben + 1), laenge, zeile - 2, color=farbe, lw=0))
            hoechste = werte[art] == t[art].max()
            if hoechste or not nur_hoechste:
                g.text(innen + seite * (laenge + 6), oben + zeile / 2, s.zahl(werte[art], stellen), px, ha=ha,
                       va="center_baseline", fett=hoechste)
    return achse


def _als_tabelle(t, jahr, je):
    return t.reset_index().rename(columns={"alter": "altersgruppe", "maennlich": f"maennlich_je_{je}",
                                           "weiblich": f"weiblich_je_{je}"}).assign(jahr=jahr)


def deutsche_nach_alter(jahr=2025):
    for j in range(2010, jahr + 1):  # der Titel soll nicht nur für ein Jahr gelten
        if (gipfel := _raten_deutsche("------", j, 1000).stack().idxmax()) not in (("14–17", "maennlich"),
                                                                                  ("18–24", "maennlich")):
            raise ValueError(f"Grafik 56: Titel stimmt {j} nicht: {gipfel}")
    t = _raten_deutsche("------", jahr, 1000)
    bev = d.lies("tvbz_bevoelkerung")
    bev = bev[(bev.jahr == jahr) & (bev.gruppe == "deutsch")].groupby("geschlecht").anzahl.sum()
    raten = d.lies("tvbz")
    raten = raten[(raten.schluessel == "------") & (raten.jahr == jahr) & (raten.gruppe == "deutsch")
                  & (raten.altersgruppe == "ab_8")].set_index("geschlecht").tvbz
    maenner = 100 * raten.maennlich * bev.maennlich / (raten.insgesamt * bev.insgesamt)
    g = s.Grafik(
        "56_deutsche_nach_alter_und_geschlecht",
        "Jungen und junge Männer sind am kriminellsten",
        f"So viele von 1.000 Deutschen gleichen Alters und Geschlechts hat die Polizei {jahr} als Tatverdächtige ermittelt.",
        f"{q.pks(jahr, 'Tatverdächtigenbelastungszahlen Deutsche')}. Eigene Berechnungen.",
        hinweise=["Nur Deutsche mit Wohnsitz in Deutschland, ab 8 Jahren, ohne Verkehrsdelikte. Unter 14-Jährige sind nicht "
                  "strafmündig, werden aber mitgezählt."],
        hinweise_website=[
            f"Lesebeispiel: Im Jahr {jahr} ermittelte die Polizei {s.zahl(t.maennlich['14–17'])} von 1.000 deutschen Jungen "
            "zwischen 14 und 17 Jahren als Tatverdächtige. Wer in einem Jahr mehrmals auffällt, zählt einmal.",
            "Nur Deutsche mit Wohnsitz in Deutschland, ab 8 Jahren. Kinder unter 14 Jahren sind nicht strafmündig, die "
            "Polizei erfasst sie trotzdem.",
            f"Von allen gezählten Deutschen waren {s.zahl(maenner)} % männlich.",
            "Wo der Gipfel liegt, schwankt: Bis 2021 war die Rate bei Männern zwischen 18 und 24 Jahren am höchsten, "
            "seit 2022 bei Jungen zwischen 14 und 17.",
            "Die Altersgruppen umfassen verschieden viele Jahre: 14 bis 17 sind vier Jahrgänge, 40 bis 59 sind zwanzig. So "
            "sieht man genauer, wie sich die Rate in jungen Jahren ändert. Vergleichen lassen sich die Gruppen trotzdem, weil "
            "die Zahlen immer für 1.000 Menschen der jeweiligen Gruppe gelten."],
        breite=s.SCHMAL, hoehe=610)
    ax, kopf = _flaeche(g), 62
    zeile = (g.unten - g.oben - kopf) / len(t)
    achse = _pyramide(g, ax, t, g.RAND, g.oben + kopf, g.breite - 2 * g.RAND, zeile, mitte=76, zahlen=38, px=15)
    for i, alter in enumerate(t.index[::-1]):
        g.text(achse, g.oben + kopf + (i + 0.5) * zeile, alter, 15, s.TEXT2, ha="center", va="center_baseline")
    for frau, wort, farbe, seite, ha in ((False, "Männlich", MAENNER, -1, "right"), (True, "Weiblich", FRAUEN, 1, "left")):
        _figur(ax, achse + seite * 60, g.oben, frau, 50)
        g.text(achse + seite * 84, g.oben + 27, wort, 17, farbe, fett=True, ha=ha)
    g.text(achse, g.oben + kopf - 14, "Alter", 14, s.TEXT2, ha="center")
    if (t.maennlich <= 2 * t.weiblich).any():
        raise ValueError("Grafik 56: Männer nicht mehr in jedem Alter mehr als doppelt so häufig")
    g.text(g.RAND, g.oben + 27, "Männer in jedem Alter mehr als", 13, s.TEXT2)
    g.text(g.RAND, g.oben + 47, "doppelt so häufig wie Frauen", 13, s.TEXT2)
    g.speichern(_als_tabelle(t, jahr, 1000))


def deutsche_nach_straftat(jahr=2025):
    for j in range(2010, jahr + 1):
        for schluessel, soll in (("****00", "14–17"), ("510000", "18–24")):
            if (_raten_deutsche(schluessel, j, 1e5).idxmax() != soll).any():
                raise ValueError(f"Grafik 59: Titel stimmt {j} nicht")
    tabellen = {name: _raten_deutsche(k, jahr, 1000) for k, name in STRAFTATEN.items()}
    jugend = tabellen["Sexualdelikte"].loc["14–17"]
    porno = _raten_deutsche("143000", jahr, 1000).loc["14–17"]
    if (porno / jugend < 0.6).any():
        raise ValueError("Grafik 59: Hinweis zu Sexualdelikten stimmt nicht mehr")
    spalten, luecke, alter_breite, kopf, abstand, zeile = 3, 30, 58, 34, 26, 22
    reihen = -(-len(tabellen) // spalten)
    inhalt = reihen * (kopf + zeile * len(PHASEN)) + (reihen - 1) * abstand
    angaben = dict(
        name="59_deutsche_nach_straftat_und_alter",
        titel="Jugendliche stehlen, junge Erwachsene betrügen",
        untertitel=f"So viele von 1.000 Deutschen gleichen Alters und Geschlechts hat die Polizei {jahr} als Tatverdächtige "
                   "ermittelt.",
        quelle=f"{q.pks(jahr, 'Tatverdächtigenbelastungszahlen Deutsche')}. Eigene Berechnungen.",
        hinweise=["Nur Deutsche mit Wohnsitz in Deutschland, ab 8 Jahren. Jedes Feld hat einen eigenen Maßstab, beschriftet ist "
                  "der höchste Wert. Bei Sexualdelikten Jugendlicher geht es meist um pornografische Inhalte."],
        hinweise_website=[
            "Nur Deutsche mit Wohnsitz in Deutschland, ab 8 Jahren. Kinder unter 14 Jahren sind nicht strafmündig, die "
            "Polizei erfasst sie trotzdem. Wer bei derselben Straftat in einem Jahr mehrmals auffällt, zählt einmal.",
            f"Sexualdelikte: Von 1.000 Jungen zwischen 14 und 17 Jahren wurden {s.zahl(jugend.maennlich, 1)} verdächtigt, "
            f"davon {s.zahl(porno.maennlich, 1)} wegen pornografischer Inhalte. Dazu zählen auch verbotene Bilder und Videos "
            "von Minderjährigen, die man verbreitet, herstellt oder besitzt.",
            "Jedes Feld hat einen eigenen Maßstab, damit man überall gut erkennt, in welchem Alter die Rate am höchsten ist. Der "
            f"längste Balken steht bei Diebstahl für {s.zahl(tabellen['Diebstahl'].max().max(), 1)} von 1.000, bei Sexualdelikten für "
            f"{s.zahl(tabellen['Sexualdelikte'].max().max(), 1)}. Wer Straftaten miteinander vergleichen möchte, sollte "
            "deshalb auf die Zahlen achten, nicht auf die Länge der Balken.",
            "Drogendelikte: Seit April 2024 ist Cannabis für Erwachsene teilweise legal. Frühere Jahre sind deshalb nicht "
            "direkt vergleichbar.",
            "Die sechs Straftaten sind ausgewählt. Andere, etwa Beleidigung oder Raub, fehlen."],
        breite=s.SCHMAL, legende=[("Männlich", MAENNER, "flaeche"), ("Weiblich", FRAUEN, "flaeche")])
    probe = s.Grafik(hoehe=2000, **angaben)
    rest = probe.hoehe - (probe.unten - probe.oben)
    s.plt.close(probe.fig)
    g = s.Grafik(hoehe=round(rest + inhalt + 10), **angaben)
    ax = _flaeche(g)
    breite = (g.breite - 2 * g.RAND - alter_breite - (spalten - 1) * luecke) / spalten
    for i, (name, t) in enumerate(tabellen.items()):
        x = g.RAND + alter_breite + (i % spalten) * (breite + luecke)
        y = g.oben + (i // spalten) * (kopf + zeile * len(PHASEN) + abstand)
        g.text(x + breite / 2, y + 10, name, 16, s.NACHT, fett=True, ha="center")
        _pyramide(g, ax, t, x, y + kopf, breite, zeile, mitte=3, zahlen=42, px=13, nur_hoechste=True, stellen=1)
        if i % spalten == 0:
            for n, alter in enumerate(t.index[::-1]):
                g.text(g.RAND + 46, y + kopf + (n + 0.5) * zeile, alter, 13, s.TEXT2, ha="right", va="center_baseline")
    g.speichern(pd.concat([_als_tabelle(t, jahr, 1000).assign(straftat=name) for name, t in tabellen.items()]))


def alle(variante="bereinigt"):
    maenner_frauen()  # Grafik: 48_maenner_und_frauen_nach_land
    deutsche_nach_alter()  # Grafik: 56_deutsche_nach_alter_und_geschlecht
    deutsche_nach_straftat()  # Grafik: 59_deutsche_nach_straftat_und_alter
