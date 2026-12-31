"""Gemeinsames Erscheinungsbild aller Grafiken (an Our World in Data angelehnt).

Maße werden in Pixeln bei 100 dpi angegeben; gespeichert wird doppelt so fein.
"""
import json
import os
import math
import re
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.text import Text

from pfade import OUTPUT

from . import uebersetzung
from .farben import farbe

# Sprache der Texte auf den Grafiken. Sie gilt für den ganzen Lauf, weil auch
# Modulkonstanten übersetzt werden; gesetzt wird sie von grafiken.py --sprache.
SPRACHE = os.environ.get("GRAFIK_SPRACHE", "de")
ZIEL = OUTPUT / "charts" if SPRACHE == "de" else OUTPUT / "charts" / SPRACHE


def t(de: str, en: str) -> str:
    """Text in der Sprache dieses Laufs"""
    return {"de": de, "en": en}[SPRACHE]


_worte = None  # Wörterbuch der Grafik, die gerade entsteht (nur englischer Lauf)
_uebersetzt = set()  # daraus entstandene Texte


def _uebersetze(text):
    if not _worte or not isinstance(text, str):
        return text
    if fertig := _worte.finde(text):
        _uebersetzt.add(uebersetzung.zahlen(fertig))
    return uebersetzung.zahlen(fertig or text)


if SPRACHE != "de":  # jeder Text einer Grafik läuft hier durch, auch Achsen und Anmerkungen
    _setze_text = Text.set_text
    Text.set_text = lambda selbst, text: _setze_text(selbst, _uebersetze(text))


# Farben für Kategorien stehen in farben.toml; hier Kürzel für die häufigsten und die Farben des Rahmens
DEUTSCH, NICHTDEUTSCH = farbe("deutsche"), farbe("auslaender")
STUFEN = tuple(farbe(f"stufe_{i}") for i in (1, 2, 3))  # geordnete Töne für Rechenschritte
NACHT = "#0f2537"  # Marke: Titel, Reihe „insgesamt“
MARKE_HELL = "#3cc79b"
INSGESAMT = farbe("insgesamt")
LAND = NEUTRAL = farbe("land")
BLASS = farbe("uebrige")
TEXT = "#16232f"
AUF_HELL = "#0b0b0b"  # Schrift auf hellen Flächen
KASTEN = "#f3f6f8"  # Grund für Erklärkästen
TEXT2 = NEUTRAL
GITTER = "#dfe5ea"
ACHSE = "#c2c2c2"
ADRESSE = t("inzahlen.org", "infigures.org")
# Logo: Mittelpunkt und Radius in einem Feld von 32 × 32, Farbe, Deckkraft
LOGO = ((4.8, 27.2, 4.8, NACHT, 0.45), (11.5, 6.6, 6.6, NACHT, 0.8), (23.6, 18.5, 8.4, MARKE_HELL, 1))

# Die Schrift liegt bei (charts/fonts, Rechte in LIZENZ.md), damit die Grafiken auf
# jedem Rechner gleich aussehen. Eine installierte Fassung wird ausgeblendet.
SCHRIFT = "IBM Plex Sans"
font_manager.fontManager.ttflist = [f for f in font_manager.fontManager.ttflist if f.name != SCHRIFT]
# Matplotlib greift bei jeder Textmessung auf die Schriftdatei zu. Liegt das Projekt unter WSL auf einem
# Windows-Laufwerk, dauert eine Grafik damit rund 20-mal so lange; daher aus einer Kopie im Cache lesen.
_kopien = Path(matplotlib.get_cachedir()) / "inzahlen-schrift"
_kopien.mkdir(parents=True, exist_ok=True)
for _datei in sorted((Path(__file__).parent / "fonts").glob("*.ttf")):
    _inhalt, _kopie = _datei.read_bytes(), _kopien / _datei.name
    if not _kopie.exists() or _kopie.read_bytes() != _inhalt:
        _neu = _kopie.with_suffix(f".{os.getpid()}")  # erst fertig schreiben: Es können mehrere Läufe zugleich starten
        _neu.write_bytes(_inhalt)
        _neu.replace(_kopie)
    font_manager.fontManager.addfont(str(_kopie))
plt.rcParams.update({
    "font.family": [SCHRIFT, "DejaVu Sans"], "text.color": TEXT, "axes.edgecolor": ACHSE,
    "xtick.color": TEXT2, "ytick.color": TEXT2, "svg.hashsalt": "migration-in-zahlen",
})


