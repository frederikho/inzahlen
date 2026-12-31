"""Urbanioks Indexgrafiken (Nachbau) und Alternativen dazu."""
import pandas as pd

from . import daten as d
from . import quellen as q
from . import stil as s

REIHEN = (("nichtdeutsch", "Ausländer", s.NICHTDEUTSCH),
          ("insgesamt", "Insgesamt", s.INSGESAMT),
          ("deutsch", "Deutsche", s.DEUTSCH))
DREI = (("000000", "leben", "Straftaten gegen das Leben"),
        ("220000", "koerperverletzung", "Körperverletzung"),
        ("222000", "gefaehrliche_koerperverletzung",
         "Gefährliche und schwere Körperverletzung"))
# für die Raten: ohne die gefährliche, die in der Körperverletzung schon enthalten ist
DELIKTE = (DREI[0], ("210000", "raub", "Raub"), DREI[1])


# kurze Namen für schmale Felder
KURZ = {"000000": "Gegen das Leben", "210000": "Raub", "220000": "Körperverletzung", 
        "222000": "Gefährliche Körperverletzung"}


def alter_geschlecht():
    """amtliche Belastungszahlen (nur Ansässige) mit und ohne Standardisierung"""
    faktor = d.stufen(2025).set_index("schluessel")
    vergleich = ", ".join(
        f"bei {name} das {s.zahl(faktor.nur_ansaessige[k], 1)}-Fache, bereinigt das "
        f"{s.zahl(faktor.ansaessige_standardisiert[k], 1)}-Fache"
        for k, name in (("000000", "Straftaten gegen das Leben"), ("210000", "Raub"), ("220000", "Körperverletzung")))
    anteile = []
    for k, _, _ in DELIKTE:
        heute = d.tvbz(k).loc[2025]
        abstand = heute.loc["nichtdeutsch"] - heute.loc["deutsch"]
        anteile.append(1 - abstand.standardisiert / abstand.roh)
    if not all(0.28 < a < 0.39 for a in anteile):
        raise ValueError(f"Grafik 05: „rund ein Drittel“ im Untertitel stimmt nicht mehr: {anteile}")
    g = s.Grafik(
        "05_ansaessige_alters_geschlechtsbereinigt",
        "Ausländer haben höhere Kriminalitätsraten als Deutsche",
        "Alter und Geschlecht erklären rund ein Drittel des Unterschieds, auch bereinigt bleibt er bestehen. "
        "Tatverdächtige mit Wohnsitz in Deutschland je 100.000 Einwohner ab 8 Jahren, 2009–2025.",
        f"{q.pks('2009–2025', 'Tatverdächtigenbelastungszahlen T40/T50 und Bevölkerungstabellen')}; "
        "eigene Standardisierung.",
        hinweise=["Bereinigt: als wären beide Gruppen nach Alter und Geschlecht gleich zusammengesetzt. "
                  "Verschiedene Skalen."],
        hinweise_website=[
            "Ausländer sind im Durchschnitt [jünger und häufiger männlich](grafik:altersaufbau) als Deutsche, und "
            "[junge Männer](grafik:deutsche-nach-alter-und-geschlecht) werden in allen Gruppen häufiger verdächtigt. Bereinigt zeigt die Grafik, wie hoch die Raten wären, wenn beide "
            "Gruppen die Alters- und Geschlechtsstruktur der Gesamtbevölkerung von 2025 hätten. Gerechnet wird mit 13 "
            "Altersgruppen und Geschlecht; ab 60 Jahren gibt es nur eine gemeinsame Gruppe.",
            "„Rund ein Drittel“ bezieht sich auf den Abstand der Raten im Jahr 2025. Bereinigt ist er bei Straftaten "
            "gegen das Leben um {} Prozent kleiner, bei Raub um {} und bei Körperverletzung um {}. „Erklären“ ist "
            "rechnerisch gemeint; woher der übrige Unterschied kommt, zeigt die Grafik nicht.".format(
                *(s.zahl(100 * a) for a in anteile)),
            f"Die Rate der Ausländer betrug 2025 [gegenüber der Rate der Deutschen](grafik:ueberrepraesentation-schrittweise) "
            f"{vergleich}.",
            "Andere Unterschiede, etwa [Einkommen](grafik:einkommen-und-verdachtsrate), Wohnort, "
            "[Anzeigeverhalten](grafik:dunkelfeld-anzeigen) oder Kontrollen, sind nicht berücksichtigt.",
            "Gezählt werden nur Tatverdächtige mit Wohnsitz in Deutschland. Nicht enthalten sind Menschen mit Wohnsitz "
            "im Ausland, etwa Touristen, sowie Menschen ohne festen oder mit unbekanntem Wohnsitz.",
            q.LEBEN,
            "Bis 2012 beruht die Bevölkerungszahl auf Fortschreibungen vor dem Zensus 2011, von 2013 bis 2023 auf dem "
            "Zensus 2011 und ab 2024 auf dem Zensus 2022. Beide Umstellungen senkten die Zahl der Ausländer und "
            "erhöhten damit ihre Rate. Ihr Anstieg 2013 und 2024 ist deshalb zum Teil rechnerisch.",
            "Die Reihe beginnt 2009, weil das Bundeskriminalamt die Raten der Ansässigen erst seit der Umstellung der "
            "Zählweise in diesem Jahr veröffentlicht."],
        breite=s.SCHMAL, hoehe=700, legende=[*((n, f, "linie") for _, n, f in (REIHEN[0], REIHEN[2])),
                                             ("bereinigt", s.TEXT2, "linie"), ("unbereinigt", s.TEXT2, "duenn")])
    teile = []
    for spalte, (schluessel, _, titel) in enumerate(DELIKTE):
        t = d.tvbz(schluessel).reset_index()
        x = g.RAND + spalte * 266
        links, breite = ((30, 178), (36, 172), (52, 136))[spalte]  # Platz für die Zahlen an Achse und Linienende
        g.text(x, g.oben + 8, KURZ[schluessel], 16, fett=True)
        ax = g.achse(x + links, g.oben + 36, breite, g.unten - g.oben - 66)
        enden = []
        for gruppe, _, farbe in (REIHEN[0], REIHEN[2]):
            z = t[t.gruppe == gruppe]
            ax.plot(z.jahr, z.roh, color=farbe, alpha=0.45, lw=s.pt(1.6))
            ax.plot(z.jahr, z.standardisiert, color=farbe, lw=s.pt(3))
            for spaltenname in ("standardisiert", "roh"):
                wert = z[spaltenname].iloc[-1]
                # bei den Deutschen liegen beide Werte fast aufeinander
                if gruppe == "nichtdeutsch" or spaltenname == "standardisiert":
                    enden.append((2025, wert, s.zahl(wert, 1 if wert < 20 else 0), farbe))
        ax.set_xlim(2009, 2025)
        ax.set_ylim(0, t.roh.max() * 1.1)
        ax.set_xticks([2009, 2025])
        ax.yaxis.set_major_formatter(lambda v, _: s.zahl(v))
        s.gitter(ax)
        s.endbeschriftung(ax, enden, abstand_px=20, px=14)
        teile.append(t.assign(schluessel=schluessel, straftat=d.OFFENCE[schluessel]))
    g.speichern(pd.concat(teile))


