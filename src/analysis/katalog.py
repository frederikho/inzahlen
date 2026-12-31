"""Stellt alle Grafiken mit ihren methodischen Hinweisen zusammen.

    python src/analysis/katalog.py

Die Hinweise stehen in output/notes/, eine Datei je Grafik mit demselben Namen,
übergreifende in
output/notes/allgemein.md. Sie werden von Hand gepflegt. Ergebnis:
output/charts/KATALOG.md. Der Aufruf endet mit Fehler, wenn zu einer Grafik die
Hinweise fehlen oder Hinweise zu keiner Grafik gehören.
"""
import sys

from pfade import NOTES, OUTPUT

CHARTS = OUTPUT / "charts"
ALLGEMEIN = "allgemein"


def baue() -> list:
    if not NOTES.exists():
        print("output/notes fehlt (nicht im Repository): kein Katalog")
        return []
    grafiken = sorted(p.stem for p in CHARTS.glob("*.png"))
    notizen = {p.stem for p in NOTES.glob("*.md")} - {ALLGEMEIN}
    teile = ["# Grafik-Katalog",
             "Automatisch erzeugt aus `output/notes/` – Änderungen dort vornehmen, nicht hier.",
             "## Allgemeine Hinweise", (NOTES / f"{ALLGEMEIN}.md").read_text(encoding="utf-8").strip()]
    for name in grafiken:
        teile += [f"## {name}", f"![{name}]({name}.png)"]
        if (CHARTS / "data" / f"{name}.csv").exists():
            teile.append(f"[Daten](data/{name}.csv)")
        notiz = NOTES / f"{name}.md"
        teile.append(notiz.read_text(encoding="utf-8").strip() if notiz.exists()
                     else "**Hinweise fehlen.**")
    CHARTS.mkdir(parents=True, exist_ok=True)
    (CHARTS / "KATALOG.md").write_text("\n\n".join(teile) + "\n", encoding="utf-8")
    probleme = [f"ohne Hinweise: {n}" for n in grafiken if n not in notizen]
    probleme += [f"Hinweise ohne Grafik: {n}" for n in sorted(notizen - set(grafiken))]
    print(f"-> output/charts/KATALOG.md: {len(grafiken)} Grafiken")
    return probleme


if __name__ == "__main__":
    if probleme := baue():
        sys.exit("\n".join(probleme))
