"""Vergleiche einzelner Staatsbürgerschaften, auch mit unerwarteten Ergebnissen."""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

import analyse

from . import daten as d
from . import quellen as q
from . import stil as s

# Auswahl mit bewusst breiter Spanne; dieselbe Liste für alle Straftaten
AUSWAHL = ["Japan", "Indonesien", "Korea, Republik", "Philippinen", "China", "Indien", "Mexiko",
           "Österreich", "Frankreich", "USA", "Großbritannien/Nordirland", "Italien", "Niederlande",
           "Belgien", "Schweden", "Israel", "Georgien"]
NAMEN = {"Deutschland": "Deutsche", "Ausländer": "Alle Ausländer", "Korea, Republik": "Südkorea",
         "Großbritannien/Nordirland": "Großbritannien"}
LESEHILFE = ("Gezählt werden alle Tatverdächtigen, auch Touristen, Pendler, Durchreisende und "
             "Stationierungsstreitkräfte, die nicht zur gemeldeten Bevölkerung gehören – bei Nachbarstaaten und "
             "den USA kann das die Rate deutlich erhöhen.")
BEREINIGUNG = "Raten sind nicht nach Alter, Geschlecht, Einkommen oder Wohnort bereinigt."


def name(land):
    return NAMEN.get(land, land)


def intervall(n):
    """95-%-Intervall für eine Zählung (Poisson, Näherung nach Byar)"""
    n = np.asarray(n, dtype=float)
    unten = np.where(n > 0, n * (1 - 1 / (9 * np.maximum(n, 1)) - 1.96 / (3 * np.sqrt(np.maximum(n, 1)))) ** 3, 0)
    oben = (n + 1) * (1 - 1 / (9 * (n + 1)) + 1.96 / (3 * np.sqrt(n + 1))) ** 3
    return unten, oben


def lade(variante):
    t = analyse.baue(variante)
    unten, oben = intervall(t.tatverdaechtige)
    return t.assign(rate_unten=1e5 * unten / t.bevoelkerung, rate_oben=1e5 * oben / t.bevoelkerung)


