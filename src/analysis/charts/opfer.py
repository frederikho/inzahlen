"""Wer wird Opfer? Ausländische und deutsche Opfer im Vergleich.

Maß: Opfer je Einwohner bei Ausländern geteilt durch denselben Wert bei
Deutschen. Gezählt werden polizeilich erfasste Opferwerdungen.
"""
import pandas as pd

import quellen_lagebild as lagebild
from charts import daten as d
from charts import laendervergleich as l
from charts import quellen as q
from charts import stil as s

OPFER = s.farbe("opfer")
# ohne die gefährliche Körperverletzung: in der Körperverletzung enthalten
DELIKTE = {"------": "Alle Straftaten mit erfassten Opfern", "892500": "Mord und Totschlag", "220000": "Körperverletzung", "210000": "Raub",
           "110000": "Vergewaltigung, sexuelle Übergriffe und Belästigung"}
MIN_OPFER = 20
ZAEHLUNG = ("Wer mehrmals Opfer wird, zählt mehrmals. Enthalten sind auch Menschen ohne Wohnsitz in Deutschland, aber "
            "nur Taten, von denen die Polizei weiß.")


def faktor(anteil, bevoelkerungsanteil):
    """Rate der Ausländer durch Rate der Deutschen, aus den beiden Anteilen"""
    return anteil / (1 - anteil) / (bevoelkerungsanteil / (1 - bevoelkerungsanteil))


def frauen_tabelle() -> pd.DataFrame:
    t = d.lies("opfer_lagebild").copy()
    t["anteil_nichtdeutsch"] = t.opfer_nichtdeutsch / t.opfer
    t["faktor"] = faktor(t.anteil_nichtdeutsch, lagebild.BEVOELKERUNGSANTEIL / 100)
    # Empfindlichkeit: nur Frauen von 18 bis 59 als Bezugsbevölkerung
    b = d.lies("tvbz_bevoelkerung")
    b = b[(b.jahr == t.jahr.max()) & (b.geschlecht == "weiblich")
          & b.altersgruppe.isin(["18-20", "21-22", "23-24", "25-29", "30-39", "40-49", "50-59"])]
    summe = b.groupby("gruppe").anzahl.sum()
    t["faktor_bezug_18_bis_59"] = faktor(t.anteil_nichtdeutsch, summe["nichtdeutsch"] / summe.sum())
    return t


