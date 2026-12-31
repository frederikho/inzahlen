"""Dunkelfeld: Werden Taten je nach Herkunft des Täters unterschiedlich oft bekannt?

Sechs Grafiken:
die Bausteine (Anzeigen, Opferanteile), die daraus folgenden Faktoren und was
sie für das Verhältnis in der Polizeistatistik bedeuten könnten.
"""
import math

from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path

from pfade import PROCESSED

from . import daten as d
from . import stil as s

TABELLEN = ("anzeigequoten", "opferanteile", "anzeigefaktoren")
KFN = "KFN-Forschungsberichte 107, 144 und 171"
GUTACHTEN = "Pfeiffer/Baier/Kliem 2018"
BEFRAGUNGEN = f"{KFN}; {GUTACHTEN}; Mansel/Albrecht 2003; Schwind u. a. 2001"


# --- gemeinsames Zeichnen --------------------------------------------------
def _bild(name, titel, untertitel, quelle, bloecke, xlim, ticks, hinweise=(), legende=(), log=False,
          referenz=None, richtung=None, kopf=None, tickfmt=lambda v: s.zahl(v), daten=None,
          hinweise_website=None, pfeil=None, versetzen=True):
    """Zeilen mit Punkten auf gemeinsamer Achse.

    bloecke: [(Überschrift, [Zeile])]; Zeile: dict mit name, zusatz, punkte
    [(x, Farbe, gefüllt oder "raute")], wert (Text) und wahlweise spanne (von, bis).
    referenz: (x, Beschriftung); richtung: (links, rechts).
    pfeil: (Name der Zeile, Überschrift), verbunden durch einen eckigen Pfeil am linken Rand.
    versetzen: nahe Punkte senkrecht auseinanderrücken; sonst überlappen sie auf der Linie.
    """
    breite = s.SCHMAL
    zeilenhoehe, blockhoehe = 50, 38
    koerper = sum(blockhoehe * bool(u) + zeilenhoehe * len(z) for u, z in bloecke)
    koerper += 22 * bool(referenz) + 20 * bool(kopf) + 34 + 22 * bool(richtung)
    angaben = dict(name=name, titel=titel, untertitel=untertitel, quelle=quelle, hinweise=hinweise,
                   breite=breite, legende=legende, hinweise_website=hinweise_website)
    probe = s.Grafik(hoehe=3000, **angaben)
    hoehe = math.ceil(probe.oben + koerper + (probe.hoehe - probe.unten))
    s.plt.close(probe.fig)
    g = s.Grafik(hoehe=hoehe, **angaben)

    rand = g.RAND
    werte_px = 14.5
    breiteste = max(g._breite(z["wert"], werte_px) for _, zeilen in bloecke for z in zeilen if z["wert"])
    namen = max(max(g._breite(z["name"], 15), g._breite(z["zusatz"], 12.5)) for _, zeilen in bloecke for z in zeilen)
    x0, x1 = rand + namen + 30, breite - rand - breiteste - 30
    y = g.oben
    if referenz:
        y += 22
    if kopf:
        g.text(breite - rand, y + 4, kopf, 13, s.TEXT2, ha="right")
        y += 20
    oben = y
    ende = oben + koerper - 22 * bool(referenz) - 20 * bool(kopf) - 34 - 22 * bool(richtung)
    ax = g.achse(x0, oben, x1 - x0, ende - oben)
    if log:
        ax.set_xscale("log")
    ax.set_xlim(*xlim)
    ax.set_ylim(ende - oben, 0)  # eine Einheit = ein Pixel
    ax.set_yticks([])
    ax.set_xticks(ticks)
    ax.set_xticks([], minor=True)
    ax.xaxis.set_major_formatter(lambda v, _: tickfmt(v))
    ax.tick_params(labelsize=s.pt(13))
    ax.spines["bottom"].set_visible(False)

    lage = 0
    hoehen = {}  # Mitte jeder Überschrift und jedes Zeilennamens, für den Pfeil
    for ueberschrift, zeilen in bloecke:
        if ueberschrift:
            hoehen[ueberschrift] = oben + lage + blockhoehe / 2 + 4
            g.text(rand, oben + lage + blockhoehe / 2 + 4, ueberschrift, 15, fett=True)
            lage += blockhoehe
        for z in zeilen:
            ohne_zusatz = 0 if z["zusatz"] else 9
            hoehen[z["name"]] = oben + lage + 15 + ohne_zusatz
            g.text(rand, oben + lage + 15 + ohne_zusatz, z["name"], 15)
            g.text(rand, oben + lage + 34, z["zusatz"], 12.5, s.TEXT2)
            mitte = lage + 25
            ax.plot(xlim, [mitte, mitte], color=s.GITTER, lw=s.pt(1), zorder=1)
            for t in ticks:
                ax.plot([t, t], [mitte - 5, mitte + 5], color=s.GITTER, lw=s.pt(1), zorder=1)
            if referenz:
                halb = 15
                ax.plot([referenz[0]] * 2, [mitte - halb, mitte + halb], color=s.DEUTSCH, lw=s.pt(2), zorder=2)
            xs = [x for x, *_ in z["punkte"]]
            von, bis = z.get("spanne") or (min(xs), max(xs))
            if not (xlim[0] <= min(von, *xs) and max(bis, *xs) <= xlim[1]):
                raise ValueError(f"{name}: Wert außerhalb der Achse ({z['name']})")
            if bis > von:
                ax.plot([von, bis], [mitte, mitte], color=s.BLASS, lw=s.pt(5), zorder=3,
                        solid_capstyle="round")
            # Punkt: (x, Farbe, gefüllt) oder zusätzlich die Größe in Pixeln
            versatz = _versatz(ax, z["punkte"]) if versetzen else {}
            for i, (x, farbe, voll, *groesse) in enumerate(z["punkte"]):
                raute = voll == "raute"
                ax.plot([x], [mitte + versatz.get(i, 0)], "D" if raute else "o",
                        ms=s.pt(groesse[0] if groesse else 10 if raute else 12),
                        mfc=farbe if voll else ("none" if groesse else "white"),
                        mec=farbe if not voll else "white", mew=s.pt(2.2 if not voll else 1.5), zorder=4)
            g.text(breite - rand, oben + mitte, z["wert"], werte_px, ha="right")
            lage += zeilenhoehe
    if pfeil:
        von, nach = (hoehen[k] for k in pfeil)
        aussen, innen = rand - 20, rand - 6
        g.fig.add_artist(FancyArrowPatch(
            path=Path([(x / breite, 1 - h / g.hoehe) for x, h in
                       ((innen, von), (aussen, von), (aussen, nach), (innen, nach))]),
            transform=g.fig.transFigure, arrowstyle="->", mutation_scale=s.pt(12),
            color=s.BLASS, lw=s.pt(1.8), fill=False, joinstyle="miter", capstyle="butt"))
    if referenz:
        anteil = ((math.log(referenz[0] / xlim[0]) / math.log(xlim[1] / xlim[0])) if log
                  else (referenz[0] - xlim[0]) / (xlim[1] - xlim[0]))
        g.text(x0 + anteil * (x1 - x0), oben - 11, referenz[1], 13, s.DEUTSCH, fett=True,
               ha="center")
    if richtung:
        g.text(rand, ende + 42, richtung[0], 13, s.TEXT2)
        g.text(breite - rand, ende + 42, richtung[1], 13, s.TEXT2, ha="right")
    g.speichern(daten)