def raten(daten, delikt, kurz, nummer):
    t = daten[daten.delikt == delikt]
    jahr = t.jahr.max()
    auswahl = t[(t.jahr == jahr) & t.land.isin([*AUSWAHL, "Deutschland", "Ausländer"])]
    auswahl = auswahl.sort_values("rate").reset_index(drop=True)
    fruehere = t[t.jahr < jahr]
    deutsch = auswahl.set_index("land").rate["Deutschland"]
    darunter = int(((auswahl.rate < deutsch) & ~auswahl.ist_aggregat).sum())
    gesamt = int((~auswahl.ist_aggregat).sum())

    g = s.Grafik(
        f"{nummer}_laender_{kurz}",
        f"{delikt}: Wer wird häufiger verdächtigt als Deutsche, wer seltener?",
        f"Tatverdächtige je 100.000 in Deutschland lebende Personen der jeweiligen Staatsbürgerschaft, {jahr}. "
        f"{darunter} der {gesamt} ausgewählten Staaten liegen unter dem Wert der Deutschen "
        f"({s.zahl(deutsch)}). Die Auswahl ist nicht repräsentativ.",
        f"{q.pks(jahr, 'Tabelle T62')}; {q.bevoelkerung_je_staat(jahr)}; eigene Berechnung.",
        hinweise=["Linien: statistische Unsicherheit (95 %). Gezählt sind auch Tatverdächtige ohne Wohnsitz in "
                  "Deutschland, etwa Touristen. Nicht nach Alter, Geschlecht oder Einkommen bereinigt."],
        hinweise_website=["Linien: statistische Unsicherheit (95 %) durch kleine Fallzahlen.", LESEHILFE + " " + BEREINIGUNG,
                  d.NENNER_REGISTER],
        breite=s.SCHMAL, hoehe=390 + 32 * len(auswahl),
        legende=[(str(jahr), s.LAND, "punkt"), (f"weniger als 20 Verdächtige ({jahr})", s.LAND, "ring"),
                 (f"Vorjahre {fruehere.jahr.min()}–{jahr - 1}", s.BLASS, "punkt")])
    ax = g.achse(156, g.oben + 34, 460, g.unten - g.oben - 74)
    # Ein einzelner Ausreißer darf die Skala nicht bestimmen
    werte = auswahl.rate.sort_values()
    grenze = 1.15 * max(auswahl.rate_oben)
    if werte.iloc[-1] > 2.5 * werte.iloc[-2]:
        grenze = 1.35 * auswahl.rate_oben.sort_values().iloc[-2]
    for i, z in auswahl.iterrows():
        farbe = s.DEUTSCH if z.land == "Deutschland" else s.NICHTDEUTSCH if z.land == "Ausländer" else s.LAND
        ax.plot([z.rate_unten, min(z.rate_oben, grenze)], [i, i], color=farbe, alpha=0.35, lw=s.pt(4),
                solid_capstyle="round", zorder=2)
        alt = fruehere[fruehere.land == z.land]
        ax.plot(alt.rate[alt.rate <= grenze], [i] * int((alt.rate <= grenze).sum()), "o", ms=s.pt(6),
                color=s.BLASS, mec="white", mew=s.pt(0.8), ls="", zorder=3)
        stellen = 1 if z.rate < 10 else 0
        if z.rate <= grenze:
            ax.plot(z.rate, i, "o", ms=s.pt(12), mfc="white" if z.tatverdaechtige < 20 else farbe,
                    mec=farbe if z.tatverdaechtige < 20 else "white", mew=s.pt(2), zorder=4, clip_on=False)
            ende = max(min(z.rate_oben, grenze), z.rate)
            ax.annotate(s.zahl(z.rate, stellen), (ende, i), xytext=(9, 0), textcoords="offset points",
                        va="center", fontsize=s.pt(13), fontweight="bold")
        else:
            ax.annotate(f"{s.zahl(z.rate, stellen)} →", (grenze, i), xytext=(0, 0), textcoords="offset points",
                        va="center", ha="right", fontsize=s.pt(13), fontweight="bold",
                        bbox={"fc": "white", "ec": "none", "pad": 2})
        y = g.oben + 34 + (i + 0.6) * (g.unten - g.oben - 74) / len(auswahl)
        g.text(724, y, s.zahl(z.tatverdaechtige), 13, s.TEXT2, ha="right")
        junge = z.anteil_maenner_15_bis_34
        g.text(814, y, "–" if pd.isna(junge) else f"{s.zahl(100 * junge)} %", 13, s.TEXT2, ha="right")
    g.text(724, g.oben + 14, "Verdächtige", 12.5, s.TEXT2, ha="right")
    g.text(814, g.oben - 2, "Männer", 12.5, s.TEXT2, ha="right")
    g.text(814, g.oben + 14, "15–34 J.", 12.5, s.TEXT2, ha="right")
    ax.axvline(deutsch, color=s.DEUTSCH, lw=s.pt(1.5), alpha=0.6, zorder=1)
    ax.set_yticks(range(len(auswahl)), [name(x) for x in auswahl.land])
    ax.tick_params(axis="y", labelcolor=s.TEXT, labelsize=s.pt(14))
    for beschriftung, land in zip(ax.get_yticklabels(), auswahl.land):
        if land in ("Deutschland", "Ausländer"):
            beschriftung.set_fontweight("bold")
    ax.set_ylim(-0.6, len(auswahl) - 0.4)
    ax.set_xlim(-0.016 * grenze, grenze)  # Platz für Marken bei null
    ax.invert_yaxis()
    ax.xaxis.set_major_formatter(lambda v, _: s.zahl(v))
    s.gitter(ax, "x")
    spalten = ["land", "jahr", "tatverdaechtige", "bevoelkerung", "rate", "rate_unten", "rate_oben",
               "anteil_maenner_15_bis_34"]
    g.speichern(t[t.land.isin(auswahl.land)][spalten])


