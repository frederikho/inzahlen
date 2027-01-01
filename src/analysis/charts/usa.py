"""Vergleich mit den USA: Wie unterscheiden sich dieselben Herkunftsländer?

Deutschland  Tatverdächtige bei Körperverletzung je Einwohner (PKS), geteilt
             durch den Wert der Deutschen
USA          Männer von 18 bis 54 in Gefängnissen und anderen Anstalten,
             geteilt durch den Wert für in den USA Geborene gleichen Alters
Die beiden Maße sind nicht gleich; vergleichbar ist die Reihenfolge der
Herkunftsländer innerhalb eines Landes, nicht die Höhe zwischen den Ländern.
Grafik 24 zählt in beiden Staaten Männer und Frauen, bereinigt nach Alter und Geschlecht und nutzt für
Deutschland amtliche Raten (Straßenkriminalität, nur Menschen mit Wohnsitz in Deutschland).
"""
import numpy as np
import pandas as pd

import quellen_usa as q
from charts import daten as d
from charts import laendervergleich as l
from charts import quellen as beleg
from charts import stil as s
from pfade import PROCESSED

MIN_BEFRAGTE = 500      # Männer in der Stichprobe, damit ein Herkunftsland gezeigt wird
WENIGE_FAELLE = 10      # Befragte in Anstalten; Länder darunter werden nicht einzeln gezeigt
MUSLIMISCH_AB = 50      # Prozent
KLARE_MEHRHEIT = 200 / 3   # Prozent; für den Vergleich muslimischer und christlicher Länder
JAHR_RELIGION = 2025
STRASSE = "899000"   # Straßenkriminalität: amtliche Raten für mehr gemeinsame Länder als bei Gewaltkriminalität
LATEINAMERIKA = range(302, 400)   # Geburtsortcodes: Mexiko, Mittel- und Südamerika, Karibik
GRUPPEN = ("muslimische Mehrheit", "Lateinamerika und Karibik", "übrige Staaten")
FARBE_USA = s.farbe("usa")


def _gruppe(code, iso, muslime):
    if muslime.get(iso, 0) > MUSLIMISCH_AB:
        return GRUPPEN[0]
    return GRUPPEN[1] if code in LATEINAMERIKA else GRUPPEN[2]


def lade(variante="bereinigt"):
    """(Herkunftsländer mit Werten für beide Staaten, zusammengefasste US-Werte)"""
    zellen = d.lies("usa_acs_zellen")
    muslime = d.lies("muslimanteil").set_index("iso3").muslim_anteil_prozent
    iso = pd.Series({code: x[0] for code, x in q.GEBURTSLAND.items()})
    gruppe = pd.Series({code: _gruppe(code, i, muslime) for code, i in iso.items()})
    # alle Herkunftsländer zusammengefasst, gewichtet nach Zahl der Menschen
    gesamt = q.anstaltsquoten(zellen, gruppe)

    usa = q.anstaltsquoten(zellen, iso).rename_axis("iso3")
    code = pd.Series(iso.index, index=iso.to_numpy()).groupby(level=0).first()
    usa["gruppe"] = [gruppe[code[i]] for i in usa.index]
    usa["muslim_anteil_prozent"] = muslime.reindex(usa.index)
    deutschland = l._je_land(l.lade(variante)).set_index("iso3")
    beide = usa[usa.befragte >= MIN_BEFRAGTE].join(
        deutschland[["land", "faktor", "tatverdaechtige", "jahr"]].rename(columns={"faktor": "faktor_de"}),
        how="inner")
    return beide.rename(columns={"faktor": "faktor_usa"}), gesamt


def _marken(ax, von, bis, achse="y", schritt=1):
    """Zweierpotenzen; schritt=2: nur jede zweite, von 1 aus gezählt"""
    marken = [2.0 ** k for k in range(-6, 7, schritt) if von <= 2.0 ** k <= bis]
    brueche = {1 / 2: "½", 1 / 4: "¼", 1 / 8: "⅛"}
    namen = [f"{brueche.get(m, f'1/{round(1 / m)}' if m < 1 else round(m))}×" for m in marken]
    (ax.set_yticks if achse == "y" else ax.set_xticks)(marken, namen)
    ax.minorticks_off()