def _versatz(ax, punkte, naehe=10, schritt=11):
    """Punkte, die sich verdecken würden, senkrecht versetzen: Index → Pixel.
    Größere Ringe (mit eigener Größenangabe) bleiben, wo sie sind."""
    lagen = sorted((ax.transData.transform((x, 0))[0], i) for i, (x, *rest) in enumerate(punkte) if len(rest) == 2)
    gruppen = []
    for lage, i in lagen:
        if gruppen and lage - gruppen[-1][-1][0] < naehe:
            gruppen[-1].append((lage, i))
        else:
            gruppen.append([(lage, i)])
    return {i: (n - (len(g) - 1) / 2) * schritt for g in gruppen for n, (_, i) in enumerate(g)}


def _zeile(name, zusatz, punkte, wert, **weitere):
    return dict(name=name, zusatz=zusatz, punkte=punkte, wert=wert, **weitere)


# --- Anzeigen ---------------------------------------------------------------
JUGENDLICHE = ("Jugendliche: Neuntklässler. Die Studien sind verschieden angelegt; sie zeigen keine Entwicklung über die "
               "Jahre.")
BEFRAGT = [  # FB 107 S. 9, 27–30, 41; FB 144 S. 7, 23, 25, 43; FB 171 S. 10, 27, 41; Schwind S. 28; Mansel/Albrecht S. 346
    "Jugendliche: Das Kriminologische Forschungsinstitut Niedersachsen ließ Neuntklässler im Unterricht anonyme Fragebögen "
    "ausfüllen. 2007/08 waren es 44.610 in ganz Deutschland, in den späteren Studien jeweils rund 9.000 bis 11.000 in "
    "Niedersachsen. Wer Gewalt erlebt hatte, gab an, ob die letzte Tat angezeigt wurde. Die Studien sind verschieden "
    "angelegt; sie zeigen keine Entwicklung über die Jahre.",
    "Erwachsene: In Bochum wurden 1.661 zufällig ausgewählte Einwohner ab 14 Jahren persönlich oder am Telefon befragt. Für "
    "die Studie 2003 wurden 2.081 Menschen ab 18 Jahren in ganz Deutschland persönlich befragt. 2003 ist das Jahr der "
    "Veröffentlichung; wann die Befragung stattfand, steht dort nicht."]
