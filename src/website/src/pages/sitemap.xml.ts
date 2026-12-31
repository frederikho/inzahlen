import type { APIRoute } from "astro";

import { sprachen } from "../i18n";
import { grafikenIn } from "../lib/grafiken";
import { adresse, routenIn } from "../lib/routen";
import { sitemapXml } from "../lib/seo";
import { textseite } from "../lib/texte";

export const GET: APIRoute = ({ site }) => {
  const eintraege = sprachen.flatMap((sprache) => {
    // nur Grafikseiten haben ein verlässliches Änderungsdatum
    const stand = new Map(grafikenIn(sprache).map((g) => [g.slug, g.geaendert ?? g.veroeffentlicht ?? undefined]));
    return routenIn(sprache)
      .filter((r) => r.art !== "design" && r.art !== "newsletterSchritt" && !(r.art === "text" && r.seite === "impressum") && !(r.art === "text" && textseite(sprache, r.seite)?.frontmatter.platzhalter))
      .map((r) => ({
        adresse: new URL(adresse(sprache, r), site).href,
        geaendert: r.art === "grafik" ? stand.get(r.slug)?.slice(0, 10) : undefined,
      }));
  });
  return new Response(sitemapXml(eintraege), { headers: { "Content-Type": "application/xml" } });
};