def _punktwolke(ax, t, spalte, markiert, versatz=None, px=12.5):
    versatz = versatz or {}
    hervor = t.land.isin(markiert)
    ax.scatter(t[spalte][~hervor], t.faktor[~hervor], s=s.pt(9) ** 2, color=s.BLASS, edgecolors="white",
               linewidths=s.pt(1), zorder=3)
    ax.scatter(t[spalte][hervor], t.faktor[hervor], s=s.pt(12) ** 2, color=s.NICHTDEUTSCH,
               edgecolors="white", linewidths=s.pt(1.5), zorder=4)
    for z in t[hervor].itertuples():
        dx, dy, ha = versatz.get(z.land, (8, 0, "left"))
        ax.annotate(name(z.land), (getattr(z, spalte), z.faktor), xytext=s.versatz(dx, dy),
                    textcoords="offset points", ha=ha, va="center", fontsize=s.pt(px), zorder=5)
    ax.set_yscale("log", base=2)
    # die Skala umfasst immer alle Punkte
    ax.set_ylim(min(1 / 8, t.faktor.min() / 1.15), max(8, t.faktor.max()) * 1.15)
    ax.set_yticks([1 / 8, 1 / 4, 1 / 2, 1, 2, 4, 8, 16],
                  ["⅛×", "¼×", "½×", "1×", "2×", "4×", "8×", "16×"])
    ax.minorticks_off()
    ax.axhline(1, color=s.DEUTSCH, lw=s.pt(1.5), zorder=1)
    s.gitter(ax, "both")


def _je_land(daten, delikt="Körperverletzung"):
    t = daten[(daten.jahr == daten.jahr.max()) & (daten.delikt == delikt)]
    deutsch = t.rate[t.land == "Deutschland"].iloc[0]
    return t[~t.ist_aggregat].assign(faktor=lambda x: x.rate / deutsch)


def _merkmale(land, jahr):
    """Alter, Arbeit und Abschluss einer Staatsbürgerschaft in Deutschland am Jahresende"""
    alter = d.lies("bevoelkerung_alter")
    alter = alter[(alter.jahr == jahr) & (alter.land == land)]
    x = alter.pivot(index="altersgruppe", columns="geschlecht", values="anzahl")
    beginn = x.index.str.extract(r"(\d+)", expand=False).astype(int)
    arbeit = d.lies("arbeitsmarkt")
    arbeit = arbeit[(arbeit.jahr == jahr) & (arbeit.land == land)].set_index("merkmal")
    alle_, vollzeit = arbeit.loc["insgesamt"], arbeit.vollzeit_anzahl
    return {
        "einwohner": x.insgesamt.sum(),
        "junge_maenner": 100 * x.maennlich[(beginn >= 15) & (beginn < 35)].sum() / x.insgesamt.sum(),
        "arbeitslose": 100 * alle_.arbeitslose / x.insgesamt[(beginn >= 15) & (beginn < 65)].sum(),
        "lohn": alle_.medianentgelt,
        "studienabschluss": 100 * vollzeit["akademisch"] / vollzeit["insgesamt"],
        "vollzeitbeschaeftigte": vollzeit["insgesamt"],
        "abschluss_unbekannt": 100 - 100 * vollzeit[["akademisch", "berufsabschluss", "ohne_abschluss"]].sum()
        / vollzeit["insgesamt"]}


