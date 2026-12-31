// Angaben für Suchmaschinen: strukturierte Daten (schema.org) und Sitemap.

export interface GrafikAngaben {
  name: string;
  beschreibung: string;
  sprache: string;
  seite: string;
  bild: string;
  /** fehlt, wenn die Grafik nur als Bild erscheint */
  csv?: string;
  herausgeber: string;
  /** Quellenzeile der Grafik */
  quelle: string;
  quellenLinks: string[];
  pfad: { name: string; adresse: string }[];
  /** Adresse der Lizenz unserer Grafiken; ohne Entscheidung keine Angabe */
  lizenz?: string;
}

export function strukturierteDaten(a: GrafikAngaben) {
  const herausgeber = { "@type": "Organization", name: a.herausgeber, url: new URL("/", a.seite).href };
  const lizenz = a.lizenz ? { license: a.lizenz } : {};
  return {
    "@context": "https://schema.org",
    "@graph": [
      ...(a.csv
        ? [
            {
              "@type": "Dataset",
              name: a.name,
              description: a.beschreibung,
              url: a.seite,
              inLanguage: a.sprache,
              creator: herausgeber,
              isAccessibleForFree: true,
              isBasedOn: a.quellenLinks,
              distribution: { "@type": "DataDownload", encodingFormat: "text/csv", contentUrl: a.csv },
              ...lizenz,
            },
          ]
        : []),
      {
        "@type": "ImageObject",
        contentUrl: a.bild,
        name: a.name,
        description: a.beschreibung,
        creator: herausgeber,
        creditText: `${a.herausgeber}; ${a.quelle}`,
        ...lizenz,
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: a.pfad.map((p, i) => ({ "@type": "ListItem", position: i + 1, name: p.name, item: p.adresse })),
      },
    ],
  };
}

export const jsonLd = (daten: unknown) => JSON.stringify(daten).replace(/</g, "\\u003c");

export function sitemapXml(eintraege: { adresse: string; geaendert?: string }[]): string {
  return [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...eintraege.map(
      (e) => `  <url><loc>${e.adresse}</loc>${e.geaendert ? `<lastmod>${e.geaendert}</lastmod>` : ""}</url>`,
    ),
    "</urlset>",
    "",
  ].join("\n");
}
