// Längere Seitentexte als Markdown in src/inhalte/<sprache>/<seite>.md
import { standardSprache, type Sprache } from "../i18n";
import { setzeAnbieterEin } from "./anbieter";
import { STRENG } from "./umgebung";

export const TEXTSEITEN = ["ueber", "impressum", "datenschutz"] as const;
export type Textseite = (typeof TEXTSEITEN)[number];

interface Markdown {
  frontmatter: { titel: string; beschreibung: string; platzhalter?: boolean };
  compiledContent: () => Promise<string>;
}

/** Seitentext als HTML, mit den Angaben zur verantwortlichen Person */
export async function textHtml(inhalt: Markdown, sprache: Sprache): Promise<string> {
  // Notizen in <!-- … --> sind für uns, nicht für die Website
  const html = (await inhalt.compiledContent()).replace(/<!--[\s\S]*?-->/g, "")
    // Links stehen im Text wie in der Ansicht „alles“ (/en/…); auf der eigenen Domain entfällt die Vorsilbe
    .replaceAll(`href="/${sprache}/`, sprache === standardSprache ? 'href="/' : `href="/${sprache}/`);
  return setzeAnbieterEin(html, process.env.ANBIETER, STRENG);
}

const dateien = import.meta.glob<Markdown>("../inhalte/*/*.md", { eager: true });

export function textseite(sprache: Sprache, seite: Textseite): Markdown | undefined {
  const inhalt = dateien[`../inhalte/${sprache}/${seite}.md`];
  if (STRENG && inhalt?.frontmatter.platzhalter) {
    throw new Error(`Seite noch unvollständig: src/inhalte/${sprache}/${seite}.md (platzhalter)`);
  }
  return inhalt;
}