ERWACHSENE = ("Erwachsene: In Bochum gab es nur 102 Fälle, der Unterschied kann Zufall sein. Für ganz Deutschland lässt er "
              "sich nicht mehr sicher nachweisen, wenn man die Art der Tat und ihre Folgen berücksichtigt.")
# kürzer, für das Bild; erklärt „Unterschied unsicher“
UNSICHER = "Unterschied unsicher"
ERWACHSENE_KURZ = ("„Unterschied unsicher“: In Bochum kann er Zufall sein, es gab nur 102 Fälle. Für ganz Deutschland lässt er sich "
                   "nicht mehr sicher nachweisen, wenn man Art und Folgen der Tat berücksichtigt.")
# steht gleich in den Grafiken 38 und 41
AUSLAENDISCH = ("„Ausländisch“ heißt: Die Befragten hielten den Täter für ausländisch oder gaben an, dass er einen "
                "Migrationshintergrund hat.")
ZUFALL = ("Dass die Unterschiede zwischen den Gruppen, also nach Herkunft von Tätern und Opfern, nur Zufall sind, ist laut "
          "den Studien 2017 und 2024 sehr unwahrscheinlich. Für die Studien 2007/08 und 2015 haben wir dazu keine Angabe "
          "gefunden.")


# Grafik 38 (Prozent) und Grafik 41 (Verhältnis) zeigen dieselben Zeilen und Daten: (Kennung, Name, Zusatz)
JE_STRAFTAT = "Jugendliche, Studie 2007/08: je Straftat"
ZEILEN = [
    ("Jugendliche: alle Gewalttaten", [("gewalt2007", "Studie 2007/08", "bundesweit"),
                                       ("gewalt2015", "Studie 2015", "Niedersachsen"),
                                       ("gewalt2017", "Studie 2017", "Niedersachsen"),
                                       ("gewalt2024", "Studie 2024", "Niedersachsen")]),
    (JE_STRAFTAT, [("raub2007", "Raub", ""), ("schwer2007", "Schwere Körperverletzung", ""),
                   ("leicht2007", "Leichte Körperverletzung", "")]),
    ("Erwachsene: verschiedene Straftaten", [("bochum", "Studie 1998", f"Bochum, {UNSICHER}"),
                                             ("mansel", "Studie 2003", f"bundesweit, {UNSICHER}")]),
]
OPFER = "Eingerechnet sind Opfer mit und ohne Migrationshintergrund, bei Jugendlichen so verteilt wie in der Studie 2007/08."
WER_ERWACHSENE = ("In Bochum zählen laut Studie nur deutsche Opfer; die Fallzahlen (67 Taten deutscher, 35 ausländischer Täter) "
                  "entsprechen aber allen Opfern, die den Täter gesehen haben. In der Befragung für ganz Deutschland berichten "
                  "auch Zeugen und Angehörige.")