# Schriftgrößen gelten für eine 1.200 Pixel breite Grafik. Die Website zeigt jede
# Grafik gleich breit (rund 1.140 Pixel); breitere brauchen größere Schrift, damit sie
# dort gleich groß ankommt. Mit 1,1 entspricht das Our World in Data: Achsen 13,5,
# Untertitel mindestens 15, Titel mindestens 25, Fußzeile 13 Pixel.
GRUNDBREITE, GRUNDSKALA = 1200, 1.1
# Format für alle neuen Grafiken: gleich große Schrift auf weniger Breite, damit sie auf
# Handys lesbarer ist; die Website zieht es nicht breiter (docs/2026-12-29-grafikformat.md)
SCHMAL = 850
_skala = 1.0  # der gerade gezeichneten Grafik; setzt Grafik()


def skala_fuer(breite: int) -> float:
    return GRUNDSKALA * max(breite, GRUNDBREITE) / GRUNDBREITE


def pt(px: float) -> float:
    """Punkt für Schrift, Linien und Marken, passend zur Breite der Grafik"""
    return px * 0.72 * _skala


def versatz(dx: float, dy: float) -> tuple[float, float]:
    """Abstand einer Beschriftung zu ihrem Punkt (offset points), passend zur Schriftgröße"""
    return dx * _skala, dy * _skala


def zahl(wert, stellen: int = 0) -> str:
    """deutsche Schreibweise: 1.234,5; englische: 1,234.5"""
    text = f"{wert:,.{stellen}f}"
    if SPRACHE == "en":
        return text
    return text.replace(",", "\0").replace(".", ",").replace("\0", ".")


