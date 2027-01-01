"""Verdachtsraten, rechnerisch um das Einkommen bereinigt.

Einkommensmaß ist der Lohn: mittleres Bruttomonatsentgelt der Staatsbürgerschaft in
Deutschland (nur sozialversicherungspflichtig Vollzeitbeschäftigte).

Verfahren, je Straftat:
  1. Über die Staatsbürgerschaften (ohne Deutsche und Sammelgruppen, jede zählt
     gleich) wird  ln(Faktor) = a + b · ln(Einkommen)  geschätzt (kleinste Quadrate).
     Faktor = Verdachtsrate geteilt durch die der Deutschen.
  2. bereinigter Faktor = Faktor × (Einkommen / deutsches Einkommen) ^ (−b)
     Das ist der Wert, den die Gruppe hätte, wenn sie das deutsche Einkommen
     hätte und der Zusammenhang zwischen den Ländern ursächlich wäre.
Die zweite Annahme ist nicht belegt: Mit dem Einkommen hängen unter anderem
Alter, Aufenthaltsstatus und Beschäftigung zusammen.
"""
import numpy as np

from charts import daten as d
from charts import laendervergleich as l
from charts import quellen as q
from charts import stil as s

MASSE = {
    "lohn": ("medianentgelt", "Lohn in Deutschland"),
}
SAMMELGRUPPE = "Ausländer"


LOHN = ("Lohn: mittleres Bruttomonatsentgelt (Median) der sozialversicherungspflichtig Vollzeitbeschäftigten "
        "der Staatsbürgerschaft. Wer nicht oder in Teilzeit arbeitet, fehlt darin.")


def schaetze(t, spalte):
    """(a, b, R²) für ln(Faktor) = a + b · ln(Einkommen) über einzelne Staaten"""
    u = t[~t.ist_aggregat].dropna(subset=[spalte])
    u = u[u.faktor > 0]     # ohne Verdächtige ist der Logarithmus nicht definiert
    x, y = np.log(u[spalte]), np.log(u.faktor)
    b, a = np.polyfit(x, y, 1)
    return a, b, 1 - (y - a - b * x).var() / y.var()


def bereinige(daten, delikt):
    """Tabelle je Land mit rohem und bereinigten Faktoren, dazu die Schätzungen"""
    t = daten[(daten.jahr == daten.jahr.max()) & (daten.delikt == delikt)].set_index("land", drop=False)
    deutsch = t.loc["Deutschland"]
    t = t.assign(faktor=t.rate / deutsch.rate)
    ohne_deutsche = t[t.land != "Deutschland"]
    modelle = {}
    for mass, (spalte, _) in MASSE.items():
        a, b, r2 = schaetze(ohne_deutsche, spalte)
        modelle[mass] = {"a": a, "b": b, "r2": r2, "deutsch": deutsch[spalte]}
        t[f"bereinigt_{mass}"] = t.faktor * (t[spalte] / deutsch[spalte]) ** -b
    return t, modelle