def frauen():
    t = frauen_tabelle()
    jahr = t.jahr.max()
    alle = t[t.bereich == "alle"].set_index("gruppe")
    # „Tötungsdelikte in Partnerschaften“ überschneidet sich mit zwei anderen Zeilen und fehlt deshalb
    zeilen = {"Häusliche Gewalt": "Häusliche Gewalt", "Partnerschaftsgewalt": "davon durch Partner\noder Ex-Partner",
              "Innerfamiliäre Gewalt": "davon durch\nFamilienangehörige", "Tötungsdelikte": "Tötungsdelikte",
              "Sexualstraftaten": "Sexualstraftaten"}
    werte = alle.faktor[list(zeilen)]
    if alle.faktor_bezug_18_bis_59["Häusliche Gewalt"] < 1.5 or werte.max() > 3.7:
        raise ValueError(f"Grafik 31: Titel oder Skala stimmt nicht mehr: {werte.to_dict()}")
    teil = t.set_index(["gruppe", "bereich"]).faktor
    vergewaltigung = next(iter(lagebild.SEXUALDELIKTE))

    def probe(gruppe):
        z = alle.loc[gruppe]
        return f"{s.zahl(z.faktor, 1)}× auf {s.zahl(z.faktor_bezug_18_bis_59, 1)}×"

    g = s.Grafik(
        "31_opfer_frauen",
        "Ausländische Frauen werden häufiger Opfer häuslicher Gewalt als deutsche",
        f"Weibliche Opfer je Einwohnerin in Deutschland {jahr}: Ausländerinnen im Vergleich zu deutschen Frauen (1×).",
        f"{q.LAGEBILD}; {q.pks(jahr, 'Bevölkerungstabellen')}; eigene Berechnung.",
        hinweise=["Nur polizeilich bekannte Taten. Nicht nach Alter bereinigt. Eine Bereinigung dürfte die Abstände "
                  "verkleinern."],
        hinweise_website=[
            "Ausländische Frauen sind im Schnitt [jünger](grafik:altersaufbau) als deutsche, und Ältere werden seltener "
            "Opfer. Das erklärt einen Teil des Abstands. Vergleicht man die Zahl der Opfer nur mit den Frauen von 18 bis 59 "
            f"Jahren, sinkt der Wert bei häuslicher Gewalt von {probe('Häusliche Gewalt')} und bei Sexualstraftaten von "
            f"{probe('Sexualstraftaten')}. Das ist nur eine grobe Rechnung.",
            "Bei Vergewaltigung und schweren sexuellen Übergriffen ist der Abstand größer, wenn der Täter Partner, "
            "Ex-Partner oder Familienangehöriger ist "
            f"({s.zahl(teil[vergewaltigung, 'häuslich'], 1)}×), als bei anderen Tätern "
            f"({s.zahl(teil[vergewaltigung, 'außerhalb'], 1)}×).",
            f"Zahl der Opfer: häusliche Gewalt {s.zahl(alle.opfer['Häusliche Gewalt'])}, Sexualstraftaten "
            f"{s.zahl(alle.opfer['Sexualstraftaten'])}, Tötungsdelikte {s.zahl(alle.opfer['Tötungsdelikte'])} "
            "(einschließlich Versuchen). Mädchen zählen mit.",
            "Über die Staatsbürgerschaft der Täter sagt die Grafik nichts aus.",
            ZAEHLUNG],
        breite=s.SCHMAL, hoehe=630,
        legende=[("Ausländerinnen", s.NICHTDEUTSCH, "punkt"), ("wie deutsche Frauen", s.DEUTSCH, "linie")])
    _punkte(g, list(zeilen.values()), werte, [0, 1, 2, 3.25, 4.25], links=206)
    g.speichern(t)


def _punkte(g, namen, werte, lage, links):
    """Ein Kreis je Zeile auf einer Skala von 0 bis 4×, erste Zeile hervorgehoben"""
    ax = g.achse(links, g.oben, 806 - links, g.unten - g.oben - 40)
    ax.set_xlim(0, 4)
    ax.set_ylim(lage[-1] + 0.5, -0.5)
    ax.set_yticks(lage, namen)
    ax.tick_params(axis="y", labelcolor=s.TEXT, labelsize=s.pt(14))
    ax.get_yticklabels()[0].set_fontweight("bold")
    ax.set_xticks(range(5), [f"{i}×" for i in range(5)])
    ax.axvline(1, color=s.DEUTSCH, lw=s.pt(2), zorder=1)
    s.gitter(ax, "x")
    for y, wert in zip(lage, werte):
        ax.plot(wert, y, "o", ms=s.pt(14), color=OPFER, mec="white", mew=s.pt(1.5), zorder=4)
        ax.annotate(f"{s.zahl(wert, 1)}×", (wert, y), xytext=s.versatz(14, 0), textcoords="offset points", va="center",
                    fontsize=s.pt(13), fontweight="bold")


def delikt_tabelle(jahre=(2023, 2024, 2025)) -> pd.DataFrame:
    """Opfer und Einwohner über die Jahre zusammengezählt; Raten je 100.000 Einwohner und Jahr"""
    o = d.lies("opfer_nationalitaet")
    jahr = f"{jahre[0]}–{jahre[-1]}"
    einwohner = d.einwohner().loc[list(jahre)].sum()
    zeilen = []
    for schluessel, name in DELIKTE.items():
        zahlen = o[o.jahr.isin(jahre) & (o.schluessel == schluessel)].groupby("land").opfer.sum()
        deutsch = zahlen["Deutschland"] / einwohner["deutsch"] * 1e5
        nicht = zahlen["Ausländer"] / einwohner["nichtdeutsch"] * 1e5
        zeilen.append((jahr, schluessel, name, zahlen["Deutschland"], zahlen["Ausländer"], deutsch, nicht, nicht / deutsch))
    return pd.DataFrame(zeilen, columns=["jahr", "schluessel", "straftat", "opfer_deutsch", "opfer_nichtdeutsch",
                                         "rate_deutsch", "rate_nichtdeutsch", "faktor"])


