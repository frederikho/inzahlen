"""Anteile an allen Tatverdächtigen (absolut statt relativ) und Altersaufbau."""

import pandas as pd
from matplotlib.patches import FancyArrowPatch, Rectangle

import analyse
import laender

from . import daten as d
from . import quellen as q
from . import stil as s

REST = s.farbe("uebrige_auslaender")


def prozent(wert, stellen=1):
    return f"{s.zahl(wert, stellen)} %"


def deutsch_nichtdeutsch(jahr=2025):
    bev = d.lies("tvbz_bevoelkerung")
    bev = bev[(bev.jahr == jahr) & (bev.geschlecht == "insgesamt")].groupby("gruppe").anzahl.sum()
    zeilen = [("Bevölkerung", bev["deutsch"], bev["nichtdeutsch"])]
    # ohne die Gesamtzahl mit ausländerrechtlichen Verstößen (betreffen fast nur Ausländer) und
    # ohne die gefährliche Körperverletzung, die in der Körperverletzung enthalten ist
    # Auswahl: große Deliktgruppen und schwere Taten, mit Anteilen über und unter dem Gesamtwert
    namen = d.OFFENCE | d.OFFENCE_TVBZ
    for schluessel in ("890000", "****00", "220000", "510000", "673000", "730000", "674000", "100000", "210000",
                       "000000"):
        n = d.ansaessige(schluessel, jahr)
        zeilen.append((namen[schluessel], n["deutsch"], n["nichtdeutsch"]))
    t = pd.DataFrame(zeilen, columns=["kategorie", "deutsch", "nichtdeutsch"])
    t["anteil_nichtdeutsch"] = 100 * t.nichtdeutsch / (t.deutsch + t.nichtdeutsch)
    # Bevölkerung und Gesamtzeile fest, die Straftaten nach Anteil
    t = pd.concat([t.iloc[:2], t.iloc[2:].sort_values("anteil_nichtdeutsch")], ignore_index=True)
    if not 1.8 < t.anteil_nichtdeutsch[1] / t.anteil_nichtdeutsch[0] < 2.2:
        raise ValueError("Grafik 07: „etwa doppelt so stark“ im Titel stimmt nicht mehr")
    alle = d.nationalitaeten(jahr, "890000")
    mit_nichtansaessigen = 100 * (1 - alle["Deutschland"] / alle["Tatverdächtige insgesamt"])

    g = s.Grafik(
        "07_anteil_deutsche_nichtdeutsche",
        "Ausländer sind unter Tatverdächtigen etwa doppelt so stark vertreten wie in der Bevölkerung",
        f"Anteil an den Tatverdächtigen mit Wohnsitz in Deutschland {jahr}, Personen ab 8 Jahren.",
        f"{q.pks(jahr, 'Tatverdächtigenbelastungszahlen T40/T50 und Bevölkerungstabellen')}.",
        hinweise=["Nicht bereinigt nach Alter, Geschlecht, Einkommen oder anderen Faktoren."],
        hinweise_website=[
            "Gezählt werden nur Tatverdächtige mit Wohnsitz in Deutschland, damit der Vergleich mit der Bevölkerung passt. "
            "Touristen sowie Menschen ohne festen oder mit unbekanntem Wohnsitz sind also nicht enthalten.",
            "In Medienberichten stehen oft höhere Anteile, weil dort alle Tatverdächtigen zählen. "
            f"[So gerechnet](grafik:von-1000-tatverdaechtigen) wären {s.zahl(mit_nichtansaessigen)} statt "
            f"{s.zahl(t.anteil_nichtdeutsch[1])} Prozent der Tatverdächtigen Ausländer.",
            "Ausländerrechtliche Verstöße, etwa unerlaubte Einreise, sind nicht enthalten, weil sie fast nur "
            "Ausländer begehen können.",
            "Gezeigt sind häufige und besonders schwere Straftaten, nicht alle. Wer wegen mehrerer Straftaten verdächtigt "
            "wird, zählt bei jeder mit, insgesamt aber nur einmal.",
            "„Sexualdelikte insgesamt“ umfasst alle Straftaten gegen die sexuelle Selbstbestimmung, auch die "
            "Verbreitung pornografischer Inhalte.",
            "Ausländer sind im Schnitt [jünger und häufiger männlich](grafik:altersaufbau) als Deutsche. Das erklärt "
            "rechnerisch [einen Teil des Unterschieds](grafik:alters-und-geschlechtsbereinigte-raten). Auch Einkommen und "
            "andere Faktoren sind nicht berücksichtigt.",
            q.LEBEN,
            "Das Bundeskriminalamt veröffentlicht für Tatverdächtige mit Wohnsitz in Deutschland nur Raten je 100.000 "
            "Einwohner. Die Zahl der Tatverdächtigen haben wir daraus zurückgerechnet."],
        breite=s.SCHMAL, hoehe=850,
        legende=[("Deutsche", s.DEUTSCH, "flaeche"), ("Ausländer", s.NICHTDEUTSCH, "flaeche")])
    links, breite, balken = 304, 510, 36
    abstand = (g.unten - g.oben - 36) / len(t)
    for i, z in t.iterrows():
        y = g.oben + i * abstand + 18 * min(i, 2)  # Bevölkerung und Gesamtzeile abgesetzt
        anteil = z.anteil_nichtdeutsch / 100
        grenze = links + breite * (1 - anteil)
        for x0, x1, farbe, wert, textfarbe in (
                (links, grenze - 1, s.DEUTSCH, 1 - anteil, "white"),
                (grenze + 1, links + breite, s.NICHTDEUTSCH, anteil, s.AUF_HELL)):
            g.fig.add_artist(Rectangle((x0 / g.breite, 1 - (y + balken) / g.hoehe), (x1 - x0) / g.breite,
                                       balken / g.hoehe, color=farbe, alpha=0.55 if i == 0 else 1, lw=0,
                                       transform=g.fig.transFigure))
            g.text(x0 + 10, y + balken / 2, prozent(100 * wert, 0), 15, s.AUF_HELL if i == 0 else textfarbe,
                   fett=True)
        g.text(links - 14, y + balken / 2, z.kategorie.replace(" ohne ", "\nohne "), 14, ha="right", fett=i < 2)
    g.speichern(t)