def _anzeigen():
    """Daten der Grafiken 38 und 41: mit leichter Körperverletzung, ohne Polizeikontakt (misst Täter statt Taten).
    In die Rechnung (Grafik 42) geht leichte Körperverletzung nicht eigens ein, weil sie in „alle Gewalttaten“ steckt."""
    f = d.lies("anzeigefaktoren").set_index("kennung").loc[[k for _, z in ZEILEN for k, _, _ in z]]
    if not ((f.drop("schwer2007").faktor > 1.1).all() and 0.95 < f.faktor["schwer2007"] < 1.05
            and sorted(f.index[f.abgesichert == "ja"]) == ["gewalt2017", "gewalt2024"]):
        raise ValueError("Titel oder Hinweise der Grafiken 38 und 41 passen nicht mehr zu den Daten")
    for _, zeilen in ZEILEN:
        for kennung, _, zusatz in zeilen:
            if (f.abgesichert[kennung] not in ("ja", "keine Angabe")) != zusatz.endswith(UNSICHER):
                raise ValueError(f"Grafiken 38 und 41: Angabe zur Sicherheit passt nicht ({kennung})")
    return f


def _beispiel(f):
    """Warum schwere Körperverletzung herausfällt"""
    z = f.loc["schwer2007"]
    if not (z.r_ai > z.r_ii and z.r_aa < z.r_ia):
        raise ValueError("Beispiel in den Hinweisen der Grafiken 38 und 41 passt nicht mehr zu den Daten")
    return ("Bei schwerer Körperverletzung zeigten Opfer ohne Migrationshintergrund ausländische Täter etwas häufiger an als "
            f"deutsche ({s.zahl(z.r_ai, 1)} gegen {s.zahl(z.r_ii, 1)} Prozent), Opfer mit Migrationshintergrund seltener "
            f"({s.zahl(z.r_aa, 1)} gegen {s.zahl(z.r_ia, 1)} Prozent). Zusammen gleicht sich das fast aus.")