def delikte():
    t = delikt_tabelle().sort_values("faktor", ascending=False)
    t = pd.concat([t[t.schluessel == "------"], t[t.schluessel != "------"]], ignore_index=True)
    jahr = t.jahr[0]
    vorjahre = "–".join(str(int(x) - 1) for x in jahr.split("–"))  # Einwohner am 31.12. des Vorjahres
    if t.faktor.min() <= 1 or t.faktor.max() > 3.7:
        raise ValueError(f"Grafik 32: Titel oder Skala stimmt nicht mehr: {t.faktor.tolist()}")
    g = s.Grafik(
        "32_opfer_nach_straftat",
        "Ausländer werden häufiger Opfer von Straftaten als Deutsche",
        f"Opfer je Einwohner in Deutschland {jahr}: Ausländer im Vergleich zu Deutschen (1×).",
        f"{q.pks(jahr, 'Tabelle T911')}; {q.destatis(q.fortschreibung(vorjahre))}; eigene Berechnung.",
        hinweise=["Nur polizeilich bekannte Taten. Nicht nach Alter, Geschlecht oder Wohnort bereinigt."],
        hinweise_website=[
            "Opfer erfasst die Polizei nur bei bestimmten Straftaten, vor allem bei Gewalt- und Sexualdelikten. Diebstahl "
            "und Betrug fehlen deshalb.",
            "„Mord und Totschlag“ enthält auch Versuche und Tötung auf Verlangen. Bei „Vergewaltigung, sexuelle Übergriffe "
            "und Belästigung“ ist sexueller Missbrauch von Kindern nicht enthalten.",
            "Über die Täter sagt die Grafik nichts aus. Eine andere Grafik zeigt, dass [Ausländergruppen mit höherer "
            "Kriminalitätsrate auch häufiger Opfer werden](grafik:opfer-und-verdacht-nach-staatsangehoerigkeit).",
            f"Die Jahre {jahr.replace('–', ' bis ')} sind zusammengezählt, weil die Zahlen bei seltenen Taten wie Mord und "
            "Totschlag von Jahr zu Jahr schwanken.",
            ZAEHLUNG,
            "Alter, Geschlecht und Wohnort sind nicht berücksichtigt. Ausländer sind im Schnitt [jünger und häufiger "
            "männlich](grafik:altersaufbau). Auch das kann beeinflussen, wie oft jemand Opfer wird."],
        breite=s.SCHMAL, hoehe=600,
        legende=[("Ausländer", OPFER, "punkt"), ("wie Deutsche", s.DEUTSCH, "linie")])
    namen = [n.replace(", sexuelle ", ", sexuelle\n").replace(" mit ", "\nmit ") for n in t.straftat]
    _punkte(g, namen, t.faktor, [0, *(x + 0.25 for x in range(1, len(t)))], links=234)
    g.speichern(t)


def laender_tabelle(daten) -> pd.DataFrame:
    """Je Land: Verdachts- und Opferfaktor bei Körperverletzung (Nenner: Register)"""
    t = daten[(daten.jahr == daten.jahr.max()) & (daten.delikt == "Körperverletzung")].set_index("land", drop=False)
    o = d.lies("opfer_nationalitaet")
    o = o[(o.jahr == t.jahr.max()) & (o.schluessel == "220000")].set_index("land").opfer
    t = t.assign(opfer=o.reindex(t.index))
    t["opferrate"] = 1e5 * t.opfer / t.bevoelkerung
    t["faktor_verdacht"] = t.rate / t.rate["Deutschland"]
    t["faktor_opfer"] = t.opferrate / t.opferrate["Deutschland"]
    return t.dropna(subset=["faktor_verdacht", "faktor_opfer"])


