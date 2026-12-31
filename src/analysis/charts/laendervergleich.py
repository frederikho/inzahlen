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
# Westeuropa (EU-Staaten vor 2004 ohne Deutschland, dazu Schweiz und Großbritannien), USA, Kanada, Australien.
# Norwegen, Island und Neuseeland fehlen: weniger als 10.000 Menschen in Deutschland, keine Raten
WESTLICH = ["Belgien", "Dänemark", "Finnland", "Frankreich", "Griechenland", "Großbritannien/Nordirland", "Irland",
            "Italien", "Luxemburg", "Niederlande", "Österreich", "Portugal", "Schweden", "Schweiz", "Spanien",
            "USA", "Kanada", "Australien"]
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


def westliche(daten, datei, schluessel, titel, straftat, hinweise, hinweis_bild="", skala=4,
              jahre=(2023, 2024, 2025), andere=""):
    """Westliche Staaten nach fester Regel, Rate als Vielfaches der Rate Deutscher. Mehrere Jahre werden
    zusammengezählt (Tatverdächtige und Bevölkerung)."""
    teile = []
    for jahr in jahre:
        bev = daten[(daten.jahr == jahr) & (daten.delikt == "Raub")].set_index("land").bevoelkerung  # je Straftat gleich
        teile.append(pd.DataFrame({"tatverdaechtige": d.nationalitaeten(jahr, schluessel), "bevoelkerung": bev})
                     .loc[[*WESTLICH, "Deutschland", "Ausländer"]])
    t = sum(teile).rename_axis("land")
    unten, oben = intervall(t.tatverdaechtige)
    t = t.assign(rate=1e5 * t.tatverdaechtige / t.bevoelkerung, rate_unten=1e5 * unten / t.bevoelkerung,
                 rate_oben=1e5 * oben / t.bevoelkerung)
    jahr = str(jahre[0]) if len(jahre) == 1 else f"{jahre[0]}–{jahre[-1]}"
    if fehlt := set(WESTLICH) - set(t.index[t.rate.notna()]):
        raise ValueError(f"{datei}: ohne Rate: {fehlt}")
    deutsch = t.rate["Deutschland"]
    t = t.assign(faktor=t.rate / deutsch, faktor_unten=t.rate_unten / deutsch, faktor_oben=t.rate_oben / deutsch)
    west = t.loc[WESTLICH]
    darueber = int((west.faktor > 1).sum())
    if darueber < 0.6 * len(west):
        raise ValueError(f"{datei}: „meist höher“ stimmt nicht mehr: {darueber} von {len(west)}")
    zusammen = 1e5 * west.tatverdaechtige.sum() / west.bevoelkerung.sum() / deutsch
    # Modellrechnung: Anteil der Tatverdächtigen ohne Wohnsitz in Deutschland wie bei allen Ausländern
    alle_tv = d.zeitreihe(schluessel, "tatverdaechtige_ab_8").loc[list(jahre)].sum()
    mit_wohnsitz = sum(d.ansaessige(schluessel, j) for j in jahre)
    ohne = {k: 1 - mit_wohnsitz[k] / alle_tv[k] for k in ("deutsch", "nichtdeutsch")}
    modell = int((west.faktor * (1 - ohne["nichtdeutsch"]) / (1 - ohne["deutsch"]) > 1).sum())
    # Staaten, deren Unterschied zu Deutschen im 95-%-Bereich des Zufalls liegt; stehen im Bildhinweis
    offen = [name(x) for x in west.sort_values("faktor").index if west.faktor_unten[x] <= 1 <= west.faktor_oben[x]]
    offen = " und ".join([", ".join(offen[:-1]), offen[-1]]) if len(offen) > 1 else "".join(offen)
    zeilen = t.loc[[*WESTLICH, "Deutschland"]].sort_values("faktor")
    g = s.Grafik(
        datei,
        titel,
        f"{straftat} in Deutschland {jahr} laut Polizeilicher Kriminalstatistik: Tatverdächtige je hier lebende "
        "Person der jeweiligen Staatsbürgerschaft, im Vergleich zu Deutschen (1×).",
        f"{q.pks(jahr, 'Tabelle T62')}; {q.bevoelkerung_je_staat(jahr)}; eigene Berechnung.",
        hinweise=[f"Alle Ausländer zusammen: {s.zahl(t.faktor['Ausländer'], 1)}×. Gezählt sind auch Tatverdächtige ohne "
                  f"Wohnsitz in Deutschland (bei allen Ausländern {s.zahl(100 * ohne['nichtdeutsch'])}\u00a0%), etwa Touristen. "
                  + (f"Statistisch nicht gesichert ist der Unterschied zu Deutschen bei {offen}. " if offen else "")
                  + f"{hinweis_bild}Nicht nach Alter und Geschlecht bereinigt."],
        hinweise_website=[
            "Gezeigt sind Westeuropa (die EU-Staaten vor der Erweiterung 2004 ohne Deutschland, dazu die Schweiz und "
            "Großbritannien) sowie die USA, Kanada und Australien. Für Staaten mit weniger als 10.000 Menschen in "
            "Deutschland, etwa Norwegen oder Neuseeland, berechnen wir keine Raten.",
            f"{darueber} der {len(west)} Staaten liegen über dem Wert der Deutschen. Zusammen haben sie das "
            f"{s.zahl(zusammen, 1)}-Fache der Rate Deutscher, alle Ausländer das "
            f"{s.zahl(t.faktor['Ausländer'], 1)}-Fache. " + andere,
            "Gezählt werden alle Tatverdächtigen, auch Touristen, Pendler, Durchreisende und stationierte Soldaten. Sie "
            "fehlen in der Bevölkerungszahl, das erhöht die Raten. Wie viele es je Staat sind, veröffentlicht das BKA für "
            f"diese Staaten nicht. Von allen ausländischen Tatverdächtigen hatten {jahr} rund "
            f"{s.zahl(100 * ohne['nichtdeutsch'])} % keinen bekannten Wohnsitz in Deutschland. Wäre der Anteil überall "
            f"gleich hoch, lägen ohne diese Personen noch {modell} von {len(west)} Staaten über dem Wert "
            "der Deutschen.",
            BEREINIGUNG + " Für alle Ausländer zusammen gibt es "
            "[nach Alter und Geschlecht bereinigte Raten](grafik:alters-und-geschlechtsbereinigte-raten).",
            *([f"Statistisch nicht gesichert heißt: Der Unterschied zu Deutschen könnte Zufall sein, weil aus diesen "
               f"Staaten wenige Tatverdächtige kommen oder der Unterschied klein ist (95-%-Bereich). Das gilt für {offen}."]
              if offen else []),
            *hinweise,
            d.NENNER_REGISTER],
        breite=s.SCHMAL, hoehe=330 + 30 * len(zeilen),
        legende=[("Rate", s.NICHTDEUTSCH, "punkt"),
                 ("wie Deutsche", s.DEUTSCH, "linie")])
    ax = g.achse(160, g.oben, 654, g.unten - g.oben - 36)
    ax.axvline(1, color=s.DEUTSCH, lw=s.pt(1.5), zorder=1)
    for i, z in enumerate(zeilen.itertuples()):
        ist_deutsch = z.Index == "Deutschland"
        ax.plot(z.faktor, i, "o", ms=s.pt(14), color=s.DEUTSCH if ist_deutsch else s.NICHTDEUTSCH, mec="white",
                mew=s.pt(1.5), zorder=4)
        links = z.faktor < 1  # Zahl auf der Seite, die von der blauen Linie wegzeigt
        ax.annotate(f"{s.zahl(z.faktor, 1)}×", (z.faktor, i),
                    xytext=s.versatz(-12 if links else 14, 0), textcoords="offset points",
                    va="center", ha="right" if links else "left", fontsize=s.pt(13), fontweight="bold")
    ax.set_yticks(range(len(zeilen)), [name(x) for x in zeilen.index])
    ax.tick_params(axis="y", labelcolor=s.TEXT, labelsize=s.pt(14))
    ax.get_yticklabels()[list(zeilen.index).index("Deutschland")].set_fontweight("bold")
    ax.set_ylim(len(zeilen) - 0.4, -0.6)
    ax.set_xlim(0, skala)
    marken = np.arange(0, skala + 0.1, 1 if skala > 2.5 else 0.5)
    ax.set_xticks(marken, [f"{s.zahl(m, 0 if m == int(m) else 1)}×" for m in marken])
    if zeilen.faktor.max() > 0.94 * skala:
        raise ValueError(f"{datei}: Werte passen nicht mehr auf die Skala")
    s.gitter(ax, "x")
    g.speichern(t.reset_index().assign(jahre=jahr)[["land", "jahre", "tatverdaechtige", "bevoelkerung", "rate", "faktor"]])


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