class Grafik:
    """Eine Bildfläche mit Titel, Untertitel, Legende, Zeichenbereich und Fußzeile."""

    RAND = 36
    LOGO_PX, LOGO_ABSTAND = 18, 6  # Größe des Logos und Mindestabstand zum Text darüber, in Grundgröße

    def __init__(self, name, titel, untertitel, quelle, hinweise=(), breite=1200, hoehe=800,
                 legende=(), hinweise_website=None):
        """hoehe: bei Schrift in Grundgröße; wächst um das, was Titel, Legende und Fußzeilen
        durch die Skala mehr brauchen, damit der Zeichenbereich gleich hoch bleibt.
        hinweise_website: ausführlichere Hinweise, die auf der Website statt der kurzen stehen; andere
        Grafiken verlinkt man dort mit [Text](grafik:adresse)"""
        global _skala, _worte
        self.name, self.breite, self.hoehe = name, breite, hoehe
        titel_px, unter_px, fuss_px, fuss_zeile = 28, 16, 12.5, 18
        if not re.search("eigene (berechnung|darstellung|standardisierung)|own calculation", quelle, re.IGNORECASE):
            quelle = f"{quelle} {t('Eigene Berechnungen.', 'Own calculations.')}"
        if SPRACHE != "de":
            _worte = uebersetzung.fuer(name)
            _uebersetzt.clear()
            quelle = uebersetzung.quelle(quelle)
            self.deutsch = [x for x in (titel, untertitel, *hinweise, *(hinweise_website or ()))
                            if _worte and not _worte.finde(x)]
            titel, untertitel = _uebersetze(titel), _uebersetze(untertitel)
            hinweise = [_uebersetze(x) for x in hinweise]
            hinweise_website = hinweise_website and [_uebersetze(x) for x in hinweise_website]
            legende = [(_uebersetze(x), *rest) for x, *rest in legende]
        # Texte für die Website: dieselben wie auf der Grafik, außer hinweise_website ist angegeben
        self.texte = {"titel": titel, "untertitel": untertitel, "hinweise": list(hinweise_website or hinweise),
                      "quelle": quelle}
        zeilen = [*hinweise, f"{t('Quelle', 'Source')}: {quelle}"]
        self.kopf = (titel, untertitel, *hinweise)
        self.fig = plt.figure(figsize=(breite / 100, hoehe / 100), dpi=100, facecolor="white")
        self.renderer = self.fig.canvas.get_renderer()
        nutzbar = breite - 2 * self.RAND

        def schmal():
            """die Höhen der Grafiken sind für Fußzeilen angegeben, die ganz neben einem 24 Pixel großen Logo stehen"""
            return nutzbar - self._breite(ADRESSE, 14, fett=True) - 32 * _skala - 32

        def rahmenhoehe():
            """was Titel, Untertitel, Legende und Fußzeilen bei der geltenden Skala brauchen"""
            fuss = schmal()
            return _skala * (len(self._umbruch(titel, titel_px, nutzbar, fett=True)) * titel_px * 1.42
                             + len(self._umbruch(untertitel, unter_px, nutzbar)) * unter_px * 1.42
                             + (self._legende(legende, 0, zeichnen=False) / _skala if legende else 0)
                             + sum(len(self._umbruch(z, fuss_px, fuss)) for z in zeilen) * fuss_zeile)

        _skala = 1.0
        grund = rahmenhoehe()
        _skala = skala_fuer(breite)
        hoehe = round(hoehe + rahmenhoehe() - grund) - 8
        neben_logo = nutzbar - self._markenbreite() - 32
        # Zeilen weichen aus, solange ihre Unterlänge in Logo oder Abstand ragte; die letzte steht immer daneben
        daneben = math.ceil((self.LOGO_PX + self.LOGO_ABSTAND + 0.22 * fuss_px) / fuss_zeile)
        fusszeilen = self._umfliesse(zeilen, fuss_px, nutzbar, neben_logo, daneben)
        gespart = sum(len(self._umbruch(z, fuss_px, schmal())) for z in zeilen) - sum(map(len, fusszeilen))
        hoehe = self.hoehe = round(hoehe - gespart * fuss_zeile * _skala)
        self.fig.set_size_inches(breite / 100, hoehe / 100)

        y = 24
        titelbreite = nutzbar
        if breite == SCHMAL:  # Zeilen ähnlich lang, kein einzelnes Wort am Ende
            zeilenzahl = len(self._umbruch(titel, titel_px, nutzbar, fett=True))
            while zeilenzahl > 1 and len(self._umbruch(titel, titel_px, titelbreite - 20, fett=True)) == zeilenzahl:
                titelbreite -= 20
        y = self._absatz(titel, y, titel_px, NACHT, titelbreite, fett=True) + 6
        y = self._absatz(untertitel, y, unter_px, TEXT2, nutzbar)
        self.nach_kopf = y  # ab hier beginnt das Vorschaubild der Website
        if legende:
            y = self._legende(legende, y + 14)
        self.oben = y + 18

        fuss_zeile *= _skala
        unterkante = hoehe - 12
        oberlaenge = 0.78 * fuss_px * _skala  # von der Oberkante der Zeile bis zur Grundlinie
        self._marke(unterkante - fuss_zeile + oberlaenge)
        y = unterkante - sum(map(len, fusszeilen)) * fuss_zeile - 4 * (len(zeilen) - 1)
        self.unten = y - 18
        for absatz in fusszeilen:
            for zeile in absatz:
                self.text(self.RAND, y + oberlaenge, zeile, fuss_px, TEXT2, va="baseline")
                y += fuss_zeile
            y += 4

    # --- Rahmen -------------------------------------------------------------
    def _markenbreite(self):
        return self._breite(ADRESSE, 14, fett=True) + (8 + self.LOGO_PX) * _skala

    def _marke(self, grundlinie):
        """Logo und Adresse unten rechts, beide auf `grundlinie`"""
        mass = self.LOGO_PX / 32 * _skala
        rechts = self.breite - self.RAND
        self.text(rechts, grundlinie, ADRESSE, 14, NACHT, fett=True, ha="right", va="baseline")
        links = rechts - self._markenbreite()
        for x, y, r, farbe, deckung in LOGO:
            self.fig.add_artist(Line2D(
                [(links + x * mass) / self.breite], [1 - (grundlinie - 32 * mass + y * mass) / self.hoehe],
                marker="o", ls="", ms=2 * r * mass * 0.72, mew=0, color=farbe, alpha=deckung,
                transform=self.fig.transFigure))

    # --- Text -------------------------------------------------------------
    def _breite(self, text, px, fett=False):
        t = self.fig.text(0, 0, text, fontsize=pt(px), fontweight="bold" if fett else "normal")
        b = t.get_window_extent(self.renderer).width
        t.remove()
        return b

    def _umfliesse(self, absaetze, px, breite, neben_logo, daneben):
        """Fußzeilen je Absatz: volle Breite, nur die letzten `daneben` Zeilen lassen rechts Platz für das Logo"""
        for ueber_logo in range(sum(len(self._umbruch(a, px, neben_logo)) for a in absaetze), -1, -1):
            fertig, frei = [], ueber_logo
            for absatz in absaetze:
                fertig.append(self._umbruch(absatz, px, neben_logo, breit=(frei, breite)))
                frei -= len(fertig[-1])
            if ueber_logo <= sum(map(len, fertig)) - daneben:
                break
        return fertig

    def _umbruch(self, text, px, breite, fett=False, breit=(0, 0)):
        """breit: (Zahl, Breite) der ersten Zeilen, die eine andere Breite haben"""
        zeilen = []
        for absatz in text.split("\n"):
            zeile = ""
            for wort in absatz.split(" "):
                probe = f"{zeile} {wort}".strip()
                if zeile and self._breite(probe, px, fett) > (breit[1] if len(zeilen) < breit[0] else breite):
                    zeilen.append(zeile)
                    zeile = wort
                else:
                    zeile = probe
            zeilen.append(zeile)
        return zeilen

    def _absatz(self, text, y, px, farbe, breite, fett=False):
        for zeile in self._umbruch(text, px, breite, fett):
            self.text(self.RAND, y, zeile, px, farbe, fett=fett, va="top")
            y += px * 1.42 * _skala
        return y

    def text(self, x, y, inhalt, px=14, farbe=TEXT, fett=False, ha="left", va="center", **kw):
        """Text an Bildposition (Pixel, Ursprung oben links)."""
        return self.fig.text(x / self.breite, 1 - y / self.hoehe, inhalt, fontsize=pt(px),
                             color=farbe, fontweight="bold" if fett else "normal",
                             ha=ha, va=va, **kw)

    def _legende(self, eintraege, y, zeichnen=True):
        """Einträge: (Beschriftung, Farbe, Art) mit Art linie, punkt, ring, raute oder flaeche.
        Gibt die Unterkante zurück; ohne zeichnen wird nur gemessen."""
        x, k = self.RAND, _skala
        for beschriftung, farbe, art in eintraege:
            b = self._breite(beschriftung, 14)
            if x + 30 * k + b > self.breite - self.RAND:
                x, y = self.RAND, y + 24 * k
            if zeichnen:
                self._zeichen(x, y, farbe, art)
                self.text(x + 30 * k, y + 9 * k, beschriftung, 14)
            x += 58 * k + b
        return y + 20 * k

    def _zeichen(self, x, y, farbe, art):
        k = _skala
        fy = 1 - (y + 9 * k) / self.hoehe
        if art in ("linie", "duenn"):
            self.fig.add_artist(Line2D([x / self.breite, (x + 22 * k) / self.breite], [fy, fy],
                                       color=farbe, lw=pt(3 if art == "linie" else 1.3),
                                       transform=self.fig.transFigure))
        elif art == "flaeche":
            self.fig.add_artist(Rectangle((x / self.breite, 1 - (y + 16 * k) / self.hoehe),
                                          16 * k / self.breite, 14 * k / self.hoehe, color=farbe,
                                          transform=self.fig.transFigure))
        else:
            self.fig.add_artist(Line2D(
                [(x + 11 * k) / self.breite], [fy], marker="D" if art == "raute" else "o", ls="",
                ms=pt(9.5 if art == "raute" else 11),
                mfc="white" if art == "ring" else farbe, mec=farbe, mew=pt(2),
                transform=self.fig.transFigure))

    # --- Zeichenflächen ----------------------------------------------------
    def achse(self, x, y, breite, hoehe):
        """Achsenfläche in Pixeln (Ursprung oben links)."""
        ax = self.fig.add_axes([x / self.breite, 1 - (y + hoehe) / self.hoehe,
                                breite / self.breite, hoehe / self.hoehe])
        for seite in ("top", "right", "left"):
            ax.spines[seite].set_visible(False)
        ax.spines["bottom"].set_linewidth(pt(1))
        ax.tick_params(length=0, labelsize=pt(13), pad=6)
        ax.set_facecolor("none")
        return ax

    def _pruefe_uebersetzung(self):
        """Jeder Text auf der Grafik muss aus englisch.toml stammen"""
        kopf = " ".join([*self.texte["hinweise"], *self.kopf, f"Source: {self.texte['quelle']}", ADRESSE])
        fehlt = {x.get_text() for x in self.fig.findobj(Text) if x.get_visible()}
        fehlt = [x for x in fehlt if any(c.isalpha() for c in x) and x not in _uebersetzt and x not in kopf]
        if fehlt := [*self.deutsch, *sorted(fehlt)]:
            raise SystemExit(f"{self.name}: in charts/englisch.toml fehlt:\n" + "\n".join(map(repr, fehlt)))

    def _stichworte(self, daten) -> list[str]:
        """für die Suche: Beschriftungen auf der Grafik und Texte aus den Daten, soweit übersetzt"""
        worte = {x.replace("\n", " ") for x in _uebersetzt - set(self.kopf)}
        if daten is not None:
            worte |= {en for spalte in daten for x in daten[spalte].unique()
                      if isinstance(x, str) and (en := _worte.finde(x))}
        return sorted(x for x in worte if len(x) <= 45 and not any(c.isdigit() for c in x))

    def speichern(self, daten: pd.DataFrame | None = None):
        if SPRACHE != "de":
            if not _worte:  # nur auf Deutsch
                return plt.close(self.fig)
            self._pruefe_uebersetzung()
            self.texte |= uebersetzung.website(self.name) | {"stichworte": self._stichworte(daten)}
        ZIEL.mkdir(parents=True, exist_ok=True)
        _wiederholt(lambda: self.fig.savefig(ZIEL / f"{self.name}.png", dpi=200))
        _wiederholt(lambda: self.fig.savefig(ZIEL / f"{self.name}.svg", metadata={"Date": None}))
        plt.close(self.fig)
        if daten is not None:
            (ZIEL / "data").mkdir(exist_ok=True)
            daten.to_csv(ZIEL / "data" / f"{self.name}.csv", index=False)
        # Anteile der Bildhöhe zwischen Untertitel und Fußzeilen, für das Vorschaubild der Website
        self.texte["ausschnitt"] = [round(self.nach_kopf / self.hoehe, 4), round((self.unten + 14) / self.hoehe, 4)]
        (ZIEL / "meta").mkdir(exist_ok=True)
        (ZIEL / "meta" / f"{self.name}.json").write_text(
            json.dumps(self.texte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"  {self.name}")


def _wiederholt(schreiben, versuche=6):
    """Unter Windows (auch über WSL) sind Dateien manchmal kurz gesperrt, etwa
    durch Bildbetrachter oder Virenscanner; dann erneut versuchen."""
    for versuch in range(1, versuche + 1):
        try:
            return schreiben()
        except OSError:
            if versuch == versuche:
                raise
            time.sleep(versuch)


def gitter(ax, achse="y"):
    ax.grid(axis=achse, color=GITTER, lw=pt(1))
    ax.set_axisbelow(True)


def endbeschriftung(ax, eintraege, abstand_px=34, px=13):
    """Beschriftet Linienenden rechts neben der Achse, ohne Überlappung.

    eintraege: Liste (x, y, Text, Farbe)
    """
    fig = ax.figure
    fig.canvas.draw()
    punkte = [(ax.transData.transform((x, y))[1], x, y, t, f) for x, y, t, f in eintraege]
    punkte.sort()
    abstand_px *= _skala
    lagen = []
    for p in punkte:
        lagen.append(max(p[0], lagen[-1] + abstand_px) if lagen else p[0])
    oben = ax.transAxes.transform((0, 1.02))[1]
    for i in range(len(lagen) - 1, -1, -1):
        grenze = oben if i == len(lagen) - 1 else lagen[i + 1] - abstand_px
        lagen[i] = min(lagen[i], grenze)
    rechts = ax.transAxes.transform((1, 0))[0]
    inv = ax.transAxes.inverted()
    for lage, (_, x, y, text, farbe) in zip(lagen, punkte):
        ax.plot([x], [y], "o", ms=pt(8), color=farbe, mec="white", mew=pt(1.5),
                zorder=5, clip_on=False)
        ziel = inv.transform((rechts + 14, lage))
        schrift = inv.transform((rechts + 19, lage))
        quelle = inv.transform(ax.transData.transform((x, y)) + (5, 0))
        knick = inv.transform((rechts + 6, lage))
        ax.plot(*zip(quelle, knick, ziel), transform=ax.transAxes, color=farbe, lw=pt(1),
                clip_on=False)
        ax.text(schrift[0], schrift[1], text, transform=ax.transAxes, va="center", ha="left",
                fontsize=pt(px), color=TEXT, linespacing=1.15, clip_on=False)