def laender(daten):
    t = laender_tabelle(daten)
    staaten = t[~t.ist_aggregat & (t.land != "Deutschland") & (t.opfer >= MIN_OPFER) & (t.tatverdaechtige >= MIN_OPFER)]
    r = staaten.faktor_verdacht.rank().corr(staaten.faktor_opfer.rank())
    gross = staaten[staaten.bevoelkerung >= 200_000]
    r_gross = gross.faktor_verdacht.rank().corr(gross.faktor_opfer.rank())
    if min(r, r_gross) < 0.9:
        raise ValueError(f"Grafik 33: Zusammenhang nicht mehr eng: {r:.2f}, große Gruppen {r_gross:.2f}")
    ueber = int((staaten.faktor_opfer > 1).sum())
    alle_ausl = t.loc["Ausländer"]
    jahr = int(t.jahr.max())
    abweichung = d.abweichung_ohne_wohnsitz(jahr)
    if len(abweichung) != 10 or not abweichung.between(.75, 1.27).all():
        raise ValueError(f"Grafik 33: „höchstens etwa ein Viertel“ stimmt nicht mehr: {abweichung}")
    g = s.Grafik(
        "33_opfer_gegen_verdacht",
        "Ausländergruppen mit höherer Kriminalitätsrate werden auch häufiger Opfer",
        f"Opfer und Tatverdächtige bei Körperverletzung {jahr} je Einwohner, im Vergleich zu Deutschen.",
        f"{q.pks(jahr, 'Tabellen T62 und T911')}; {q.bevoelkerung_je_staat(jahr)}; eigene Berechnung.",
        hinweise=["Zeigt nicht, wer wem etwas antut. Auch Menschen ohne Wohnsitz in Deutschland sind gezählt, einzelne Werte sind "
                  "deshalb ungenau. Nicht nach Alter, Geschlecht oder Wohnort bereinigt."],
        hinweise_website=[
                  "Die Grafik zeigt nicht, wer wem etwas antut. Wer bei einer Schlägerei zuschlägt und selbst verletzt "
                  "wird, kann als Opfer und als Tatverdächtiger zählen. Auch "
                  "[Alter und Geschlecht](grafik:altersaufbau) oder der Wohnort können beide Raten "
                  "erhöhen.",
                  f"Gezeigt sind {len(staaten)} Staatsbürgerschaften mit mindestens {MIN_OPFER} Opfern und {MIN_OPFER} "
                  f"Tatverdächtigen. {ueber} davon haben mehr Opfer je Einwohner als Deutsche.",
                  "Bei Gruppen unter der grauen Linie ist der Wert für Tatverdächtige höher als der für Opfer, darüber "
                  "ist es umgekehrt. Kleine Abstände zur Linie sagen wenig aus: Bei Opfern zählt jede Tat, bei "
                  "Tatverdächtigen jede Person nur einmal.",
                  ZAEHLUNG,
                  "In den Einwohnerzahlen fehlen Menschen ohne Wohnsitz in Deutschland. Bei Körperverletzung sind das rund "
                  f"{s.zahl(100 * d.anteil_ohne_wohnsitz(jahr, '220000'))} % der ausländischen Tatverdächtigen. Für zehn "
                  "Ausländergruppen gibt es bei gefährlicher Körperverletzung amtliche Raten ohne sie. Unsere Werte weichen "
                  "davon höchstens um etwa ein Viertel ab. Am gezeigten Zusammenhang ändert das wenig.",
                  d.NENNER_REGISTER],
        breite=s.SCHMAL, hoehe=880,
        legende=[("ausgewählte Staatsbürgerschaften", s.NICHTDEUTSCH, "punkt"), ("übrige", s.BLASS, "punkt"),
                 ("wie Deutsche", s.DEUTSCH, "linie"), ("beide Werte gleich", s.BLASS, "linie")])
    ax = g.achse(76, g.oben + 22, 738, g.unten - g.oben - 80)
    werte = staaten[["faktor_verdacht", "faktor_opfer"]]
    von = werte.min().min() / 1.25
    bis = werte.max().max() * 1.65
    marken = [v for v in (1 / 8, 1 / 4, 1 / 2, 1, 2, 4, 8, 16) if von <= v <= bis]
    brueche = {1 / 2: "½", 1 / 4: "¼", 1 / 8: "⅛"}
    for setze_skala, setze_marken, grenzen in ((ax.set_xscale, ax.set_xticks, ax.set_xlim),
                                               (ax.set_yscale, ax.set_yticks, ax.set_ylim)):
        setze_skala("log", base=2)
        setze_marken(marken, [f"{brueche.get(v, round(v))}×" for v in marken])
        grenzen(von, bis)
    ax.minorticks_off()
    s.gitter(ax, "both")
    ax.plot([von, bis], [von, bis], color=s.BLASS, lw=s.pt(2), zorder=1)
    ax.axvline(1, color=s.DEUTSCH, lw=s.pt(1.5), zorder=1)
    ax.axhline(1, color=s.DEUTSCH, lw=s.pt(1.5), zorder=1)
    # Textlage in Pixeln neben dem Punkt; Polen fehlt, weil es unter „Alle Ausländer“ liegt
    benannt = {"Algerien": (8, 0, "left"), "Gambia": (12, 0, "left"), "Syrien": (12, -6, "left"),
               "Türkei": (12, -8, "left"), "Ukraine": (-10, 12, "right"),
               "Italien": (10, -10, "left"), "Indien": (0, -20, "center"), "Japan": (12, 0, "left"),
               "Afghanistan": (-12, 10, "right"), "Georgien": (13, -5, "left"), "Indonesien": (0, 17, "center"),
               "Thailand": (-30, 32, "right")}
    hervor = staaten.land.isin(list(benannt))
    for maske, farbe, groesse, ebene in ((~hervor, s.BLASS, 11, 3), (hervor, s.NICHTDEUTSCH, 13, 4)):
        ax.scatter(staaten.faktor_verdacht[maske], staaten.faktor_opfer[maske], s=s.pt(groesse) ** 2, color=farbe,
                   edgecolors="white", linewidths=s.pt(1), zorder=ebene)
    for land, (dx, dy, ha) in benannt.items():
        z = staaten.loc[land]
        ax.annotate(l.name(land), (z.faktor_verdacht, z.faktor_opfer), xytext=s.versatz(dx, dy),
                    textcoords="offset points", va="center", ha=ha, fontsize=s.pt(13), zorder=5,
                    arrowprops={"arrowstyle": "-", "color": s.TEXT2, "lw": s.pt(1), "shrinkB": 6}
                    if land == "Thailand" else None)
    ax.scatter([alle_ausl.faktor_verdacht], [alle_ausl.faktor_opfer], s=s.pt(18) ** 2, color=s.NICHTDEUTSCH,
               edgecolors=s.TEXT, linewidths=s.pt(2), zorder=6)
    ax.annotate(f"Alle Ausländer zusammen:\n{s.zahl(alle_ausl.faktor_verdacht, 1)}-mal so viele Tatverdächtige\n"
                f"und {s.zahl(alle_ausl.faktor_opfer, 1)}-mal so viele Opfer\nje Einwohner wie Deutsche",
                (alle_ausl.faktor_verdacht, alle_ausl.faktor_opfer), xytext=(0.15, 8), textcoords="data",
                va="center", fontsize=s.pt(13.5), color=s.TEXT, linespacing=1.35, zorder=7,
                arrowprops={"arrowstyle": "-|>", "color": s.TEXT2, "lw": s.pt(1.5), "shrinkB": s.pt(12),
                            "mutation_scale": s.pt(14), "relpos": (1, 0.4)})
    g.text(g.RAND, g.oben + 6, "Opfer je Einwohner (im Vergleich zu Deutschen)", 13, s.TEXT2)
    g.text(814, g.unten - 14, "Tatverdächtige je Einwohner (im Vergleich zu Deutschen)", 13, s.TEXT2, ha="right")
    g.speichern(t[["land", "tatverdaechtige", "opfer", "bevoelkerung", "faktor_verdacht", "faktor_opfer",
                   "ist_aggregat"]])


def alle(variante="bereinigt"):
    frauen()  # Grafik: 31_opfer_frauen
    delikte()  # Grafik: 32_opfer_nach_straftat
    laender(l.lade(variante))  # Grafik: 33_opfer_gegen_verdacht