def stufen():
    gesamt = "890000"
    # ohne „alle Straftaten“ (Ausländerrecht betrifft fast nur Ausländer) und ohne die gefährliche
    # Körperverletzung (in der Körperverletzung enthalten)
    straftaten = {x: n for x, n in {**d.OFFENCE, **d.OFFENCE_TVBZ}.items() if x not in ("------", "222000", "100000")}
    # hier nur der Schlüssel 110000; Grafik 07 zeigt die ganze Gruppe 100000
    straftaten["110000"] = "Vergewaltigung, sexuelle Übergriffe und Belästigung"
    t = d.stufen(2025, straftaten).sort_values("ansaessige_standardisiert", ascending=False)
    t = pd.concat([t[t.schluessel == gesamt], t[t.schluessel != gesamt]], ignore_index=True)
    sexual = d.tvbz("100000").loc[2025]
    sexual_roh, sexual_bereinigt = (sexual[x]["nichtdeutsch"] / sexual[x]["deutsch"] for x in ("roh", "standardisiert"))
    schritte = (("alle_tatverdaechtigen", "Alle Tatverdächtigen"),
                ("nur_ansaessige", "nur mit Wohnsitz in Deutschland"),
                ("ansaessige_standardisiert", "zusätzlich alters- und geschlechtsbereinigt"))
    g = s.Grafik(
        "06_ueberrepraesentation_schrittweise",
        "Wie stark sind Ausländer überrepräsentiert? Das hängt davon ab, wie man rechnet",
        "Kriminalitätsraten von Ausländern in Deutschland 2025 im Vergleich zu Deutschen (1×), schrittweise "
        "bereinigt um Wohnsitz, Alter und Geschlecht.",
        f"{q.pks(2025, 'T40/T50, Tatverdächtigenbelastungszahlen und Bevölkerungstabellen')}; eigene Berechnung.",
        hinweise=["Nicht berücksichtigt: soziale Lage, Wohnort, Anzeigeverhalten und Kontrolldichte."],
        hinweise_website=[
            "Kriminalitätsrate heißt hier: Tatverdächtige laut Polizeilicher Kriminalstatistik je Einwohner, Personen ab "
            "8 Jahren. 3× bedeutet: dreimal so viele Tatverdächtige je Einwohner wie bei Deutschen.",
            "„Nur mit Wohnsitz in Deutschland“ lässt zum Beispiel Touristen weg, weil sie nicht zu den Einwohnern zählen. "
            "„Alters- und geschlechtsbereinigt“ berücksichtigt, dass Ausländer im Schnitt "
            "[jünger und häufiger männlich](grafik:altersaufbau) sind.",
            "Ausländerrechtliche Verstöße sind nicht enthalten, weil sie fast nur Ausländer begehen können.",
            "Bei „Vergewaltigung, sexuelle Übergriffe und Belästigung“ sind sexueller Missbrauch von Kindern und "
            "pornografische Inhalte nicht enthalten. Für alle Sexualdelikte zusammen ist der Abstand kleiner: "
            f"{s.zahl(sexual_roh, 1)}× nur mit Wohnsitz in Deutschland, {s.zahl(sexual_bereinigt, 1)}× zusätzlich alters- "
            "und geschlechtsbereinigt.",
            "Auch der bereinigte Wert berücksichtigt weder [soziale Lage](grafik:einkommen-und-verdachtsrate) noch Wohnort, "
            "[Anzeigeverhalten](grafik:dunkelfeld-anzeigen) oder Kontrolldichte. Warum danach noch ein Unterschied bleibt, zeigt die Grafik "
            "nicht. Aus ihr folgt auch nicht, dass die Staatsbürgerschaft die Ursache ist."],
        breite=s.SCHMAL, hoehe=880,
        legende=[(name, farbe, "punkt") for (_, name), farbe in zip(schritte, s.STUFEN)])
    links, breite = 292, 514
    ax = g.achse(links, g.oben + 10, breite, g.unten - g.oben - 50)
    lage = [0, *(x + 0.35 for x in range(1, len(t)))]  # Abstand unter der Gesamtzeile
    for i, z in t.iterrows():
        y = lage[i]
        werte = [z[k] for k, _ in schritte]
        ax.plot([min(werte), max(werte)], [y, y], color=s.BLASS, lw=s.pt(3), zorder=1)
        for wert, farbe in zip(werte, s.STUFEN):
            ax.plot(wert, y, "o", ms=s.pt(13), color=farbe, mec="white", mew=s.pt(2), zorder=3)
        # äußerste Werte beschriften
        ax.annotate(s.zahl(werte[0], 1) + "×", (werte[0], y), xytext=(11, 0), textcoords="offset points",
                    va="center", fontsize=s.pt(13), color=s.TEXT2)
        ax.annotate(s.zahl(werte[2], 1) + "×", (werte[2], y), xytext=(-11, 0), textcoords="offset points",
                    va="center", ha="right", fontsize=s.pt(13), color=s.TEXT, fontweight="bold", zorder=2,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": s.pt(2)})
    ax.set_yticks(lage, t.straftat.str.replace(" ohne ausländerrechtliche Verstöße", "\nohne Ausländerrecht").str.replace("Vergewaltigung, sexuelle ", "Vergewaltigung, sexuelle\n"))
    ax.tick_params(axis="y", labelcolor=s.TEXT, labelsize=s.pt(14))
    ax.get_yticklabels()[0].set_fontweight("bold")
    ax.set_ylim(lage[-1] + 0.5, -0.5)
    ax.set_xlim(0, 6)
    if t.alle_tatverdaechtigen.max() > 5.6 or t.ansaessige_standardisiert.min() < 1:
        raise ValueError("Grafik 06: Werte passen nicht mehr auf die Skala")
    ax.set_xticks(range(7), [f"{i}×" for i in range(7)])
    ax.axvline(1, color=s.DEUTSCH, lw=s.pt(2), zorder=1.6)
    g.text(links + breite / 6 + 8, g.oben - 2, "wie Deutsche", 12.5, s.TEXT2)
    s.gitter(ax, "x")
    g.speichern(t)


def alle(variante="bereinigt"):
    alter_geschlecht()  # Grafik: 05_ansaessige_alters_geschlechtsbereinigt
    stufen()  # Grafik: 06_ueberrepraesentation_schrittweise
