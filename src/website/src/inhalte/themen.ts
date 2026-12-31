// Rubriken, ihre Bereiche und Themen. Eine neue Rubrik (etwa Wirtschaft) ist ein
// weiterer Eintrag; Grafiken stehen in grafiken.toml mit den Themenkennungen.
import type { Sprache } from "../i18n";

type JeSprache<T> = Record<Sprache, T>;

interface Beschriftung {
  titel: string;
  text: string;
  /** abweichender Titel und Beschreibung für Suchmaschinen */
  suchtitel?: string;
  suchtext?: string;
}

export interface Thema {
  id: string;
  texte: JeSprache<Beschriftung>;
}

export interface Bereich {
  id: string;
  adresse: JeSprache<string>;
  texte: JeSprache<Beschriftung>;
  themen: Thema[];
}

export interface Rubrik {
  id: string;
  adresse: JeSprache<string>;
  texte: JeSprache<Beschriftung>;
  /** Farbe der Rubrik: dunkel auf Weiß, hell auf Nachtblau. Nie für Daten. */
  farbe: { dunkel: string; hell: string };
  bereiche: Bereich[];
}

export const rubriken: Rubrik[] = [
  {
    id: "migration",
    adresse: { de: "migration", en: "migration" },
    texte: {
      de: {
        titel: "Migration",
        text: "Daten zu Migration in Deutschland, mit Maß, Nenner, Jahr und Quelle.",
      },
      en: {
        titel: "Migration",
        text: "Data on migration in Germany, with measure, denominator, year and source.",
      },
    },
    farbe: { dunkel: "#127054", hell: "#3cc79b" },
    bereiche: [
      {
        id: "kriminalitaet",
        adresse: { de: "kriminalitaet", en: "crime" },
        texte: {
          de: {
            titel: "Kriminalität",
            suchtitel: "Ausländerkriminalität in Deutschland: Zahlen und Grafiken",
            suchtext:
              "Kriminalität von Deutschen und Ausländern nach der Polizeilichen Kriminalstatistik: Grafiken mit Daten und Quellen. Meist Tatverdächtige, nicht Verurteilte.",
            text: "Was die Polizeiliche Kriminalstatistik über Deutsche und Ausländer zeigt – und was nicht. Gezählt werden meist Tatverdächtige, nicht Verurteilte.",
          },
          en: {
            titel: "Crime",
            text: "What German police crime statistics show about Germans and foreigners – and what they do not. Most charts count suspects, not convictions.",
          },
        },
        themen: [
          {
            id: "entwicklung",
            texte: {
              de: { titel: "Entwicklung seit 1993", text: "Zahlen, Raten und Indizes im Zeitverlauf." },
              en: { titel: "Trends since 1993", text: "Counts, rates and indices over time." },
            },
          },
          {
            id: "anteile",
            texte: {
              de: {
                titel: "Anteile an den Tatverdächtigen",
                text: "Welchen Teil der Tatverdächtigen die einzelnen Gruppen ausmachen.",
              },
              en: { titel: "Shares of all suspects", text: "What part of all suspects each group makes up." },
            },
          },
          {
            id: "einordnung",
            texte: {
              de: {
                titel: "Alter, Geschlecht, Einkommen",
                text: "Wie sich die Abstände ändern, wenn man Merkmale der Gruppen berücksichtigt.",
              },
              en: {
                titel: "Age, sex, income",
                text: "How the gaps change when characteristics of the groups are taken into account.",
              },
            },
          },
          {
            id: "staatsangehoerigkeiten",
            texte: {
              de: {
                titel: "Staatsbürgerschaften im Vergleich",
                text: "Kriminalitätsraten ausgewählter Staatsbürgerschaften, auch im Vergleich mit den USA.",
              },
              en: { titel: "Citizenships compared", text: "Crime rates by citizenship, including a comparison with the USA." },
            },
          },
          {
            id: "dunkelfeld",
            texte: {
              de: {
                titel: "Dunkelfeld",
                text: "Was Befragungen darüber sagen, welche Taten der Polizei bekannt werden.",
              },
              en: { titel: "Unreported crime", text: "What surveys say about which offences come to police attention." },
            },
          },
          {
            id: "opfer",
            texte: {
              de: { titel: "Opfer", text: "Wer als Opfer von Straftaten erfasst wird." },
              en: { titel: "Victims", text: "Who is recorded as a victim of crime." },
            },
          },
          {
            id: "geschichte",
            texte: {
              de: { titel: "Geschichte", text: "Kriminalität in früheren Jahrhunderten." },
              en: { titel: "History", text: "Crime in earlier centuries." },
            },
          },
        ],
      },
      {
        // Bereiche ohne sichtbare Grafik erscheinen nicht (belegteBereiche in lib/grafiken.ts)
        id: "einwanderung",
        adresse: { de: "einwanderung", en: "immigration" },
        texte: {
          de: {
            titel: "Einwanderung",
            text: "Wer nach Deutschland gekommen ist, wann und woher, und wie einzelne Gruppen heute leben und denken.",
          },
          en: {
            titel: "Immigration",
            text: "Who came to Germany, when and from where, and how individual groups live and think today.",
          },
        },
        themen: [
        ],
      },
    ],
  },
];

export function findeThema(themaId: string): { rubrik: Rubrik; bereich: Bereich; thema: Thema } {
  for (const rubrik of rubriken) {
    for (const bereich of rubrik.bereiche) {
      const thema = bereich.themen.find((t) => t.id === themaId);
      if (thema) return { rubrik, bereich, thema };
    }
  }
  throw new Error(`Unbekanntes Thema in grafiken.toml: ${themaId}`);
}