def algerier_und_aegypter(jahre=(2023, 2024, 2025)):
    jahr = max(jahre)
    gruppen = {"Deutschland": ("Deutsche", s.DEUTSCH), "Ägypten": ("Ägypter", s.farbe("aegypten")),
               "Algerien": ("Algerier", s.NICHTDEUTSCH)}
    raten = d.bereinigt_mehrere_jahre(jahre, "890000")
    t = pd.DataFrame({land: {"rate_bereinigt": raten[land]} | _merkmale(land, jahr) for land in gruppen}).T
    aeg, alg = t.loc["Ägypten"], t.loc["Algerien"]
    if not (alg.rate_bereinigt > 4 * aeg.rate_bereinigt and aeg.junge_maenner > alg.junge_maenner
            and aeg.lohn > alg.lohn and aeg.studienabschluss > alg.studienabschluss):
        raise ValueError("Grafik 51: Titel oder Untertitel stimmt nicht mehr")
    zeitraum = f"{min(jahre)}–{jahr}"
    prozent = (75, lambda v: f"{s.zahl(v)} %")
    zeilen = (
        ("rate_bereinigt", "Kriminalitätsrate", "bereinigt nach Alter und Geschlecht", 13,
         lambda v: f"{s.zahl(v, 1 if 1.05 < v < 9.95 else 0)}×"),
        ("junge_maenner", "Junge Männer", "15 bis 34 Jahre, an allen", *prozent),
        ("arbeitslose", "Arbeitslose", "an den 15- bis 64-Jährigen", *prozent),
        ("lohn", "Mittlerer Lohn", "brutto im Monat, Vollzeit", 5200, lambda v: f"{s.zahl(v)} €"),
        ("studienabschluss", "Studienabschluss", "an den Vollzeitbeschäftigten", *prozent))
    g = s.Grafik(
        "51_algerier_und_aegypter",
        "Algerier haben eine viel höhere Kriminalitätsrate als Ägypter",
        "Dabei sind unter den Ägyptern in Deutschland mehr junge Männer. Sie verdienen aber auch mehr und haben häufiger "
        "einen Studienabschluss.",
        f"{q.pks(zeitraum, 'Tabellen T62 und T40')}; {q.bevoelkerung_je_staat(jahr)}; Statistik der Bundesagentur für "
        f"Arbeit, Dezember {jahr} (statistik.arbeitsagentur.de). Eigene Berechnungen.",
        hinweise=[f"Kriminalitätsrate: Tatverdächtige je Einwohner {zeitraum}, ohne ausländerrechtliche Verstöße. Die Rate der "
                  "Algerier ist vermutlich überhöht, weil Tatverdächtige ohne Wohnsitz in Deutschland mitzählen. Übrige "
                  f"Angaben nach Staatsbürgerschaft, Ende {jahr}."],
        hinweise_website=[
            "Der Vergleich zeigt zwei Länder derselben Region mit vielen jungen Männern, aber sehr verschiedenen "
            "Raten. Ob Lohn, Bildung oder etwas anderes den Unterschied verursacht, lässt sich daraus nicht ableiten.",
            f"Die beiden Länder sind ausgewählte Beispiele: Von den nordafrikanischen Ländern hat Ägypten die niedrigste und "
            f"Algerien die höchste Rate. Dazwischen liegen Marokko ({s.zahl(raten['Marokko'], 1)}×), Tunesien "
            f"({s.zahl(raten['Tunesien'], 1)}×) und Libyen ({s.zahl(raten['Libyen'], 1)}×).",
            f"In Deutschland sind rund {s.zahl(round(alg.einwohner, -3))} Algerier und {s.zahl(round(aeg.einwohner, -3))} "
            "Ägypter gemeldet. Tatverdächtige ohne Wohnsitz in Deutschland zählen bei der Rate mit, bei den Einwohnern aber "
            "nicht. Wie viele es je Staatsbürgerschaft sind, veröffentlicht das Bundeskriminalamt nicht.",
            "Als Studienabschluss zählt ein abgeschlossenes Studium (akademischer Berufsabschluss). Wer noch studiert, ist "
            "damit nicht gemeint.",
            f"Lohn und Abschluss sind nur für Vollzeitbeschäftigte bekannt: rund "
            f"{s.zahl(round(alg.vollzeitbeschaeftigte, -2))} Algerier und {s.zahl(round(aeg.vollzeitbeschaeftigte, -2))} "
            f"Ägypter. Bei {s.zahl(alg.abschluss_unbekannt)} % der Algerier, {s.zahl(aeg.abschluss_unbekannt)} % der Ägypter und "
            f"{s.zahl(t.abschluss_unbekannt['Deutschland'])} % der Deutschen fehlt die Angabe zum Abschluss.",
            "Der Anteil der Arbeitslosen ist nicht die amtliche Arbeitslosenquote; diese bezieht sich nur auf Erwerbspersonen.",
            "Wer eingebürgert ist, zählt als deutsch."],
        breite=s.SCHMAL, hoehe=780, legende=[(name, farbe, "punkt") for name, farbe in gruppen.values()])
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
                        for land, (_, farbe) in gruppen.items())
        linie(links, rechts, y, s.GITTER, 1)
        linie(punkte[0][0], punkte[-1][0], y, s.BLASS, 4)
        orte, abstand = [p[0] for p in punkte], 62 if spalte == "lohn" else 38 if spalte == "arbeitslose" else 44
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
    daten = lade(variante)
    algerier_und_aegypter()  # Grafik: 51_algerier_und_aegypter
    westliche(daten, "12_westliche_laender", "890000",  # Grafik: 12_westliche_laender
              "Auch westliche Ausländer haben meist höhere Kriminalitätsraten als Deutsche", "Alle Straftaten",
              [],
              hinweis_bild="Ohne ausländerrechtliche Verstöße. ",
              andere="Eine weitere Grafik zeigt [nur Sachbeschädigung](grafik:westliche-auslaender-sachbeschaedigung).")
    westliche(daten, "49_westliche_laender_sachbeschaedigung", "674000",  # Grafik: 49_westliche_laender_sachbeschaedigung
              "Sachbeschädigung: Westliche Ausländer haben meist höhere Raten als Deutsche", "Sachbeschädigung",
              ["Drei Jahre sind zusammengezählt, weil aus einigen Staaten nur wenige Tatverdächtige kommen. In einzelnen "
               "Jahren schwankt das Ergebnis deutlich."],
              skala=2.5, andere="Eine weitere Grafik zeigt [alle Straftaten zusammen](grafik:westliche-auslaender).")