def algerier_und_marokkaner(jahr=2025):
    gruppen = {"Deutschland": ("Deutsche", s.DEUTSCH), "Marokko": ("Marokkaner", s.farbe("marokko")),
               "Algerien": ("Algerier", s.NICHTDEUTSCH)}
    raten = d.bereinigt_ansaessig(jahr, "899000")
    merkmale = d.lies("bevoelkerung_merkmale")
    duldung = 100 * merkmale[merkmale.jahr == jahr].set_index("land").anteil_duldung
    t = pd.DataFrame({land: {"rate_bereinigt": raten[land]} | _merkmale(land, jahr) | {"geduldet": duldung.get(land)}
                      for land in gruppen}, dtype=float).T
    mar, alg = t.loc["Marokko"], t.loc["Algerien"]
    if not (alg.rate_bereinigt > 3 * mar.rate_bereinigt and abs(alg.junge_maenner - mar.junge_maenner) < 3
            and abs(alg.lohn / mar.lohn - 1) < .03 and alg.geduldet > 2 * mar.geduldet):
        raise ValueError("Grafik 51: Titel oder Untertitel stimmt nicht mehr")
    prozent = (75, lambda v: f"{s.zahl(v)} %")
    zeilen = (
        ("rate_bereinigt", "Kriminalitätsrate", "bereinigt nach Alter und Geschlecht", 28,
         lambda v: f"{s.zahl(v, 1 if 1.05 < v < 9.95 else 0)}×"),
        ("junge_maenner", "Junge Männer", "15 bis 34 Jahre, an allen", *prozent),
        ("arbeitslose", "Arbeitslose", "an den 15- bis 64-Jährigen", *prozent),
        ("lohn", "Mittlerer Lohn", "brutto im Monat, Vollzeit", 5200, lambda v: f"{s.zahl(v)} €"),
        ("studienabschluss", "Studienabschluss", "an den Vollzeitbeschäftigten", *prozent),
        ("geduldet", "Nur geduldet", "müssten eigentlich ausreisen", *prozent))
    g = s.Grafik(
        "51_algerier_und_marokkaner",
        "Algerier haben eine viel höhere Kriminalitätsrate als Marokkaner",
        "Dabei verdienen beide Gruppen in Deutschland ähnlich viel, und der Anteil junger Männer ist fast gleich. Algerier "
        "sind häufiger nur geduldet.",
        f"{q.pks(jahr, 'Belastungszahlen')}; {q.bundestag('21/6365')}; "
        f"{q.destatis(q.register(f'{jahr - 1}–{jahr}'), q.fortschreibung(f'{jahr - 1}–{jahr}'))}; Statistik der "
        f"Bundesagentur für Arbeit, Dezember {jahr} (statistik.arbeitsagentur.de). Eigene Berechnungen.",
        hinweise=[f"Kriminalitätsrate: Verdacht auf Straßenkriminalität {jahr}, nur Menschen mit Wohnsitz in Deutschland. "
                  f"Nur geduldet: Abschiebung vorerst ausgesetzt. Übrige Angaben: Ende {jahr}."],
        hinweise_website=[
            "Algerier und Marokkaner in Deutschland ähneln sich bei Alter, Arbeitslosigkeit und Lohn, haben aber sehr "
            "verschiedene Kriminalitätsraten. Woran das liegt, zeigt die Grafik nicht.",
            d.STRASSENKRIMINALITAET,
            "Nur geduldet ist, wer Deutschland eigentlich verlassen müsste, aber vorerst nicht abgeschoben wird, zum Beispiel "
            "weil Papiere fehlen. Die meisten übrigen Algerier und Marokkaner haben ein Aufenthaltsrecht oder warten auf die "
            "Entscheidung über ihren Asylantrag. Wie viele der Tatverdächtigen geduldet sind, geht aus den Daten nicht "
            "hervor. Für Deutsche gibt es keine Duldung, deshalb fehlt dort ihr Punkt.",
            f"In Deutschland sind rund {s.zahl(round(alg.einwohner, -3))} Algerier und {s.zahl(round(mar.einwohner, -3))} "
            "Marokkaner gemeldet. Weil die Zahl der Algerier klein ist und sich schnell ändert, ist ihre Rate weniger genau "
            "als die größerer Gruppen.",
            "Als Studienabschluss zählt ein abgeschlossenes Studium (akademischer Berufsabschluss). Wer noch studiert, ist "
            "damit nicht gemeint.",
            f"Lohn und Abschluss sind nur für Vollzeitbeschäftigte bekannt: rund "
            f"{s.zahl(round(alg.vollzeitbeschaeftigte, -2))} Algerier und {s.zahl(round(mar.vollzeitbeschaeftigte, -2))} "
            f"Marokkaner. Bei {s.zahl(alg.abschluss_unbekannt)} % der Algerier, {s.zahl(mar.abschluss_unbekannt)} % der Marokkaner "
            f"und {s.zahl(t.abschluss_unbekannt['Deutschland'])} % der Deutschen fehlt die Angabe zum Abschluss.",
            "Der Anteil der Arbeitslosen ist nicht die amtliche Arbeitslosenquote; diese bezieht sich nur auf Erwerbspersonen.",
            "Wer eingebürgert ist, zählt als deutsch."],
        breite=s.SCHMAL, hoehe=840, legende=[(name, farbe, "punkt") for name, farbe in gruppen.values()])
    links, rechts = 300, 790

    def linie(x1, x2, y, farbe, dicke):
        g.fig.add_artist(Line2D([x1 / g.breite, x2 / g.breite], [1 - y / g.hoehe] * 2, color=farbe, lw=s.pt(dicke),
                                transform=g.fig.transFigure, zorder=0))

    y = g.oben + 34
    for i, (spalte, name, zusatz, ende, form) in enumerate(zeilen):
        if i == 1:  # Platz für die Erklärung unter der Rate
            y += 40
        g.text(links - 26, y - 9, name, 15, s.TEXT, ha="right", fett=True)
        g.text(links - 26, y + 10, zusatz, 12, s.LAND, ha="right")
        punkte = sorted((links + (rechts - links) * t.at[land, spalte] / ende, t.at[land, spalte], farbe)
                        for land, (_, farbe) in gruppen.items() if pd.notna(t.at[land, spalte]))
        linie(links, rechts, y, s.GITTER, 1)
        linie(punkte[0][0], punkte[-1][0], y, s.BLASS, 4)
        for k in range(len(punkte) - 1):  # fast gleiche Werte: Punkte so weit auseinander, dass beide zu sehen sind
            if (fehlt := 11 - punkte[k + 1][0] + punkte[k][0]) > 0:
                punkte[k] = (punkte[k][0] - fehlt / 2, *punkte[k][1:])
                punkte[k + 1] = (punkte[k + 1][0] + fehlt / 2, *punkte[k + 1][1:])
        orte, abstand = [p[0] for p in punkte], 62 if spalte == "lohn" else 42 if spalte == "arbeitslose" else 44
        for _ in range(50):  # Zahlen auseinanderschieben, bis sie sich nicht überdecken
            for k in range(len(orte) - 1):
                if (fehlt := abstand - orte[k + 1] + orte[k]) > 0:
                    orte[k] -= fehlt / 2
                    orte[k + 1] += fehlt / 2
        for (x, wert, farbe), ort in zip(punkte, orte):
            g.fig.add_artist(Line2D([x / g.breite], [1 - y / g.hoehe], marker="o", ms=s.pt(17), color=farbe, mec="white",
                                    mew=s.pt(1.5), transform=g.fig.transFigure))
            g.text(ort, y - 21, form(wert), 13.5, s.TEXT, ha="center", fett=True)
        if i == 0:
            x = punkte[-1][0]
            g.fig.add_artist(FancyArrowPatch(
                (x / g.breite, 1 - (y + 36) / g.hoehe), (x / g.breite, 1 - (y + 12) / g.hoehe),
                transform=g.fig.transFigure, arrowstyle="-|>", mutation_scale=s.pt(16), lw=s.pt(1.6), color=s.TEXT,
                shrinkA=0, shrinkB=0))
            g.text(rechts, y + 48, f"{form(alg.rate_bereinigt)[:-1]}-mal so hoch wie bei Deutschen", 13.5, s.TEXT, ha="right")
        y += 66
    g.speichern(t.rename_axis("land").reset_index())


def alle(variante="bereinigt"):
    algerier_und_marokkaner()  # Grafik: 51_algerier_und_marokkaner