# lange Gruppennamen in Grafik 09 auf zwei Zeilen
ZEILEN = {"Naher Osten und Nordafrika": ("Naher Osten", "und Nordafrika"),
          "Afrika südlich der Sahara": ("Afrika südlich", "der Sahara")}


def _auf_tausend(werte) -> list[int]:
    """Auf 1.000 gerundet, Summe genau 1.000 (größte Reste)"""
    genau = [1000 * w / sum(werte) for w in werte]
    ganz = [int(x) for x in genau]
    for i in sorted(range(len(genau)), key=lambda i: ganz[i] - genau[i])[:1000 - sum(ganz)]:
        ganz[i] += 1
    return ganz


def tausend_tatverdaechtige(jahr=2025):
    n = d.nationalitaeten(jahr, "890000")
    bekannte = d.lies("laender").set_index("land")
    einzeln = n.drop(["Tatverdächtige insgesamt", "Ausländer", "Deutschland"])
    regionen = einzeln.groupby([laender.region(x, bekannte) for x in einzeln.index]).sum()
    if regionen.sum() != n["Ausländer"] or n["Deutschland"] + n["Ausländer"] != n["Tatverdächtige insgesamt"]:
        raise ValueError("Grafik 09: Die Gruppen ergeben nicht alle Tatverdächtigen")
    eu = einzeln[[x in laender.WEITERE_EU or (x in bekannte.index and bool(bekannte.eu[x])) for x in einzeln.index]].sum()
    regionen = regionen.sort_values(ascending=False)
    regionen = pd.concat([regionen.drop("Übrige"), regionen[["Übrige"]]])
    t = pd.DataFrame({"gruppe": ["Deutsche", *regionen.index], "tatverdaechtige": [n["Deutschland"], *regionen]})
    t["von_1000"] = _auf_tausend(t.tatverdaechtige.tolist())
    deutsche = int(t.von_1000[0])
    einwohner = d.einwohner().loc[jahr + 1]  # Ende des Berichtsjahrs
    spalten, links = 40, 232
    kante = (806 - links) / spalten
    reihen = -(-t.von_1000 // spalten)
    hoehen = [max(r * kante, 42 if name in ZEILEN else 0) for r, name in zip(reihen, t.gruppe)]
    abstand = [0, 26] + [14] * (len(t) - 2)
    g = s.Grafik(
        "09_von_1000_tatverdaechtigen",
        f"Von 1.000 Tatverdächtigen sind {deutsche} Deutsche und {1000 - deutsche} Ausländer",
        f"Alle Straftaten in Deutschland {jahr}. Zum Vergleich: Von 1.000 Einwohnern sind "
        f"{s.zahl(1000 * einwohner.nichtdeutsch / einwohner.insgesamt)} Ausländer.",
        f"{q.pks(jahr, 'Tabellen T62 und T40/T50')}; {q.destatis(q.fortschreibung(jahr))}; eigene Berechnung.",
        hinweise=["Ohne ausländerrechtliche Verstöße. Gezählt sind auch Tatverdächtige ohne Wohnsitz in Deutschland, etwa "
                  f"Touristen. Ohne sie wären es {s.zahl(1000 * _anteil_ansaessig(jahr))} Ausländer. "
                  "Nicht nach Alter und Geschlecht bereinigt. Die Türkei zählt hier zum Nahen Osten."],
        hinweise_website=[
            f"Ein Kästchen steht für einen von 1.000 Tatverdächtigen. Insgesamt waren es "
            f"{s.zahl(n['Tatverdächtige insgesamt'])}.",
            "Die Grafik zeigt, wie groß die Gruppen unter den Tatverdächtigen sind. Wie oft jemand aus einer Gruppe "
            "verdächtigt wird, zeigt sie nicht: Europa steht auch deshalb weit oben, weil viele Europäer in Deutschland "
            "leben. [Eine hohe Rate bedeutet nicht automatisch einen großen Anteil](grafik:rate-und-anteil).",
            f"Von den {t.von_1000[t.gruppe == 'Europa'].item()} Tatverdächtigen aus Europa kommen "
            f"{s.zahl(1000 * eu / n['Tatverdächtige insgesamt'])} aus der EU und "
            f"{s.zahl(1000 * (regionen['Europa'] - eu) / n['Tatverdächtige insgesamt'])} aus anderen Staaten, "
            "etwa der Ukraine, Serbien oder dem Kosovo.",
            "Zum Nahen Osten zählt hier auch die Türkei, zu Europa auch Russland und zum übrigen Asien auch Afghanistan. "
            "„Übrige“ sind Amerika, Australien und Ozeanien sowie Menschen ohne oder mit ungeklärter Staatsbürgerschaft.",
            "Gezählt sind auch Tatverdächtige ohne Wohnsitz in Deutschland. Nur "
            "[mit Wohnsitz in Deutschland](grafik:anteil-deutsche-und-auslaender) sind es "
            f"{s.zahl(1000 * _anteil_ansaessig(jahr))} Ausländer von 1.000."],
        breite=s.SCHMAL, hoehe=round(318 + sum(hoehen) + sum(abstand)))
    y = g.oben - 6
    for z, hoehe, luft in zip(t.itertuples(), hoehen, abstand):
        y += luft
        ist_deutsch = z.gruppe == "Deutsche"
        for i, zeile in enumerate(ZEILEN.get(z.gruppe, (z.gruppe,))):
            g.text(links - 62, y + 18 + 18 * i, zeile, 14, s.TEXT, ha="right", va="baseline", fett=ist_deutsch)
        g.text(links - 14, y + 18, str(z.von_1000), 14, s.TEXT, ha="right", va="baseline", fett=True)
        for i in range(z.von_1000):
            zeile, spalte = divmod(i, spalten)
            g.fig.add_artist(Rectangle(
                ((links + spalte * kante) / g.breite, 1 - (y + (zeile + 1) * kante - 2) / g.hoehe),
                (kante - 2) / g.breite, (kante - 2) / g.hoehe, lw=0, color=s.DEUTSCH if ist_deutsch else s.NICHTDEUTSCH,
                transform=g.fig.transFigure))
        y += hoehe
    g.speichern(t)


def _anteil_ansaessig(jahr) -> float:
    """Anteil der Ausländer an den Tatverdächtigen ab 8 Jahren mit Wohnsitz in Deutschland"""
    a = d.ansaessige("890000", jahr)
    return a["nichtdeutsch"] / (a["deutsch"] + a["nichtdeutsch"])


def anteil_gegen_rate(variante="bereinigt", jahr=2025):
    pks = analyse.baue(variante)
    pks = pks[(pks.jahr == jahr) & (pks.delikt == "Gefährliche Körperverletzung")].set_index("land")
    deutsch = pks.rate["Deutschland"]
    n = d.nationalitaeten(jahr, "222000")
    gesamt = n["Tatverdächtige insgesamt"]
    t = pks[~pks.ist_aggregat & (pks.tatverdaechtige >= 20)]
    t = pd.DataFrame({"land": t.index, "faktor": t.rate.to_numpy() / deutsch,
                      "anteil_prozent": 100 * n.reindex(t.index).to_numpy() / gesamt,
                      "tatverdaechtige": n.reindex(t.index).to_numpy()})
    anteil_deutsch = 100 * n["Deutschland"] / gesamt
    algerien = t.set_index("land").loc["Algerien"]
    g = s.Grafik(
        "10_haeufigkeit_gegen_anteil",
        "Hohe Rate heißt nicht automatisch großer Anteil",
        f"Kriminalitätsrate und Anteil an den Tatverdächtigen nach Staatsbürgerschaft, gefährliche und schwere "
        f"Körperverletzung {jahr}.",
        f"{q.pks(jahr, 'Tabelle T62')}; {q.bevoelkerung_je_staat(jahr)}; eigene Berechnung.",
        hinweise=[f"Nicht eingezeichnet: Deutsche, {prozent(anteil_deutsch, 0)} der Tatverdächtigen. Staaten mit "
                  "mindestens 20 Tatverdächtigen. Nicht nach Alter und Geschlecht bereinigt."],
        hinweise_website=[
            f"Lesebeispiel: Algerier haben die {s.zahl(algerien.faktor)}-fache Rate der Deutschen, machen aber nur "
            f"{prozent(algerien.anteil_prozent)} der Tatverdächtigen aus, weil vergleichsweise wenige Algerier in "
            "Deutschland leben.",
            "Wie sich alle Tatverdächtigen auf Deutsche und Ausländer aus verschiedenen Weltregionen verteilen, zeigt "
            "[eine andere Grafik](grafik:von-1000-tatverdaechtigen).",
            "Gezählt sind auch Tatverdächtige ohne Wohnsitz in Deutschland. Alter und Geschlecht sind nicht berücksichtigt; "
            "für alle Ausländer zusammen gibt es [bereinigte Raten](grafik:alters-und-geschlechtsbereinigte-raten).",
            d.NENNER_REGISTER],
        breite=s.SCHMAL, hoehe=860)
    ax = g.achse(80, g.oben + 28, g.breite - 80 - g.RAND, g.unten - g.oben - 84)
    # kleine Gruppen mit sehr hoher Rate, als Gegenstück die größte Gruppe und Italien mit niedriger Rate; Textlage in Pixeln neben dem Punkt
    betont = {"Algerien": (14, 0, "left"), "Gambia": (60, 44, "left"), "Syrien": (12, 34, "right"),
              "Italien": (91, 111, "left")}
    linien = {"Gambia": (0.5, 0.5), "Italien": (0.2, 0)}  # Hilfslinie: Ansatz am Text
    hervor = t.land.isin(list(betont))
    ax.scatter(t.anteil_prozent[~hervor], t.faktor[~hervor], s=s.pt(11) ** 2, color=s.BLASS,
               edgecolors="white", linewidths=s.pt(1.5), zorder=3)
    ax.scatter(t.anteil_prozent[hervor], t.faktor[hervor], s=s.pt(15) ** 2, color=s.NICHTDEUTSCH,
               edgecolors="white", linewidths=s.pt(2), zorder=4)
    versatz = {"Türkei": (0, 14, "center"), "Polen": (0, -14, "center"), "Rumänien": (8, 6, "left"),
               "Afghanistan": (0, 14, "center"), "Libyen": (0, 14, "center"), "Marokko": (9, 0, "left"),
               "Irak": (0, 14, "center"), "Bulgarien": (8, 3, "left"),
               "Ukraine": (9, -3, "left")}
    punkte = t.set_index("land")
    for land, (dx, dy, ha) in {**betont, **versatz}.items():
        z = punkte.loc[land]
        if land in betont:
            linie = {"arrowstyle": "-", "color": s.TEXT2, "lw": s.pt(1), "shrinkB": 7,
                     "relpos": linien[land]} if land in linien else None
            ax.annotate(f"{land}: {s.zahl(z.faktor, 0 if z.faktor >= 9.5 else 1)}-fache Rate,\n"
                        f"{prozent(z.anteil_prozent)} der Tatverdächtigen", (z.anteil_prozent, z.faktor),
                        xytext=s.versatz(dx, dy), textcoords="offset points", va="center", ha=ha,
                        fontsize=s.pt(13.5), fontweight="bold", arrowprops=linie)
        else:
            ax.annotate(land, (z.anteil_prozent, z.faktor), xytext=s.versatz(dx, dy), textcoords="offset points",
                        va="center", ha=ha, fontsize=s.pt(13), color=s.TEXT2)
    ax.set_xlim(0, t.anteil_prozent.max() * 1.08)
    ax.set_ylim(0, t.faktor.max() * 1.1)
    ax.xaxis.set_major_formatter(lambda v, _: prozent(v, 0))
    ax.yaxis.set_major_formatter(lambda v, _: f"{s.zahl(v)}×")
    s.gitter(ax, "both")
    ax.axhline(1, color=s.DEUTSCH, lw=s.pt(1.5), zorder=1)
    g.text(g.RAND, g.oben + 8, "Rate im Vergleich zu Deutschen (1× = gleich)", 13, s.TEXT2)
    g.text(g.breite - g.RAND, g.unten - 12, "Anteil an allen Tatverdächtigen", 13, s.TEXT2, ha="right")
    g.speichern(t)


def _altersanteile(jahr):
    """Anteile je Land, Geschlecht und Altersgruppe (Prozent), als Liste und als Tabelle, und der Anteil der Männer
    von 15 bis 34"""
    alter = d.lies("bevoelkerung_alter")
    alter = alter[(alter.jahr == jahr) & (alter.geschlecht != "insgesamt")]
    alter = alter.assign(anteil=100 * alter.anzahl / alter.groupby("land").anzahl.transform("sum"))
    beginn = alter.altersgruppe.str.extract(r"(\d+)")[0].astype(int)
    junge = alter[(alter.geschlecht == "maennlich") & beginn.between(15, 34)].groupby("land").anteil.sum()
    gruppen = sorted(alter.altersgruppe.unique(), key=lambda a: int(a[:2]))
    breit = alter.pivot(index="altersgruppe", columns=["land", "geschlecht"], values="anteil").loc[gruppen]
    return alter, breit, junge


LEGENDE_ALTER = [("Ausländer", REST, "flaeche"),
                 ("davon Überschuss eines Geschlechts", s.NICHTDEUTSCH, "flaeche"),
                 ("Deutsche", s.DEUTSCH, "linie")]


def _pyramiden(g, breit, laender, junge=None):
    """eine Alterspyramide je Land nebeneinander, Deutsche als Umriss; junge: Anteil der Männer von 15 bis 34,
    der dann über jeder Pyramide steht"""
    zeile = 0 if junge is None else 24
    gruppen = breit.index
    maximum = 1.08 * max(breit[l].max().max() for l in ("Deutschland", *laender))
    y = range(len(gruppen))
    # jede zweite Altersgruppe beschriften, dazu die offene oberste
    beschriftet = [i for i, a in enumerate(gruppen) if a == "85+" or (i % 2 == 0 and a != "80-84")]
    links, luecke = 88, 12
    breite = (g.breite - g.RAND - links - luecke * (len(laender) - 1)) / len(laender)
    for i, land in enumerate(laender):
        x = links + i * (breite + luecke)
        mitte = x + breite / 2
        g.text(mitte, g.oben + 8, "Alle Ausländer" if land == "Ausländer" else land, 16, fett=True, ha="center")
        if junge is not None:
            g.text(mitte, g.oben + 32, f"Männer 15–34: {prozent(junge[land], 0)}", 13, s.TEXT2, ha="center")
        g.text(mitte - 8, g.oben + 32 + zeile, "Männer", 12.5, s.TEXT2, ha="right")
        g.text(mitte + 8, g.oben + 32 + zeile, "Frauen", 12.5, s.TEXT2)
        ax = g.achse(x, g.oben + 44 + zeile, breite, g.unten - g.oben - 72 - zeile)
        gemeinsam = breit[land].min(axis=1)  # so viele gibt es in der Altersgruppe von beiden Geschlechtern
        for geschlecht, richtung in (("maennlich", -1), ("weiblich", 1)):
            ax.barh(y, richtung * gemeinsam, height=0.86, color=REST)
            ax.barh(y, richtung * (breit[land, geschlecht] - gemeinsam), left=richtung * gemeinsam, height=0.86,
                    color=s.NICHTDEUTSCH)
            # Umriss der Deutschen als Treppenlinie
            werte = richtung * breit["Deutschland", geschlecht].to_numpy()
            xs = [0] + [w for w in werte for _ in (0, 1)] + [0]
            ys = [-0.5] + [k + h for k in y for h in (-0.5, 0.5)] + [len(gruppen) - 0.5]
            ax.plot(xs, ys, color=s.DEUTSCH, lw=s.pt(2))
        ax.axvline(0, color="white", lw=s.pt(2))
        ax.set_xlim(-maximum, maximum)
        ax.set_ylim(-0.6, len(gruppen) - 0.4)
        schritte = [v for v in (-10, 0, 10) if abs(v) <= maximum]
        ax.set_xticks(schritte, [prozent(abs(v), 0) for v in schritte])
        namen = ["ab 85" if a == "85+" else "–".join(str(int(n)) for n in a.split("-")) for a in gruppen]
        ax.set_yticks(beschriftet, [namen[k] if i == 0 else "" for k in beschriftet])
        ax.tick_params(labelsize=s.pt(12))


def altersaufbau(jahr=2025, mindestens=50_000):
    alter, breit, junge = _altersanteile(jahr)
    gesamt = alter.groupby("land").anzahl.transform("sum")
    laender = ("Ausländer", "Afghanistan", "Algerien", "Thailand")
    # die Hinweise nennen Afghanistan und Thailand als Extreme unter den größeren Gruppen
    gross = [l for l in alter[gesamt >= mindestens].land.unique() if l not in ("Ausländer", "Deutschland")]
    if (junge[gross].idxmax(), junge[gross].idxmin()) != ("Afghanistan", "Thailand"):
        raise ValueError("Grafik 11: Afghanistan und Thailand sind nicht mehr die Extreme, Hinweise prüfen")
    frauen = breit["Thailand", "weiblich"].sum()
    maenner = {l: breit[l, "maennlich"].sum() for l in ("Deutschland", *laender)}
    if not (junge["Ausländer"] > junge["Deutschland"] and maenner["Ausländer"] > maenner["Deutschland"]):
        raise ValueError("Grafik 11: Titel stimmt nicht mehr")
    g = s.Grafik(
        "11_altersaufbau",
        "Ausländer in Deutschland sind häufiger jung und männlich als Deutsche",
        f"Altersaufbau nach Staatsbürgerschaft, Ende {jahr}. Es gibt Ausnahmen wie Thailand. Junge Männer werden "
        "bei Deutschen wie Ausländern weit häufiger verdächtigt als Ältere und Frauen.",
        f"{q.bevoelkerung_je_staat(jahr)}.",
        hinweise=["Anteil jeder Altersgruppe an allen Personen der jeweiligen Staatsbürgerschaft."],
        hinweise_website=[
            f"Die drei Länder sind ausgewählte Beispiele. Unter den Staatsbürgerschaften mit mindestens "
            f"{s.zahl(mindestens)} Personen in Deutschland hat Afghanistan den höchsten Anteil von Männern zwischen 15 "
            f"und 34 Jahren ({prozent(junge['Afghanistan'], 0)}) und Thailand den niedrigsten "
            f"({prozent(junge['Thailand'], 0)}). Bei Deutschen sind es {prozent(junge['Deutschland'], 0)}.",
            "Der Überschuss zeigt, um wie viel ein Geschlecht das andere in derselben Altersgruppe übersteigt. Insgesamt "
            f"sind {prozent(maenner['Ausländer'], 0)} der Ausländer und {prozent(maenner['Deutschland'], 0)} der "
            "Deutschen Männer oder Jungen.",
            f"{prozent(frauen, 0)} der Menschen mit thailändischer Staatsbürgerschaft in Deutschland "
            "[sind Frauen](grafik:maenner-und-frauen-nach-staatsangehoerigkeit).",
            "Der Altersaufbau ist wichtig, um [Kriminalitätsraten zu vergleichen]"
            "(grafik:alters-und-geschlechtsbereinigte-raten): [Junge Männer](grafik:deutsche-nach-alter-und-geschlecht) "
            "werden bei Deutschen wie bei Ausländern weit häufiger verdächtigt als Ältere und Frauen.",
            "Gezählt wird nach Staatsbürgerschaft, nicht nach Migrationshintergrund: Auch in Deutschland geborene "
            "Menschen ohne deutsche Staatsbürgerschaft zählen als Ausländer. Wer eingebürgert ist oder neben einer "
            "anderen die deutsche Staatsbürgerschaft hat, zählt als deutsch.",
            "Die Zahlen für Ausländer stammen aus dem Ausländerzentralregister, die für Deutsche aus "
            "der Bevölkerungsfortschreibung."],
        breite=s.SCHMAL, hoehe=670, legende=LEGENDE_ALTER)
    _pyramiden(g, breit, laender, junge)
    g.speichern(alter[alter.land.isin(["Deutschland", *laender])])


def alle(variante="bereinigt"):
    deutsch_nichtdeutsch()  # Grafik: 07_anteil_deutsche_nichtdeutsche
    tausend_tatverdaechtige()  # Grafik: 09_von_1000_tatverdaechtigen
    anteil_gegen_rate(variante)  # Grafik: 10_haeufigkeit_gegen_anteil
    altersaufbau()  # Grafik: 11_altersaufbau