def _nach_religion():
    """Herkunftsländer mit klarer Mehrheitsreligion, für die es eine amtliche deutsche Rate gibt; Männer und
    Frauen, beide Staaten nach Alter und Geschlecht bereinigt"""
    iso = pd.Series({code: x[0] for code, x in q.GEBURTSLAND.items()})
    usa = q.anstaltsquoten(d.lies("usa_acs_geschlecht"), iso, gleich=("alter_ab", "geschlecht"))
    usa["land"] = pd.Series({x[0]: x[1] for x in q.GEBURTSLAND.values()})
    t = usa.join(d.bereinigt_ansaessig(JAHR_RELIGION, STRASSE).rename("faktor_de"), on="land").join(
        d.lies("muslimanteil").set_index("iso3").drop(columns="jahr"))
    t = t[t.faktor_de.notna() & (t.land != "Deutschland") & (t.befragte_in_anstalten >= WENIGE_FAELLE)]
    teile = [t[t[spalte] >= KLARE_MEHRHEIT].assign(religion=name)
             for name, spalte in (("muslimisch", "muslim_anteil_prozent"), ("christlich", "christ_anteil_prozent"))]
    t = pd.concat(teile).rename(columns={"faktor": "faktor_usa"})
    return t.sort_values(["religion", "faktor_de"], ascending=False)