def zusammenhang(daten):
    delikt = "Körperverletzung"
    t, modelle = bereinige(daten, delikt)
    jahr = int(daten.jahr.max())
    spalte, m = MASSE["lohn"][0], modelle["lohn"]
    u = t[~t.ist_aggregat].dropna(subset=[spalte])
    if not (m["b"] < 0 and 0.28 < m["r2"] < 0.39):
        raise ValueError(f"Grafik 26: Titel oder „rund ein Drittel“ stimmt nicht mehr: {m}")
    abweichung = d.abweichung_ohne_wohnsitz(jahr)
    if len(abweichung) != 10 or not abweichung.between(.75, 1.27).all():
        raise ValueError(f"Grafik 26: „höchstens etwa ein Viertel“ stimmt nicht mehr: {abweichung}")
    g = s.Grafik(
        "26_einkommen_zusammenhang",
        "Ausländergruppen mit niedrigerem Lohn haben höhere Kriminalitätsraten",
        "Jeder Punkt steht für die Menschen einer Staatsbürgerschaft, die in Deutschland leben. Rate: von der Polizei "
        f"ermittelte Tatverdächtige je Einwohner, {delikt} {jahr}, im Vergleich zu Deutschen (1×).",
        f"{q.pks(jahr, 'Tabelle T62')}; {q.bevoelkerung_je_staat(jahr)}; {q.entgelte(jahr)}; eigene Berechnung.",
        hinweise=["Ein Zusammenhang belegt keine Ursache. Nicht bereinigt nach Alter, Geschlecht und Arbeitslosigkeit. "
                  "Lohn: nur Vollzeitbeschäftigte. Auch Tatverdächtige ohne Wohnsitz in Deutschland sind gezählt, einzelne "
                  "Werte sind deshalb ungenau."],
        hinweise_website=[
            "Auf der senkrechten Achse bedeutet jeder Schritt nach oben eine Verdopplung der Rate.",
            LOHN,
            f"Die schwarze Linie zeigt den Zusammenhang über {len(u)} Staatsbürgerschaften, ohne Deutsche. Der Lohn erklärt "
            "rechnerisch rund ein Drittel der Unterschiede. Auch bei gleichem Lohn unterscheiden sich die Raten stark.",
            "Ein Zusammenhang belegt keine Ursache. Gruppen mit niedrigem Lohn unterscheiden sich auch in "
            "[Alter und Geschlecht](grafik:altersaufbau), Aufenthaltsstatus und Beschäftigung. Ob Menschen mit niedrigem "
            "Lohn innerhalb einer Gruppe häufiger Straftaten begehen, zeigt die Grafik nicht.",
            "In den Einwohnerzahlen fehlen Menschen ohne Wohnsitz in Deutschland. Bei Körperverletzung sind das rund "
            f"{s.zahl(100 * d.anteil_ohne_wohnsitz(jahr, '220000'))} % der ausländischen Tatverdächtigen. Für zehn "
            "Ausländergruppen gibt es bei gefährlicher Körperverletzung amtliche Raten ohne sie. Unsere Werte weichen "
            "davon höchstens um etwa ein Viertel ab. Am gezeigten Zusammenhang ändert das wenig.",
            f"Bei kleinen Gruppen beruhen die Werte auf wenigen Fällen, bei Japan auf "
            f"{s.zahl(t.tatverdaechtige['Japan'])} Tatverdächtigen.",
            d.NENNER_REGISTER],
        breite=s.SCHMAL, hoehe=880,
        legende=[("ausgewählte Staatsbürgerschaften", s.NICHTDEUTSCH, "punkt"), ("übrige", s.BLASS, "punkt"),
                 ("Deutsche", s.DEUTSCH, "punkt")])
    markiert = ["Algerien", "Gambia", "Syrien", "Afghanistan", "Rumänien", "Polen", "Türkei", "Israel", "USA",
                "Österreich", "Indien", "Japan", "Indonesien", "Mexiko", "Georgien", "China", "Ukraine", "Bangladesch", "Thailand"]
    versatz = {"Afghanistan": (-8, -6, "right"), "Syrien": (8, 14, "left"), "Georgien": (-4, 14, "center"), "Indien": (0, -16, "center"),
               "China": (-8, 0, "right"),
               "Österreich": (-2, 14, "right"), "Polen": (2, -17, "center"), "Rumänien": (-8, -6, "right"),
               "Ukraine": (0, -17, "center"), "Bangladesch": (0, -17, "center"), "Thailand": (0, -17, "center")}
    g.text(s.Grafik.RAND, g.oben + 10, "Kriminalitätsrate im Vergleich zu Deutschen", 13, s.TEXT2)
    ax = g.achse(76, g.oben + 32, 738, g.unten - g.oben - 92)
    ax.set_xscale("log")
    l._punktwolke(ax, u, spalte, markiert, versatz, px=13)
    x = np.geomspace(u[spalte].min(), u[spalte].max(), 100)
    ax.plot(x, np.exp(m["a"]) * x ** m["b"], color=s.TEXT, lw=s.pt(2.5), zorder=3.5)
    alle = t.loc[SAMMELGRUPPE]
    ax.scatter([alle[spalte]], [alle.faktor], s=s.pt(18) ** 2, color=s.NICHTDEUTSCH, edgecolors=s.TEXT,
               linewidths=s.pt(2), zorder=6)
    ax.annotate(f"Alle Ausländer zusammen:\n{s.zahl(alle.faktor, 1)}-mal so hohe Rate wie Deutsche,\n"
                f"{s.zahl(alle[spalte])} € statt {s.zahl(m['deutsch'])} € Lohn",
                (alle[spalte], alle.faktor), xytext=(4180, 9.2), fontsize=s.pt(13), color=s.TEXT, ha="left",
                va="center", linespacing=1.35, zorder=7, bbox={"fc": "white", "ec": "none", "pad": 1},
                arrowprops={"arrowstyle": "-|>", "color": s.TEXT2, "lw": s.pt(1.5), "shrinkB": s.pt(12),
                            "mutation_scale": s.pt(14), "relpos": (0, 0.5)})
    ax.scatter([m["deutsch"]], [1], s=s.pt(14) ** 2, color=s.DEUTSCH, edgecolors="white", linewidths=s.pt(1.5),
               zorder=6)
    ax.annotate("Deutsche", (m["deutsch"], 1), xytext=(0, -13), textcoords="offset points", ha="center", va="top",
                fontsize=s.pt(13), fontweight="bold", zorder=6,
                bbox={"fc": "white", "ec": "none", "pad": 1, "alpha": 0.85})
    ax.set_xlim(u[spalte].min() / 1.06, u[spalte].max() * 1.06)
    marken = [3000, 3500, 4000, 4500, 5000, 5500]
    ax.set_xticks(marken, [f"{s.zahl(v)} €" for v in marken])
    ax.minorticks_off()
    g.text(76 + 738 / 2, g.unten - 14, "So viel verdienen Menschen dieser Staatsbürgerschaft in Deutschland im Mittel (brutto im Monat)", 13, s.TEXT2, ha="center")
    g.speichern(u[["land", "faktor", spalte, "tatverdaechtige"]])


def alle(variante="bereinigt"):
    daten = l.lade(variante)
    zusammenhang(daten)  # Grafik: 26_einkommen_zusammenhang
