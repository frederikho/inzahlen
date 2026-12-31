# Deutschland in Zahlen

Code, Daten und Website zu [inzahlen.org](https://inzahlen.org): Grafiken auf
Grundlage von Statistiken und Studien. Dieses Repository enthält, was zu den
veröffentlichten Grafiken gehört. Damit lassen sie sich nachrechnen. Einzelne
Grafiken beruhen auf Daten, die wir nicht weitergeben dürfen; sie liegen hier nur
als Bild.

| Ordner | Inhalt |
|---|---|
| `src/website` | die Website; die veröffentlichten Grafiken mit ihren Daten liegen in `src/website/charts` |
| `src/analysis` | Aufbereitung der Daten, Berechnungen und Zeichnung der Grafiken |
| `data` | aufbereitete Tabellen und das Register der Lizenzen |

## Nachrechnen

Nötig sind Python 3.11 oder neuer und die Pakete aus `requirements.txt`.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python src/analysis/grafiken.py    # Grafiken nach output/charts, ihre Daten nach output/charts/data
.venv/bin/python src/analysis/erheben.py     # optional: Tabellen in data/processed aus den Quelldateien neu erstellen
```

`erheben.py` lädt die Quelldateien bei den Anbietern und vergleicht ihre
Prüfsummen mit `data/processed/quellen.csv`. „Abweichende Prüfsumme“ heißt, dass
ein Anbieter seine Datei geändert hat. Nach eigener Prüfung lässt sich die neue
Fassung mit `NEUE_FASSUNG=<Dateiname>` übernehmen; die Ergebnisse können dann von
unseren abweichen.

## Website

```sh
cd src/website && npm ci && npm run build    # Node 22.23.4 oder neuer; Ergebnis in dist/
```

## Lizenzen

- **Code:** siehe [LICENSE](LICENSE)
- **Grafiken und Texte:** wenn nicht anders angegeben
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.de), Namensnennung: inzahlen.org
- **Daten:** Bedingungen der Anbieter, siehe [DATENQUELLEN.md](DATENQUELLEN.md)

Fehler gefunden oder eine Auswertung gewünscht? Das
[Feedbackformular](https://inzahlen.org/feedback/) ist der schnellste Weg.