def anzeigen():
    f = _anzeigen()
    _bild(
        "38_dunkelfeld_anzeigen",
        "Wie oft deutsche und ausländische Täter angezeigt werden",
        "So viel Prozent der erlebten Taten wurden angezeigt, laut Befragungen in Deutschland. " + AUSLAENDISCH,
        f"{BEFRAGUNGEN}; eigene Berechnung.",
        [(u, [_zeile(n, z,
                     [(f.quote_deutsch[k], s.DEUTSCH, True), (f.quote_auslaendisch[k], s.NICHTDEUTSCH, True)],
                     f"{s.zahl(f.quote_deutsch[k], 1)} / {s.zahl(f.quote_auslaendisch[k], 1)} %")
              for k, n, z in zeilen]) for u, zeilen in ZEILEN],
        (0, 60), [0, 20, 40, 60], tickfmt=lambda v: f"{v:.0f} %", kopf="deutsch / ausländisch",
        legende=[("Täter deutsch", s.DEUTSCH, "punkt"), ("Täter ausländisch", s.NICHTDEUTSCH, "punkt")],
        pfeil=("Studie 2007/08", JE_STRAFTAT), versetzen=False,
        hinweise=[JUGENDLICHE, ERWACHSENE_KURZ, OPFER],
        hinweise_website=[
            *BEFRAGT,
            OPFER + " Die Prozentwerte für Jugendliche haben wir daraus berechnet. Eine weitere Grafik zeigt, "
            "[wie viel häufiger ausländische Täter angezeigt werden](grafik:dunkelfeld-faktor).",
            _beispiel(f),
            ZUFALL,
            "Der Bericht zur Studie 2007/08 sagt nicht, ob die Anzeigequoten für ganz "
            "Deutschland oder nur für Westdeutschland gelten.",
            "Auch die Bekanntschaft spielt eine Rolle: In der Studie 2015 wurden unbekannte Täter in 29,5 Prozent der Fälle "
            "angezeigt, Bekannte in 12,7 Prozent. Nach Herkunft getrennt haben wir diese Zahlen in den Berichten nicht gefunden.",
            ERWACHSENE + " Geprüft wurde das nur für Befragte ohne Migrationshintergrund.",
            WER_ERWACHSENE],
        daten=f[["erhebung", "gruppe", "delikt", "quote_deutsch", "quote_auslaendisch", "abgesichert"]].reset_index())


def faktor():
    f = _anzeigen()
    # ohne die gemessene Verteilung der Opfer können diese Werte unter 1 fallen (steht in den Hinweisen)
    if sorted(f.index[f.faktor_min < 1]) != ["gewalt2015", "raub2007", "schwer2007"]:
        raise ValueError("Hinweis zur Verteilung der Opfer in Grafik 41 passt nicht mehr zu den Daten")
    verteilung = (OPFER + " Träfen die Taten andere Opfer, könnten die Werte für 2015, Raub und schwere Körperverletzung auch unter 1× "
                  "liegen.")
    _bild(
        "41_dunkelfeld_faktor",
        "Wie viel häufiger ausländische Täter angezeigt werden als deutsche",
        "Wie oft Taten ausländischer Täter angezeigt wurden, verglichen mit Taten deutscher Täter (1×), laut Befragungen in "
        "Deutschland. " + AUSLAENDISCH,
        f"{BEFRAGUNGEN}; eigene Berechnung.",
        [(u, [_zeile(n, z, [(1, s.DEUTSCH, True), (f.faktor[k], s.NICHTDEUTSCH, True)], f"{s.zahl(f.faktor[k], 2)}×")
              for k, n, z in zeilen]) for u, zeilen in ZEILEN],
        (0.75, 2.5), [1, 1.5, 2, 2.5],
        tickfmt=lambda v: f"{s.zahl(v, 0 if v % 1 == 0 else 1)}×", kopf="ausländisch zu deutsch",
        legende=[("Täter deutsch", s.DEUTSCH, "punkt"), ("Täter ausländisch", s.NICHTDEUTSCH, "punkt")],
        pfeil=("Studie 2007/08", JE_STRAFTAT), versetzen=False,
        hinweise=[JUGENDLICHE, ERWACHSENE_KURZ, verteilung],
        hinweise_website=[
            *BEFRAGT,
            verteilung + " Die Prozentwerte dahinter zeigt eine [eigene Grafik](grafik:dunkelfeld-anzeigen).",
            _beispiel(f),
            ZUFALL + " Für die hier berechneten Werte wurde das nicht geprüft.",
            ERWACHSENE + " Geprüft wurde das nur für Befragte ohne Migrationshintergrund.",
            WER_ERWACHSENE],
        daten=f.reset_index())


def alle(variante: str = "bereinigt"):
    if fehlt := [n for n in TABELLEN if not (PROCESSED / f"{n}.csv").exists()]:
        print(f"  übersprungen: Grafiken 38–43 (es fehlt {', '.join(fehlt)})")
        return
    anzeigen()  # Grafik: 38_dunkelfeld_anzeigen
    faktor()  # Grafik: 41_dunkelfeld_faktor
