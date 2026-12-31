// Alle Seiten und ihre Adressen je Sprache, an einer Stelle.
import { BEIDE_DOMAINS, DOMAINS, FEEDBACK } from "../einstellungen.mjs";
import { alleSprachen, hauptsprache, sprachen, standardSprache, texte, type Sprache } from "../i18n";
import { ARTIKEL } from "../inhalte/artikel";
import { rubriken } from "../inhalte/themen";
import { artikelIn } from "./artikel";
import { einblickeIn } from "./einblicke";
import { belegteBereiche, grafikenIn } from "./grafiken";
import { NEWSLETTER } from "./newsletter";
import { textseite, TEXTSEITEN, type Textseite } from "./texte";
import { VORSCHAU } from "./umgebung";

export type Route =
  | { art: "start" }
  | { art: "rubrik"; id: string }
  | { art: "bereich"; rubrik: string; id: string }
  | { art: "grafiken" }
  | { art: "grafik"; slug: string }
  | { art: "einblicke" }
  | { art: "einblick"; id: string }
  | { art: "artikelliste" }
  | { art: "artikel"; id: string }
  | { art: "quellen" }
  | { art: "text"; seite: Textseite }
  | { art: "design" }
  | { art: "redaktion" }
  | { art: "entscheidungen" }
  | { art: "feedback" }
  | { art: "newsletter" }
  | { art: "newsletterSchritt"; schritt: "danke" | "bestaetigt" };

/** Pfad auf dieser Website; für eine Sprache, die nur auf der anderen Domain liegt, die volle Adresse */
export function adresse(sprache: Sprache, route: Route): string {
  const a = texte(sprache).adressen;
  const hier = sprachen.includes(sprache);
  const teile: string[] = !hier || sprache === standardSprache ? [] : [sprache];
  switch (route.art) {
    case "start":
      break;
    case "rubrik":
      teile.push(rubriken.find((r) => r.id === route.id)!.adresse[sprache]);
      break;
    case "bereich": {
      const rubrik = rubriken.find((r) => r.id === route.rubrik)!;
      teile.push(rubrik.adresse[sprache], rubrik.bereiche.find((b) => b.id === route.id)!.adresse[sprache]);
      break;
    }
    case "grafiken":
      teile.push(a.grafiken);
      break;
    case "grafik":
      teile.push(a.grafiken, grafikenIn(sprache).find((g) => g.slug === route.slug)?.texte[sprache]?.adresse ?? route.slug);
      break;
    case "einblicke":
      teile.push(a.einblicke);
      break;
    case "einblick":
      teile.push(a.einblicke, einblickeIn(sprache).find((e) => e.id === route.id)!.adresse);
      break;
    case "artikelliste":
      teile.push(a.artikel);
      break;
    case "artikel":
      teile.push(a.artikel, ARTIKEL.find((x) => x.id === route.id)!.texte[sprache]!.adresse);
      break;
    case "quellen":
      teile.push(a.quellen);
      break;
    case "text":
      teile.push(a[route.seite]);
      break;
    case "redaktion":
      teile.push("redaktion");
      break;
    case "entscheidungen":
      teile.push("redaktion", "entscheidungen");
      break;
    case "design":
      teile.push(a.design);
      break;
    case "feedback":
      teile.push(a.feedback);
      break;
    case "newsletter":
      teile.push(a.newsletter);
      break;
    case "newsletterSchritt":
      teile.push(a.newsletter, route.schritt === "danke" ? a.newsletterDanke : a.newsletterBestaetigt);
      break;
  }
  return (hier ? "" : DOMAINS[sprache]) + (teile.length ? `/${teile.join("/")}/` : "/");
}

export function routenIn(sprache: Sprache): Route[] {
  const belegt = belegteBereiche();
  return [
    { art: "start" },
    ...rubriken.map((r): Route => ({ art: "rubrik", id: r.id })),
    ...rubriken.flatMap((r) => r.bereiche.filter((b) => belegt.has(b.id)).map((b): Route => ({ art: "bereich", rubrik: r.id, id: b.id }))),
    { art: "grafiken" },
    ...grafikenIn(sprache).map((g): Route => ({ art: "grafik", slug: g.slug })),
    ...(einblickeIn(sprache).length ? [{ art: "einblicke" } as Route] : []),
    ...einblickeIn(sprache).map((e): Route => ({ art: "einblick", id: e.id })),
    ...(artikelIn(sprache).length ? [{ art: "artikelliste" } as Route] : []),
    ...artikelIn(sprache).map((a): Route => ({ art: "artikel", id: a.id })),
    ...TEXTSEITEN.filter((s) => textseite(sprache, s)).map((seite): Route => ({ art: "text", seite })),
    // Adminbereich: nur in der lokalen Ansicht „alles“, nie online
    ...(VORSCHAU ? ([{ art: "quellen" }, { art: "design" }] satisfies Route[]) : []),
    ...(VORSCHAU && sprache === standardSprache ? ([{ art: "redaktion" }, { art: "entscheidungen" }] satisfies Route[]) : []),
    ...(FEEDBACK ? [{ art: "feedback" } as Route] : []),
    ...(NEWSLETTER
      ? ([
          { art: "newsletter" },
          { art: "newsletterSchritt", schritt: "danke" },
          { art: "newsletterSchritt", schritt: "bestaetigt" },
        ] satisfies Route[])
      : []),
  ];
}

const gleich = (a: Route, b: Route) => JSON.stringify(a) === JSON.stringify(b);

/** Sprachen, in denen es dieselbe Seite gibt, mit ihren Adressen */
export function uebersetzungen(route: Route): { sprache: Sprache; adresse: string }[] {
  return (BEIDE_DOMAINS ? alleSprachen : sprachen)
    .filter((s) => routenIn(s).some((r) => gleich(r, route)))
    .map((sprache) => ({ sprache, adresse: adresse(sprache, route) }));
}

/** Textseite, notfalls in der Hauptsprache: Impressum und Datenschutz gibt es nur auf Deutsch */
export function textadresse(sprache: Sprache, seite: Textseite): { sprache: Sprache; adresse: string } {
  const s = textseite(sprache, seite) ? sprache : hauptsprache;
  return { sprache: s, adresse: adresse(s, { art: "text", seite }) };
}
