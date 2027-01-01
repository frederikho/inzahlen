# Datenquellen und Weitergaberechte

Automatisch erzeugt aus `data/lizenzen.toml` – Änderungen dort vornehmen, nicht hier.

Hier steht, welche Daten wir öffentlich anbieten und warum. Es ist unsere Einschätzung, keine Rechtsberatung. „Ungeklärt“ behandeln wir wie „nein“. Die Daten bleiben unter den Bedingungen ihrer Anbieter.

## Überblick

| Quelle | Originaldateien anbieten | Auszüge anbieten | Lizenz | geprüft |
|---|---|---|---|---|
| [Bundeskriminalamt: Polizeiliche Kriminalstatistik: Tabellen zu Tatverdächtigen, Opfern, Belastungszahlen und Bevölkerung](#bka_pks) | ja | ja | Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0) | 2026-11-28 |
| [Bundeskriminalamt: Lagebild Geschlechtsspezifisch gegen Frauen gerichtete Straftaten 2025 (PDF); Zahlen von Hand übertragen](#bka_lagebild) | ja | ja | Nachdruck und Vervielfältigung mit Quellenangabe | 2026-11-28 |
| [Statistisches Bundesamt (Destatis): Ausländerzentralregister und Bevölkerungsfortschreibung (statistische Berichte)](#destatis) | ja | ja | Weiterverbreitung mit Quellenangabe gestattet | 2026-11-28 |
| [Statistisches Bundesamt (Destatis): Strafverfolgungsstatistik: rechtskräftig Verurteilte nach Staatsangehörigkeit und Straftat (statistische Berichte)](#destatis_strafverfolgung) | ja | ja | Weiterverbreitung mit Quellenangabe gestattet | 2026-12-29 |
| [Statistik der Bundesagentur für Arbeit: Beschäftigte, Entgelte und Arbeitslose nach Staatsangehörigkeit](#arbeitsagentur) | **ungeklärt** | ja | Eigene Nutzungsbedingungen im Impressumsblatt jeder Datei; zwei Fassungen | 2026-11-28 |
| [Pew Research Center, über Our World in Data: Muslim- und Christenanteil je Staat](#pew_religion) | **nein** | **ungeklärt** | Nutzungsbedingungen von Pew | 2026-11-28 |
| [U.S. Census Bureau: American Community Survey, Mikrodaten 2020–2024; veröffentlicht wird nur eine verdichtete Tabelle](#us_census) | **ungeklärt** | ja | kein Lizenztext belegt | 2026-11-28 |
| [dieses Projekt: Länderliste mit Staatsangehörigkeitsschlüsseln, ISO-Codes und Ländergruppen](#eigene) | eigene Daten | eigene Daten | CC BY 4.0 (eigene Zusammenstellung) | 2026-11-28 |
| [Kriminologisches Forschungsinstitut Niedersachsen (KFN): Forschungsberichte 107, 144 und 171 (PDF); einzelne Anzeigequoten von Hand übertragen](#kfn_anzeige) | **nein** | ja | alle Rechte vorbehalten (Berichte 144 und 171); Bericht 107 ohne gefundenen Rechtehinweis | 2026-12-07 |
| [Pfeiffer, Baier, Kliem (Gutachten im Auftrag des Bundesfamilienministeriums): Zur Entwicklung der Gewalt in Deutschland, Januar 2018 (PDF); einzelne Anzeigequoten von Hand übertragen](#gutachten_gewalt_2018) | **nein** | ja | keine Erlaubnis gefunden; Impressum des Ministeriums verlangt schriftliche Zustimmung | 2026-12-07 |
| [Mansel und Albrecht (Nomos; bezogen über JSTOR): Die Ethnie des Täters als ein Prädiktor für das Anzeigeverhalten, Soziale Welt 54, 2003 (PDF); einzelne Werte von Hand übertragen](#mansel_albrecht_2003) | **nein** | ja | urheberrechtlich geschützt; Nutzung über JSTOR zu deren Bedingungen | 2026-12-07 |
| [Schwind u. a. (Luchterhand; Reihe Polizei + Forschung des Bundeskriminalamts): Kriminalitätsphänomene im Langzeitvergleich am Beispiel einer deutschen Großstadt, 2001 (PDF); eine Übersicht von Hand übertragen](#schwind_2001) | **nein** | ja | alle Rechte vorbehalten | 2026-12-07 |
| [Kaiserliches Statistisches Amt und Statistisches Reichsamt: Statistische Jahrbücher für das Deutsche Reich 1903 (S. 206 f.), 1908 (S. 258 f.), 1914 (S. 2, 332 f.), 1934 (S. 42 f.), 1936 (S. 52 f., 56 f.), 1937 (S. 54 f.), 1938 (S. 58 f.), 1939/40 (S. 625) und 1941/42 (S. 84 f., 88 f.), Statistik des Deutschen Reichs Band 451 (Scans der Universitätsbibliothek Mannheim); Zahlen von Hand übertragen](#reichsstatistik) | **ungeklärt** | ja | Schutzfrist abgelaufen (amtliche Werke ohne genannten Urheber, erschienen spätestens 1942) | 2026-12-30 |
| [Statistisches Bundesamt (Destatis): Fachserie 10 Reihe 3, Strafverfolgung, Jahresbände 2007 bis 2021 (PDF)](#destatis_strafverfolgung_baende) | ja | ja | Weiterverbreitung mit Quellenangabe gestattet | 2026-12-30 |
| [Deutscher Bundestag: Antworten der Bundesregierung auf Kleine Anfragen, Drucksachen 21/5881 und 21/6365: Belastungszahlen 2025 je Staatsbürgerschaft, nur Tatverdächtige mit Wohnsitz in Deutschland](#bundestag_drucksachen) | ja | ja | amtliches Werk, kein Urheberrechtsschutz (§ 5 UrhG); Quellenangabe nötig | 2027-01-01 |

## Datentabellen

Tabellen, die nicht im Repository liegen, erzeugt `src/analysis/erheben.py` aus den Quellen.

| Datei | Weitergabe | im Repository | Quellen |
|---|---|---|---|
| `data/original/PKS_2025_2024_2023.xlsx` | ja | ja | [bka_pks](#bka_pks), [destatis](#destatis) |
| `data/processed/PKS_2025_2024_2023_bereinigt.xlsx` | ja | ja | [bka_pks](#bka_pks), [destatis](#destatis) |
| `data/processed/anzeigefaktoren.csv` | ja | ja | [kfn_anzeige](#kfn_anzeige), [gutachten_gewalt_2018](#gutachten_gewalt_2018), [mansel_albrecht_2003](#mansel_albrecht_2003), [schwind_2001](#schwind_2001) |
| `data/processed/anzeigequoten.csv` | ja | ja | [kfn_anzeige](#kfn_anzeige), [gutachten_gewalt_2018](#gutachten_gewalt_2018), [mansel_albrecht_2003](#mansel_albrecht_2003), [schwind_2001](#schwind_2001) |
| `data/processed/arbeitsmarkt.csv` | ja | ja | [arbeitsagentur](#arbeitsagentur) |
| `data/processed/bevoelkerung_alter.csv` | ja | ja | [destatis](#destatis) |
| `data/processed/bevoelkerung_merkmale.csv` | ja | ja | [destatis](#destatis) |
| `data/processed/bevoelkerung_zeitreihe.csv` | ja | ja | [destatis](#destatis) |
| `data/processed/kaiserreich_auslaender.csv` | ja | ja | [reichsstatistik](#reichsstatistik) |
| `data/processed/kaiserreich_straftaten.csv` | ja | ja | [reichsstatistik](#reichsstatistik) |
| `data/processed/laender.csv` | eigene Daten | ja | [eigene](#eigene) |
| `data/processed/muslimanteil.csv` | **ungeklärt** | nein | [pew_religion](#pew_religion) (**ungeklärt**) |
| `data/processed/opfer_lagebild.csv` | ja | ja | [bka_lagebild](#bka_lagebild) |
| `data/processed/opfer_nationalitaet.csv` | ja | ja | [bka_pks](#bka_pks) |
| `data/processed/opferanteile.csv` | ja | ja | [kfn_anzeige](#kfn_anzeige), [gutachten_gewalt_2018](#gutachten_gewalt_2018) |
| `data/processed/pks_zeitreihe.csv` | ja | ja | [bka_pks](#bka_pks) |
| `data/processed/straftaten_seit_2007.csv` | ja | ja | [destatis](#destatis), [destatis_strafverfolgung](#destatis_strafverfolgung), [destatis_strafverfolgung_baende](#destatis_strafverfolgung_baende) |
| `data/processed/tatverdaechtige_nationalitaet.csv` | ja | ja | [bka_pks](#bka_pks) |
| `data/processed/tvbz.csv` | ja | ja | [bka_pks](#bka_pks) |
| `data/processed/tvbz_bevoelkerung.csv` | ja | ja | [bka_pks](#bka_pks) |
| `data/processed/tvbz_staaten.csv` | ja | ja | [bundestag_drucksachen](#bundestag_drucksachen) |
| `data/processed/usa_acs_geschlecht.csv` | ja | ja | [us_census](#us_census) |
| `data/processed/usa_acs_zellen.csv` | ja | ja | [us_census](#us_census) |
| `data/processed/verurteilte.csv` | ja | ja | [bka_pks](#bka_pks), [destatis_strafverfolgung](#destatis_strafverfolgung) |

## Originaldateien, die wir anbieten dürfen

46 von 84 protokollierten Dateien (228 MB). Adressen und Prüfsummen aller Dateien stehen in `data/processed/quellen.csv`.

- `bka_bevoelkerung_deutsch.xlsx`
- `bka_bevoelkerung_nichtdeutsch.xlsx`
- `bka_lagebild_frauen_2025.pdf`
- `bka_t61_2025.xlsx`
- `bka_t62_2023.xlsx`
- `bka_t62_2024.xlsx`
- `bka_t62_2025.xlsx`
- `bka_t911_2023.xlsx`
- `bka_t911_2024.xlsx`
- `bka_t911_2025.xlsx`
- `bka_tvbz_deutsch_insgesamt.xlsx`
- `bka_tvbz_deutsch_maennlich.xlsx`
- `bka_tvbz_deutsch_weiblich.xlsx`
- `bka_tvbz_nichtdeutsch_insgesamt.xlsx`
- `bka_tvbz_nichtdeutsch_maennlich.xlsx`
- `bka_tvbz_nichtdeutsch_weiblich.xlsx`
- `bka_zeitreihe_tv_deutsch.xlsx`
- `bka_zeitreihe_tv_insgesamt.xlsx`
- `bka_zeitreihe_tv_nichtdeutsch.xlsx`
- `bundestag_21_5881.pdf`
- `bundestag_21_6365.pdf`
- `destatis_azr_2023.xlsx`
- `destatis_azr_2024.xlsx`
- `destatis_azr_2025.xlsx`
- `destatis_fortschreibung_2023.xlsx`
- `destatis_fortschreibung_2024.xlsx`
- `destatis_fortschreibung_2025.xlsx`
- `strafverfolgung_band_2007.pdf`
- `strafverfolgung_band_2008.pdf`
- `strafverfolgung_band_2009.pdf`
- `strafverfolgung_band_2010.pdf`
- `strafverfolgung_band_2011.pdf`
- `strafverfolgung_band_2012.pdf`
- `strafverfolgung_band_2013.pdf`
- `strafverfolgung_band_2014.pdf`
- `strafverfolgung_band_2015.pdf`
- `strafverfolgung_band_2016.pdf`
- `strafverfolgung_band_2017.pdf`
- `strafverfolgung_band_2018.pdf`
- `strafverfolgung_band_2019.pdf`
- `strafverfolgung_band_2020.pdf`
- `strafverfolgung_band_2021.pdf`
- `strafverfolgung_destatis_2022.xlsx`
- `strafverfolgung_destatis_2023.xlsx`
- `strafverfolgung_destatis_2024.xlsx`
- `strafverfolgung_destatis_2025.xlsx`

## Quellen im Einzelnen

<a id="bka_pks"></a>
### Bundeskriminalamt: Polizeiliche Kriminalstatistik: Tabellen zu Tatverdächtigen, Opfern, Belastungszahlen und Bevölkerung

- **Originaldateien:** ja
- **Auszüge:** ja
- **Lizenz:** Datenlizenz Deutschland – Namensnennung – Version 2.0 (dl-de/by-2-0)
- **Warum:** Der Nutzungshinweis zu den PKS-Tabellen nennt diese Lizenz. Sie erlaubt Weitergabe und Bearbeitung, auch gewerblich. Das allgemeine Impressum des BKA ist strenger (Kopien nur privat); wir halten den speziellen Hinweis zur PKS für maßgeblich.
- **Namensnennung:** PKS Bundeskriminalamt, Berichtsjahr, Version (steht im Tabellenkopf); dl-de/by-2-0, https://www.govdata.de/dl-de/by-2-0; Verweis auf den Datensatz
- **Bedingungen:**
  - Änderungen und eigene Berechnungen kennzeichnen
- **Offen:**
  - Den Nutzungshinweis haben wir auf der Seite zum Jahrgang 2025 gelesen, nicht an jeder einzelnen Tabelle.
  - Für die Originaldatei ist nicht dokumentiert, wer sie zusammengestellt hat; geprüft sind nur ihre Werte gegen BKA und Destatis.
- **Belege:**
  - https://www.bka.de/DE/AktuelleInformationen/StatistikenLagebilder/PolizeilicheKriminalstatistik/PKS2025/pksTabellen_Interpretationshilfen/pksTabellen_Interpretationshilfen_node.html: „Die Nutzung der Daten (vollständig oder auszugsweise) ist nur mit Quellenangabe (PKS Bundeskriminalamt, Angabe des Berichtsjahres, Angabe der Version) zulässig. Es gilt die Datenlizenz Deutschland - Namensnennung - Version 2.0“
  - https://www.govdata.de/dl-de/by-2-0
  - https://www.bka.de/DE/Service/Impressum/impressum_node.html (strengerer allgemeiner Hinweis)
- **Geprüft am:** 2026-11-28

<a id="bka_lagebild"></a>
### Bundeskriminalamt: Lagebild Geschlechtsspezifisch gegen Frauen gerichtete Straftaten 2025 (PDF); Zahlen von Hand übertragen

- **Originaldateien:** ja
- **Auszüge:** ja
- **Lizenz:** Nachdruck und Vervielfältigung mit Quellenangabe
- **Warum:** Das Impressum im PDF erlaubt die Vervielfältigung, auch auszugsweise, mit Quellenangabe.
- **Namensnennung:** Bundeskriminalamt (Lagebild Geschlechtsspezifisch gegen Frauen gerichtete Straftaten 2025, Seite X)
- **Bedingungen:**
  - nicht verkaufen (die Publikation ist laut Impressum nicht zum Verkauf bestimmt)
- **Belege:**
  - Impressum der Datei bka_lagebild_frauen_2025.pdf: „Nachdruck und sonstige Vervielfältigung, auch auszugsweise, nur mit Quellenangabe des Bundeskriminalamtes“
- **Geprüft am:** 2026-11-28

<a id="destatis"></a>
### Statistisches Bundesamt (Destatis): Ausländerzentralregister und Bevölkerungsfortschreibung (statistische Berichte)

- **Originaldateien:** ja
- **Auszüge:** ja
- **Lizenz:** Weiterverbreitung mit Quellenangabe gestattet
- **Warum:** Impressum der Dateien und Copyright-Seite erlauben Vervielfältigung und Verbreitung, auch gewerblich.
- **Namensnennung:** Statistisches Bundesamt (Destatis), Titel des Berichts, Jahr
- **Bedingungen:**
  - Änderungen, Kürzungen und eigene Berechnungen kennzeichnen
- **Belege:**
  - https://www.destatis.de/DE/Service/Impressum/copyright-allgemein.html: „Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellennachweis gestattet.“
  - https://www.destatis.de/DE/Service/Impressum/copyright-allgemein.html: „Die Weiterverwendung ist sowohl für nicht gewerbliche als auch gewerbliche Zwecke erlaubt.“
- **Geprüft am:** 2026-11-28

<a id="destatis_strafverfolgung"></a>
### Statistisches Bundesamt (Destatis): Strafverfolgungsstatistik: rechtskräftig Verurteilte nach Staatsangehörigkeit und Straftat (statistische Berichte)

- **Originaldateien:** ja
- **Auszüge:** ja
- **Lizenz:** Weiterverbreitung mit Quellenangabe gestattet
- **Warum:** Impressum der Dateien und Copyright-Seite erlauben Vervielfältigung und Verbreitung, auch auszugsweise und gewerblich.
- **Namensnennung:** Statistisches Bundesamt (Destatis), Titel des Berichts, Jahr
- **Bedingungen:**
  - Änderungen, Kürzungen und eigene Berechnungen kennzeichnen
- **Belege:**
  - Impressumsblatt in strafverfolgung_destatis_2024.xlsx und _2025.xlsx: „Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellenangabe gestattet.“
  - https://www.destatis.de/DE/Service/Impressum/copyright-allgemein.html: „Die Weiterverwendung ist sowohl für nicht gewerbliche als auch gewerbliche Zwecke erlaubt.“
- **Geprüft am:** 2026-12-29

<a id="arbeitsagentur"></a>
### Statistik der Bundesagentur für Arbeit: Beschäftigte, Entgelte und Arbeitslose nach Staatsangehörigkeit

- **Originaldateien:** **ungeklärt**
- **Auszüge:** ja
- **Lizenz:** Eigene Nutzungsbedingungen im Impressumsblatt jeder Datei; zwei Fassungen
- **Warum:** Weitergabe mit Quellenangabe ist erlaubt, auch auszugsweise; eigene Berechnungen sind erlaubt. Ungeklärt ist, ob wir die Dateien selbst anbieten dürfen: Die ältere Fassung verlangt bei Zugänglichmachung im Internet die Form einer Verlinkung.
- **Namensnennung:** Statistik der Bundesagentur für Arbeit, mit Link auf https://statistik.arbeitsagentur.de
- **Bedingungen:**
  - Inhalte nicht verändern oder verfälschen; eigene Berechnungen kennzeichnen
  - ältere Fassung: gewerbliche Nutzung bedarf der Genehmigung (ausgenommen Presse, Rundfunk, Fernsehen, wissenschaftliche Publikationen); eine eigene Lizenz darf diese Daten nicht dafür freigeben
- **Offen:**
  - Bei der Bundesagentur nachfragen, ob die Dateien archiviert werden dürfen.
- **Belege:**
  - Impressumsblatt in ba_arbeitslose_202312/202412/202512.xlsx und ba_beschaeftigte_202312.xlsx: „Im Falle einer Zugänglichmachung im Internet soll dies in Form einer Verlinkung auf die Homepage der Statistik der Bundesagentur für Arbeit erfolgen.“
  - Impressumsblatt in ba_beschaeftigte_202412/202512.xlsx: „Daten und Tabellen dürfen uneingeschränkt verwendet werden. Informationen dürfen (auch auszugsweise) gespeichert und mit Quellenangabe weitergegeben, vervielfältigt und verbreitet werden.“
- **Geprüft am:** 2026-11-28

<a id="pew_religion"></a>
### Pew Research Center, über Our World in Data: Muslim- und Christenanteil je Staat

- **Originaldateien:** **nein**
- **Auszüge:** **ungeklärt**
- **Lizenz:** Nutzungsbedingungen von Pew
- **Warum:** Pew untersagt, Inhalte ganz oder in wesentlichen Teilen ohne schriftliche Erlaubnis zu spiegeln oder neu zu veröffentlichen. Ob unser Auszug (zwei Religionen, alle Staaten) darunter fällt, ist offen.
- **Namensnennung:** Pew Research Center (2025), Global Religious Composition Estimates for 2010 and 2020, bearbeitet von Our World in Data
- **Pflichthinweis:** „Pew Research Center bears no responsibility for the analyses or interpretations of the data presented here. The opinions expressed herein, including any implications for policy, are those of the author and not of Pew Research Center.“
- **Bedingungen:**
  - Haftungsausschluss beifügen (Feld pflichthinweis)
- **Offen:**
  - Bei Pew nach Erlaubnis für den Auszug fragen oder ihn nicht mitveröffentlichen; Grafiken damit erscheinen nur als Bild (entschieden am 29.12.2026).
- **Belege:**
  - https://www.pewresearch.org/about/terms-and-conditions/: „Under no circumstances may the Content be reproduced in principal part, mirrored, catalogued“
  - https://www.pewresearch.org/dataset/dataset-of-global-religious-composition-estimates-for-2010-and-2020/
- **Geprüft am:** 2026-11-28

<a id="us_census"></a>
### U.S. Census Bureau: American Community Survey, Mikrodaten 2020–2024; veröffentlicht wird nur eine verdichtete Tabelle

- **Originaldateien:** **ungeklärt**
- **Auszüge:** ja
- **Lizenz:** kein Lizenztext belegt
- **Warum:** Die Zitierregeln sehen eigene Berechnungen mit den Daten ausdrücklich vor und verlangen die Nennung als Quelle. Für das Weiterverbreiten der Originaldatei haben wir keinen Text gefunden. Sie ist außerdem mit 2,1 GiB zu groß für einen GitHub-Release (unter 2 GiB je Datei) und beim Census abrufbar.
- **Namensnennung:** U.S. Census Bureau, American Community Survey 5-Year Public Use Microdata Sample 2020–2024
- **Bedingungen:**
  - keine Personen oder Haushalte identifizieren
  - eigene Auswertung als solche kennzeichnen
- **Belege:**
  - https://www.census.gov/about/policies/citation.html: „should cite the Census Bureau as the source of the original data only“
  - https://www.census.gov/data/developers/about/terms-of-service.html (Bedingungen der API; Verbot der Identifizierung)
  - https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases (Größengrenze)
- **Geprüft am:** 2026-11-28

<a id="eigene"></a>
### dieses Projekt: Länderliste mit Staatsangehörigkeitsschlüsseln, ISO-Codes und Ländergruppen

- **Originaldateien:** eigene Daten
- **Auszüge:** eigene Daten
- **Lizenz:** CC BY 4.0 (eigene Zusammenstellung)
- **Warum:** Eigene Zusammenstellung einzelner Zuordnungen (amtlicher Schlüssel, ISO-Codes, Gruppen nach Bundesagentur für Arbeit).
- **Namensnennung:** inzahlen.org, https://creativecommons.org/licenses/by/4.0/
- **Geprüft am:** 2026-11-28

<a id="kfn_anzeige"></a>
### Kriminologisches Forschungsinstitut Niedersachsen (KFN): Forschungsberichte 107, 144 und 171 (PDF); einzelne Anzeigequoten von Hand übertragen

- **Originaldateien:** **nein**
- **Auszüge:** ja
- **Lizenz:** alle Rechte vorbehalten (Berichte 144 und 171); Bericht 107 ohne gefundenen Rechtehinweis
- **Warum:** Übertragen werden nur einzelne Zahlenwerte mit Fundstelle, keine Texte, Grafiken oder ganzen Tabellen. Einzelne Zahlen sind nach unserer Einschätzung keine persönliche geistige Schöpfung (§ 2 Abs. 2 UrhG) und kein wesentlicher Teil einer Datenbank (§ 87b UrhG); Entscheidung des Projekts vom 07.12.2026, keine Rechtsberatung. Für die Dokumente selbst gilt: Die Berichte 144 und 171 verbieten Nachdruck und die Aufnahme in Online-Dienste ohne Zustimmung. Im Bericht 107 und im Impressum der Website steht keine Erlaubnis zur Weitergabe.
- **Namensnennung:** Autorinnen und Autoren, Jahr, KFN-Forschungsbericht Nummer, Seite
- **Offen:**
  - Die Einschätzung zu Einzelwerten ist nicht anwaltlich geprüft; §§ 60a–60c und § 63 UrhG sowie Vertragsbedingungen der Bezugsquelle sind nicht abschließend bewertet.
- **Belege:**
  - https://www.gesetze-im-internet.de/urhg/__2.html: „Werke im Sinne dieses Gesetzes sind nur persönliche geistige Schöpfungen.“
  - https://www.gesetze-im-internet.de/urhg/__87b.html: „die Datenbank insgesamt oder einen nach Art oder Umfang wesentlichen Teil der Datenbank“
  - Rückseite des Titels in kfn_fb144.pdf und kfn_fb171.pdf: „Alle Rechte vorbehalten. Nachdruck, fotomechanische Wiedergabe, Aufnahme in Online-Dienste und Internet sowie Vervielfältigung auf Datenträgern wie CD-ROM etc. nur nach schriftlicher Zustimmung des Rechteinhabers.“
  - https://kfn.de/impressum/ (Fußzeile; kein Abschnitt zu Nutzungsrechten): „© Kriminologisches Forschungsinstitut Niedersachsen e. V.“
- **Geprüft am:** 2026-12-07

<a id="gutachten_gewalt_2018"></a>
### Pfeiffer, Baier, Kliem (Gutachten im Auftrag des Bundesfamilienministeriums): Zur Entwicklung der Gewalt in Deutschland, Januar 2018 (PDF); einzelne Anzeigequoten von Hand übertragen

- **Originaldateien:** **nein**
- **Auszüge:** ja
- **Lizenz:** keine Erlaubnis gefunden; Impressum des Ministeriums verlangt schriftliche Zustimmung
- **Warum:** Übertragen werden nur einzelne Zahlenwerte mit Fundstelle, keine Texte, Grafiken oder ganzen Tabellen. Einzelne Zahlen sind nach unserer Einschätzung keine persönliche geistige Schöpfung (§ 2 Abs. 2 UrhG) und kein wesentlicher Teil einer Datenbank (§ 87b UrhG); Entscheidung des Projekts vom 07.12.2026, keine Rechtsberatung. Für die Dokumente selbst gilt: Im Gutachten haben wir keinen Rechtehinweis gefunden. Das Impressum der Website, die es anbietet, erlaubt die Verwertung von Texten und Grafiken nur mit schriftlicher Zustimmung.
- **Namensnennung:** Pfeiffer/Baier/Kliem 2018, Zur Entwicklung der Gewalt in Deutschland, Seite
- **Offen:**
  - Ob die Rechte beim Ministerium, bei den Autoren oder ihrer Hochschule liegen, ist nicht geklärt.
  - Die Einschätzung zu Einzelwerten ist nicht anwaltlich geprüft; §§ 60a–60c und § 63 UrhG sowie Vertragsbedingungen der Bezugsquelle sind nicht abschließend bewertet.
- **Belege:**
  - https://www.gesetze-im-internet.de/urhg/__2.html: „Werke im Sinne dieses Gesetzes sind nur persönliche geistige Schöpfungen.“
  - https://www.gesetze-im-internet.de/urhg/__87b.html: „die Datenbank insgesamt oder einen nach Art oder Umfang wesentlichen Teil der Datenbank“
  - https://www.bmbfsfj.bund.de/bmbfsfj/impressum-99480, Abschnitt Urheberrecht: „Eine Vervielfältigung, Bearbeitung, Verbreitung oder Verwertung von Grafiken, Bildern, Tondokumenten, Videosequenzen und Texten ist ohne schriftliche Zustimmung des Bundesfamilienministeriums nicht gestattet.“
- **Geprüft am:** 2026-12-07

<a id="mansel_albrecht_2003"></a>
### Mansel und Albrecht (Nomos; bezogen über JSTOR): Die Ethnie des Täters als ein Prädiktor für das Anzeigeverhalten, Soziale Welt 54, 2003 (PDF); einzelne Werte von Hand übertragen

- **Originaldateien:** **nein**
- **Auszüge:** ja
- **Lizenz:** urheberrechtlich geschützt; Nutzung über JSTOR zu deren Bedingungen
- **Warum:** Übertragen werden nur einzelne Zahlenwerte mit Fundstelle, keine Texte, Grafiken oder ganzen Tabellen. Einzelne Zahlen sind nach unserer Einschätzung keine persönliche geistige Schöpfung (§ 2 Abs. 2 UrhG) und kein wesentlicher Teil einer Datenbank (§ 87b UrhG); Entscheidung des Projekts vom 07.12.2026, keine Rechtsberatung. Für die Dokumente selbst gilt: Die JSTOR-Bedingungen erlauben Forschung ohne gewerblichen Zweck und das Verlinken, aber nicht, Inhalte auf offenen Websites anzubieten. Die Datei wird nicht weitergegeben.
- **Namensnennung:** Mansel, J. / Albrecht, G. (2003), Soziale Welt 54, S. 339–372, https://www.jstor.org/stable/40878419
- **Offen:**
  - Rechtebedingungen des Verlags nicht gelesen.
  - Die Einschätzung zu Einzelwerten ist nicht anwaltlich geprüft; §§ 60a–60c und § 63 UrhG sowie Vertragsbedingungen der Bezugsquelle sind nicht abschließend bewertet.
- **Belege:**
  - https://www.gesetze-im-internet.de/urhg/__2.html: „Werke im Sinne dieses Gesetzes sind nur persönliche geistige Schöpfungen.“
  - https://www.gesetze-im-internet.de/urhg/__87b.html: „die Datenbank insgesamt oder einen nach Art oder Umfang wesentlichen Teil der Datenbank“
  - https://about.jstor.org/terms/, Abschnitt 3 What can I do with Content?: „You may use Content for research activities, including downloading or printing Content in reasonable amounts for non-commercial, scholarly purposes“
  - https://about.jstor.org/terms/, verbotene Nutzungen: „by incorporating Content items into open websites or databases“
- **Geprüft am:** 2026-12-07

<a id="schwind_2001"></a>
### Schwind u. a. (Luchterhand; Reihe Polizei + Forschung des Bundeskriminalamts): Kriminalitätsphänomene im Langzeitvergleich am Beispiel einer deutschen Großstadt, 2001 (PDF); eine Übersicht von Hand übertragen

- **Originaldateien:** **nein**
- **Auszüge:** ja
- **Lizenz:** alle Rechte vorbehalten
- **Warum:** Übertragen werden nur einzelne Zahlenwerte mit Fundstelle, keine Texte, Grafiken oder ganzen Tabellen. Einzelne Zahlen sind nach unserer Einschätzung keine persönliche geistige Schöpfung (§ 2 Abs. 2 UrhG) und kein wesentlicher Teil einer Datenbank (§ 87b UrhG); Entscheidung des Projekts vom 07.12.2026, keine Rechtsberatung. Für die Dokumente selbst gilt: Der Rechtehinweis im Buch untersagt jede Verwertung außerhalb der Grenzen des Urheberrechtsgesetzes ohne Zustimmung des Verlags.
- **Namensnennung:** Schwind, H.-D. u. a. (2001), Übersicht und Seite, Luchterhand
- **Offen:**
  - Die Einschätzung zu Einzelwerten ist nicht anwaltlich geprüft; §§ 60a–60c und § 63 UrhG sowie Vertragsbedingungen der Bezugsquelle sind nicht abschließend bewertet.
- **Belege:**
  - https://www.gesetze-im-internet.de/urhg/__2.html: „Werke im Sinne dieses Gesetzes sind nur persönliche geistige Schöpfungen.“
  - https://www.gesetze-im-internet.de/urhg/__87b.html: „die Datenbank insgesamt oder einen nach Art oder Umfang wesentlichen Teil der Datenbank“
  - Impressum des Buchs (schwind_2001.pdf): „Jede Verwertung außerhalb der engen Grenzen des Urheberrechtsgesetzes ist ohne Zustimmung des Verlages unzulässig und strafbar.“
- **Geprüft am:** 2026-12-07

<a id="reichsstatistik"></a>
### Kaiserliches Statistisches Amt und Statistisches Reichsamt: Statistische Jahrbücher für das Deutsche Reich 1903 (S. 206 f.), 1908 (S. 258 f.), 1914 (S. 2, 332 f.), 1934 (S. 42 f.), 1936 (S. 52 f., 56 f.), 1937 (S. 54 f.), 1938 (S. 58 f.), 1939/40 (S. 625) und 1941/42 (S. 84 f., 88 f.), Statistik des Deutschen Reichs Band 451 (Scans der Universitätsbibliothek Mannheim); Zahlen von Hand übertragen

- **Originaldateien:** **ungeklärt**
- **Auszüge:** ja
- **Lizenz:** Schutzfrist abgelaufen (amtliche Werke ohne genannten Urheber, erschienen spätestens 1942)
- **Warum:** Bei Werken ohne genannten Urheber endet der Schutz 70 Jahre nach der Veröffentlichung. Übernommen sind nur einzelne Zahlen. Die Scans selbst geben wir nicht weiter: Das Impressum der Bibliothek erlaubt nur den privaten Gebrauch, ob das auch für gemeinfreie Scans gilt, ist offen.
- **Namensnennung:** Statistische Jahrbücher für das Deutsche Reich 1903 bis 1941/42; Statistik des Deutschen Reichs, Band 451
- **Offen:**
  - Ob in den Bänden doch einzelne Bearbeiter als Urheber genannt sind, ist nicht geprüft.
- **Belege:**
  - https://www.gesetze-im-internet.de/urhg/__66.html: „Bei anonymen und pseudonymen Werken erlischt das Urheberrecht siebzig Jahre nach der Veröffentlichung.“
  - https://www.bib.uni-mannheim.de/impressum/: „Die Seiten dürfen ausschließlich zum privaten Gebrauch vervielfältigt werden.“
- **Geprüft am:** 2026-12-30

<a id="destatis_strafverfolgung_baende"></a>
### Statistisches Bundesamt (Destatis): Fachserie 10 Reihe 3, Strafverfolgung, Jahresbände 2007 bis 2021 (PDF)

- **Originaldateien:** ja
- **Auszüge:** ja
- **Lizenz:** Weiterverbreitung mit Quellenangabe gestattet
- **Warum:** Das Impressum jedes der 15 Bände erlaubt Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellenangabe.
- **Namensnennung:** Statistisches Bundesamt (Destatis), Fachserie 10 Reihe 3, Strafverfolgung, Jahr
- **Bedingungen:**
  - Änderungen, Kürzungen und eigene Berechnungen kennzeichnen
- **Belege:**
  - Impressum in strafverfolgung_band_2007.pdf bis _2021.pdf: „Vervielfältigung und Verbreitung, auch auszugsweise, mit Quellenangabe gestattet.“
- **Geprüft am:** 2026-12-30

<a id="bundestag_drucksachen"></a>
### Deutscher Bundestag: Antworten der Bundesregierung auf Kleine Anfragen, Drucksachen 21/5881 und 21/6365: Belastungszahlen 2025 je Staatsbürgerschaft, nur Tatverdächtige mit Wohnsitz in Deutschland

- **Originaldateien:** ja
- **Auszüge:** ja
- **Lizenz:** amtliches Werk, kein Urheberrechtsschutz (§ 5 UrhG); Quellenangabe nötig
- **Warum:** Das Impressum des Bundestags nennt Drucksachen amtliche Werke ohne Urheberrechtsschutz. Es gelten das Änderungsverbot und das Gebot der Quellenangabe. Die Dateien liegen unverändert vor; übernommen sind Zahlen, eigene Berechnungen sind gekennzeichnet.
- **Namensnennung:** Bundesregierung, Bundestagsdrucksache mit Nummer
- **Bedingungen:**
  - Quelle angeben
  - Änderungen und eigene Berechnungen kennzeichnen
- **Belege:**
  - https://www.bundestag.de/impressum: „Drucksachen und Plenarprotokolle genießen als amtliche Werke keinen urheberrechtlichen Schutz (§ 5 Absatz 2 in Verbindung mit Absatz 1 des Urheberrechtsgesetzes [UrhG]). Sie unterliegen jedoch dem Änderungsverbot gemäß § 62 Absatz 1 bis 3 UrhG und dem Gebot der Quellenangabe gemäß § 63 Absatz 1 und 2 UrhG.“
- **Geprüft am:** 2027-01-01