def gleiche_herkunft():
    t = _nach_religion()
    jahr = JAHR_RELIGION
    mus, chr_ = (t[t.religion == r] for r in ("muslimisch", "christlich"))
    if not (mus.faktor_usa.median() <= chr_.faktor_usa.median() and mus.faktor_usa.max() <= chr_.faktor_usa.max()):
        raise ValueError("Titel der Grafik 24 passt nicht mehr zu den Daten")
    beispiel = t.set_index("land").loc["Marokko"]
    g = s.Grafik(
        "24_gleiche_herkunft_deutschland_usa",
        "Kriminalität: In den USA fallen muslimische Länder nicht stärker auf als christliche",
        "Kriminalität von Eingewanderten nach Herkunftsland, verglichen mit Einheimischen gleichen Alters und Geschlechts "
        "(1×)",
        f"{beleg.pks(jahr, 'Belastungszahlen')}; {beleg.bundestag('21/6365')}; {beleg.destatis(beleg.register(jahr - 1), beleg.fortschreibung(jahr - 1))}; "
        f"U.S. Census Bureau, American Community Survey {q.ZEITRAUM} (Mikrodaten); Pew Research Center; eigene Berechnung.",
        hinweise=["Religion: Mehrheit im Herkunftsland, nicht bei den Eingewanderten. Deutschland: nur Tatverdächtige mit "
                  "Wohnsitz in Deutschland."],
        hinweise_website=[
            "Deutschland: Tatverdächtige bei Straßenkriminalität je Einwohner ab 8 Jahren, nur Menschen mit Wohnsitz in "
            "Deutschland. USA: Anteil der 18- bis 54-Jährigen, die in einer Anstalt untergebracht sind (überwiegend "
            "Gefängnisse, auch Abschiebehaft, Pflege- und psychiatrische Einrichtungen; alle Straftaten). Wer abgeschoben "
            "wurde, fehlt.",
            d.STRASSENKRIMINALITAET,
            "Die Punkte messen Verschiedenes: in Deutschland den Verdacht bei bestimmten Straftaten, in den USA die "
            "Unterbringung in einer Anstalt. Vergleichen lassen sich deshalb die Länder innerhalb Deutschlands oder "
            f"innerhalb der USA. Der Wert {s.zahl(beispiel.faktor_de, 1)} für Marokko in Deutschland und "
            f"{s.zahl(beispiel.faktor_usa, 2)} in den USA heißt zum Beispiel nicht, dass Marokkaner hier "
            f"{s.zahl(round(beispiel.faktor_de, 1) / round(beispiel.faktor_usa, 2))}-mal so kriminell sind wie dort.",
            "Männer und Frauen, in beiden Staaten "
            "[nach Alter und Geschlecht bereinigt](grafik:alters-und-geschlechtsbereinigte-raten): Verglichen wird mit Deutschen "
            "und mit in den USA Geborenen gleichen Alters und Geschlechts.",
            "Religion: Mindestens zwei Drittel der Bevölkerung des Herkunftslands sind Muslime oder Christen (2020). "
            "Welche Religion die Eingewanderten haben, ist nicht erfasst. In die USA sind auch viele Angehörige "
            "religiöser Minderheiten ausgewandert.",
            "Ausgewählt sind Länder aus den 15 Ausländergruppen mit den meisten Tatverdächtigen bei Straßenkriminalität in "
            f"Deutschland, für die es mindestens {WENIGE_FAELLE} Befragte in US-Anstalten gibt. Syrien und Algerien fehlen "
            "deshalb. Die US-Werte stammen aus einer Stichprobe und sind bei kleinen Gruppen ungenau.",
            "Die Grafik zeigt nicht, warum sich die Werte unterscheiden. In beide Staaten wandern verschiedene Menschen "
            "aus verschiedenen Gründen ein."],
        breite=s.SCHMAL, hoehe=510 + 40 * (len(t) + 2),
        legende=[(f"Deutschland {jahr}: Verdacht auf Straßenkriminalität", s.NICHTDEUTSCH, "punkt"),
                 (f"USA {q.ZEITRAUM}: in Gefängnissen und Anstalten", FARBE_USA, "punkt"),
                 ("wie Einheimische", s.DEUTSCH, "linie")])
    oben, hoehe = g.oben + 6, g.unten - g.oben - 80
    ax = g.achse(216, oben, g.breite - 216 - g.RAND, hoehe)
    von, bis = 1 / 64, t.faktor_de.max() * 2
    zeilen = len(t) + 2
    lage = {}
    y = zeilen - 1
    for name, x in (("Muslimische Mehrheit", mus), ("Christliche Mehrheit", chr_)):
        g.text(g.RAND, oben + hoehe * (1 - (y + 0.7) / (zeilen + 0.4)), name, 15, fett=True)
        for iso in x.index:
            y -= 1
            lage[iso] = y
        y -= 1
    y = pd.Series(lage).reindex(t.index)
    ax.hlines(y, t.faktor_usa, t.faktor_de, color=s.BLASS, lw=s.pt(1.5), zorder=2)
    for spalte, farbe in (("faktor_usa", FARBE_USA), ("faktor_de", s.NICHTDEUTSCH)):
        ax.scatter(t[spalte], y, s=s.pt(12) ** 2, color=farbe, edgecolors="white", linewidths=s.pt(1), zorder=5)
    for spalte, stellen, dx, ha in (("faktor_de", 1, 10, "left"), ("faktor_usa", 2, -10, "right")):
        for iso, w in t[spalte].items():
            ax.annotate(s.zahl(w, stellen) + "×", (w, y[iso]), xytext=(dx, 0), textcoords="offset points", ha=ha,
                        va="center", fontsize=s.pt(12), color=s.TEXT2, zorder=4,
                        bbox={"fc": "white", "ec": "none", "pad": 0.5})
    ax.set_xscale("log", base=2)
    ax.set_xlim(von, bis)
    ax.set_ylim(-0.7, zeilen - 0.3)
    _marken(ax, von, bis, "x", schritt=2)
    ax.set_yticks(y, ["Russland" if x == "Russische Föderation" else l.name(x) for x in t.land])
    ax.axvline(1, color=s.DEUTSCH, lw=s.pt(1.5), zorder=1)
    s.gitter(ax, "x")
    mitte = 216 + (g.breite - 216 - g.RAND) * np.log(1 / von) / np.log(bis / von)
    g.text(mitte - 12, oben + hoehe + 50, "← weniger kriminell als Einheimische", 13, s.TEXT2, ha="right")
    g.text(mitte + 12, oben + hoehe + 50, "krimineller als Einheimische →", 13, s.TEXT2)
    g.speichern(t[["land", "religion", "faktor_de", "faktor_usa", "faktor_von", "faktor_bis", "befragte",
                   "befragte_in_anstalten"]])
    print(t[["land", "religion", "faktor_de", "faktor_usa", "befragte_in_anstalten"]].round(2).to_string())


def alle(variante="bereinigt"):
    if not (PROCESSED / "muslimanteil.csv").exists():
        print("  ohne data/processed/muslimanteil.csv: USA-Vergleich ausgelassen")
        return
    beide, gesamt = lade(variante)
    gleiche_herkunft()  # Grafik: 24_gleiche_herkunft_deutschland_usa
    spalten = ["faktor_de", "faktor_usa", "muslim_anteil_prozent"]
    print(beide.groupby("gruppe")[spalten[:2]].agg(["size", "median"]).round(2).to_string())
    print(beide[spalten].rank().corr().round(2).to_string())
    print(gesamt.round(3).to_string())
