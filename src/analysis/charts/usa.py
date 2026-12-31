"""Vergleich mit den USA: Wie unterscheiden sich dieselben Herkunftsländer?

Deutschland  Tatverdächtige bei Körperverletzung je Einwohner (PKS), geteilt
             durch den Wert der Deutschen
USA          Männer von 18 bis 54 in Gefängnissen und anderen Anstalten,
             geteilt durch den Wert für in den USA Geborene gleichen Alters
Die beiden Maße sind nicht gleich; vergleichbar ist die Reihenfolge der
Herkunftsländer innerhalb eines Landes, nicht die Höhe zwischen den Ländern.
Grafik 24 zählt in beiden Staaten Männer und Frauen und bereinigt nach Alter und Geschlecht.
"""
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
JE_RELIGION = 8
JAHRE_RELIGION = (2023, 2024, 2025)   # Deutschland, zusammengefasst wie die US-Daten
LATEINAMERIKA = range(302, 400)   # Geburtsortcodes: Mexiko, Mittel- und Südamerika, Karibik
GRUPPEN = ("muslimische Mehrheit", "Lateinamerika und Karibik", "übrige Staaten")
FARBE_USA = s.farbe("usa")


def _quelle(jahre, tabellen: str) -> str:
    return (f"{beleg.pks(jahre, tabellen)}; {beleg.bevoelkerung_je_staat(jahre)}; U.S. Census Bureau, "
            f"American Community Survey {q.ZEITRAUM} (Mikrodaten); Pew Research Center; eigene Berechnung.")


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
    """Herkunftsländer mit klarer Mehrheitsreligion; Männer und Frauen, beide Staaten
    nach Alter und Geschlecht bereinigt. Je Religion die größten Gruppen in Deutschland."""
    iso = pd.Series({code: x[0] for code, x in q.GEBURTSLAND.items()})
    usa = q.anstaltsquoten(d.lies("usa_acs_geschlecht"), iso, gleich=("alter_ab", "geschlecht"))
    usa["land"] = pd.Series({x[0]: x[1] for x in q.GEBURTSLAND.values()})
    jahr = max(JAHRE_RELIGION)
    bev = d.lies("bevoelkerung_alter")
    bev = bev[(bev.jahr == jahr) & (bev.geschlecht == "insgesamt")].groupby("land").anzahl.sum()
    t = usa.join(d.bereinigt_mehrere_jahre(JAHRE_RELIGION, "220000").rename("faktor_de"), on="land").join(
        bev.rename("einwohner_de"), on="land").join(d.lies("muslimanteil").set_index("iso3").drop(columns="jahr"))
    t = t[t.faktor_de.notna() & (t.land != "Deutschland") & (t.befragte_in_anstalten >= WENIGE_FAELLE)]
    teile = [t[t[spalte] >= KLARE_MEHRHEIT].nlargest(JE_RELIGION, "einwohner_de").assign(religion=name)
             for name, spalte in (("muslimisch", "muslim_anteil_prozent"), ("christlich", "christ_anteil_prozent"))]
    t = pd.concat(teile).rename(columns={"faktor": "faktor_usa"})
    return t.sort_values(["religion", "faktor_de"], ascending=False)


def gleiche_herkunft():
    t = _nach_religion()
    jahre = f"{JAHRE_RELIGION[0]}–{JAHRE_RELIGION[-1]}"
    mus, chr_ = (t[t.religion == r] for r in ("muslimisch", "christlich"))
    if not (len(mus) == len(chr_) == JE_RELIGION and mus.faktor_usa.median() <= chr_.faktor_usa.median()
            and mus.faktor_usa.max().round(1) <= chr_.faktor_usa.max().round(1)):
        raise ValueError("Titel der Grafik 24 passt nicht mehr zu den Daten")
    g = s.Grafik(
        "24_gleiche_herkunft_deutschland_usa",
        "Kriminalität: In den USA fallen muslimische Länder nicht stärker auf als christliche",
        "Kriminalität von Eingewanderten nach Herkunftsland, verglichen mit Einheimischen gleichen Alters und Geschlechts "
        "(1×)",
        _quelle(jahre, "Tabellen T62, T40/T50"),
        hinweise=["Religion: Mehrheit im Herkunftsland, nicht bei den Eingewanderten. Der Abstand der Punkte ist kein "
                  "genauer Unterschied, weil die Maße verschieden sind."],
        hinweise_website=[
            "Deutschland: Tatverdächtige je Einwohner, auch Personen ohne Wohnsitz in Deutschland. USA: Anteil der 18- "
            "bis 54-Jährigen, die in einer Anstalt untergebracht sind (überwiegend Gefängnisse, auch Abschiebehaft, "
            "Pflege- und psychiatrische Einrichtungen; alle Straftaten). Wer abgeschoben wurde, fehlt. Weil die Maße verschieden "
            "sind, ist der Abstand zwischen den Punkten kein genauer Unterschied.",
            "Männer und Frauen, in beiden Staaten "
            "[nach Alter und Geschlecht bereinigt](grafik:alters-und-geschlechtsbereinigte-raten): verglichen wird mit Deutschen "
            "und mit in den USA Geborenen gleichen Alters und Geschlechts. In beiden Staaten sind mehrere Jahre "
            "zusammengefasst.",
            f"Religion: Mindestens zwei Drittel der Bevölkerung des Herkunftslands sind Muslime oder Christen (2020). "
            f"Welche Religion die Eingewanderten haben, ist nicht erfasst. In die USA sind auch viele Angehörige "
            f"religiöser Minderheiten ausgewandert.",
            f"Gezeigt werden je Religion die {JE_RELIGION} größten Gruppen in Deutschland ({max(JAHRE_RELIGION)}) mit mindestens "
            f"{WENIGE_FAELLE} Befragten in US-Anstalten. Syrien fehlt deshalb. Die US-Werte stammen aus einer "
            f"Stichprobe und sind bei kleinen Gruppen ungenau.",
            "Die Grafik zeigt nicht, warum sich die Werte unterscheiden. In beide Staaten wandern verschiedene Menschen "
            "aus verschiedenen Gründen ein."],
        breite=s.SCHMAL, hoehe=int(490 + 34 * (len(t) + 2)),
        legende=[(f"Deutschland {jahre}: Verdacht auf Körperverletzung", s.NICHTDEUTSCH, "punkt"),
                 (f"USA {q.ZEITRAUM}: in Gefängnissen und Anstalten", FARBE_USA, "punkt"),
                 ("wie Einheimische", s.DEUTSCH, "linie")])
    oben, hoehe = g.oben + 6, g.unten - g.oben - 50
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
    ax.set_yticks(y, [l.name(x) for x in t.land])
    ax.axvline(1, color=s.DEUTSCH, lw=s.pt(1.5), zorder=1)
    s.gitter(ax, "x")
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
