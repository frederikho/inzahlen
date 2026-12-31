// Liste der veröffentlichten Grafiken für den Suchassistenten (/katalog.json).
// Gehört nach src/website/src/pages/ und entsteht bei jedem Build neu.
import type { APIRoute } from "astro";

import { FEEDBACK, GRAFIK_LIZENZ } from "../einstellungen.mjs";
import { sprachen, texte, type Sprache } from "../i18n";
import { findeThema } from "../inhalte/themen";
import { grafikenIn, stichworte } from "../lib/grafiken";
import { adresse, type Route } from "../lib/routen";
import { textseite, TEXTSEITEN, type Textseite } from "../lib/texte";

// Was der Suchassistent über die Website weiß
const SEITE: Record<Sprache, string> = {
  de: [
    "„Deutschland in Zahlen“ bereitet Daten aus Statistiken und Studien als Grafiken auf, " +
      "derzeit zu Kriminalität und Migration. Weitere Themen sollen folgen; welche, steht noch nicht fest.",
    "Bei jeder Grafik stehen Quellen und Hinweise zum Verständnis; wo die Anbieter es erlauben, gibt es die " +
      "gezeigten Zahlen als CSV-Datei.",
    "Die Polizeiliche Kriminalstatistik zählt Tatverdächtige, nicht Verurteilte.",
    ...(GRAFIK_LIZENZ
      ? [
          `Lizenz: Die Grafiken stehen, falls nicht anders angegeben, unter ${GRAFIK_LIZENZ.name}. Man darf sie teilen, ` +
            "drucken und bearbeiten, auch in Medien und im Unterricht, wenn man inzahlen.org als Quelle nennt und " +
            "Änderungen kennzeichnet. Für die zugrunde liegenden Daten gelten die Bedingungen der Anbieter; sie " +
            "stehen bei jeder Grafik.",
        ]
      : []),
    ...(FEEDBACK
      ? ["Über das Feedbackformular kann man sich neue Auswertungen und Grafiken wünschen, Fehler melden und Fragen stellen."]
      : []),
    "Das Projekt ist eine private, nicht-kommerzielle Initiative ohne Geldgeber und Auftraggeber. Alle Inhalte sind frei verfügbar, der Programmcode ist öffentlich. Wer verantwortlich ist, steht im Impressum.",
  ].join("\n"),
  en: [
    "“Germany in figures” presents data from statistics and studies as charts, currently on crime and migration. " +
      "More topics are to follow; which ones has not been decided yet.",
    "Each chart comes with sources and notes on how to read it; where the providers allow it, the figures shown are " +
      "available as a CSV file.",
    "Police crime statistics count suspects, not convictions.",
    ...(GRAFIK_LIZENZ
      ? [
          `Licence: unless stated otherwise, the charts are licensed under ${GRAFIK_LIZENZ.name}. They may be shared, ` +
            "printed and adapted, including in media and teaching, if infigures.org is credited and changes are " +
            "indicated. The underlying data are subject to the providers' terms, stated with each chart.",
        ]
      : []),
    ...(FEEDBACK
      ? ["The feedback form can be used to suggest new analyses and charts, report errors and ask questions."]
      : []),
    "The project is a private, non-commercial initiative without funders or clients. All content is freely available and the code is public. The legal notice names the person responsible.",
  ].join("\n"),
};

/** Seiten, auf die der Assistent verlinken darf */
function seiten(sprache: Sprache): { id: string; titel: string; route: Route }[] {
  const t = texte(sprache);
  const text = (seite: Textseite) =>
    textseite(sprache, seite) ? [{ id: `seite-${seite}`, titel: t.nav[seite], route: { art: "text", seite } as Route }] : [];
  return [
    { id: "seite-grafiken", titel: t.nav.grafiken, route: { art: "grafiken" } },
    ...(FEEDBACK ? [{ id: "seite-feedback", titel: t.feedback.titel, route: { art: "feedback" } as Route }] : []),
    ...TEXTSEITEN.flatMap(text),
  ];
}

export const GET: APIRoute = ({ site }) => {
  const katalog = Object.fromEntries(
    sprachen.map((sprache) => [
      sprache,
      {
        seite: SEITE[sprache],
        seiten: seiten(sprache).map(({ id, titel, route }) => ({
          id,
          titel,
          url: new URL(adresse(sprache, route), site).href,
        })),
        grafiken: grafikenIn(sprache).map((g) => ({
          id: g.slug,
          titel: g.texte[sprache]!.titel,
          beschreibung: g.texte[sprache]!.untertitel,
          thema: findeThema(g.thema).thema.texte[sprache].titel,
          stichworte: stichworte(g, sprache),
          url: new URL(adresse(sprache, { art: "grafik", slug: g.slug }), site).href,
        })),
      },
    ]),
  );
  return new Response(JSON.stringify(katalog), { headers: { "Content-Type": "application/json" } });
};
