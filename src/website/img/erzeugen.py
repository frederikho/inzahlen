"""Erzeugt aus dem Bildzeichen die Rasterbilder in public/.

    python src/website/img/erzeugen.py

apple-touch-icon.png  Symbol auf dem Startbildschirm von Mobilgeräten
teilen.png            Vorschaubild beim Teilen für Seiten ohne eigene Grafik
teilen_en.png         dasselbe für die englische Seite
Die Schrift kommt aus den installierten Paketen (npm install).
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WEBSITE = Path(__file__).resolve().parents[1]
SCHRIFTEN = WEBSITE / "node_modules" / "@fontsource" / "ibm-plex-sans" / "files"
NACHT, SMARAGD, WEISS = (15, 37, 55), (60, 199, 155), (255, 255, 255)
# Mittelpunkt, Radius, Farbe, Deckung im Raster 32 × 32 (wie zeichen-kreise-b.svg)
KREISE = ((4.8, 27.2, 4.8, WEISS, 0.55), (11.5, 6.6, 6.6, WEISS, 0.85), (23.6, 18.5, 8.4, SMARAGD, 1.0))
FEIN = 4  # vergrößert zeichnen, dann verkleinern: glatte Kanten


def zeichen(bild, x, y, groesse, deckung=1.0):
    faktor = groesse / 32
    for cx, cy, r, farbe, d in KREISE:
        ebene = Image.new("RGBA", bild.size, (0, 0, 0, 0))
        mx, my, radius = x + cx * faktor, y + cy * faktor, r * faktor
        ImageDraw.Draw(ebene).ellipse((mx - radius, my - radius, mx + radius, my + radius),
                                      fill=(*farbe, round(255 * d * deckung)))
        bild.alpha_composite(ebene)


def schrift(gewicht, px):
    return ImageFont.truetype(SCHRIFTEN / f"ibm-plex-sans-latin-{gewicht}-normal.woff", px)


def symbol():
    n = 180 * FEIN
    bild = Image.new("RGBA", (n, n), (*NACHT, 255))
    zeichen(bild, n * 0.17, n * 0.17, n * 0.66)
    bild.convert("RGB").resize((180, 180), Image.LANCZOS).save(WEBSITE / "public" / "apple-touch-icon.png")


def teilen(datei, name, rest, satz):
    breite, hoehe = 1200 * FEIN, 630 * FEIN
    bild = Image.new("RGBA", (breite, hoehe), (*NACHT, 255))
    zeichen(bild, 760 * FEIN, 120 * FEIN, 520 * FEIN, 0.35)
    zeichen(bild, 90 * FEIN, 130 * FEIN, 110 * FEIN)
    stift = ImageDraw.Draw(bild)
    fett, normal = schrift(700, 76 * FEIN), schrift(400, 76 * FEIN)
    x, y = 90 * FEIN, 320 * FEIN
    stift.text((x, y), name + " ", font=fett, fill=WEISS)
    stift.text((x + stift.textlength(name + " ", font=fett), y), rest, font=normal,
               fill=(210, 220, 228))
    stift.text((x, 440 * FEIN), satz, font=schrift(400, 36 * FEIN),
               fill=(185, 200, 213))
    bild.convert("RGB").resize((1200, 630), Image.LANCZOS).save(WEBSITE / "public" / datei, optimize=True)


if __name__ == "__main__":
    symbol()
    teilen("teilen.png", "Deutschland", "in Zahlen", "Statistiken in verständlichen Grafiken")
    teilen("teilen_en.png", "Germany", "in figures", "Statistics in clear charts")
    print("-> public/apple-touch-icon.png, public/teilen.png, public/teilen_en.png")
