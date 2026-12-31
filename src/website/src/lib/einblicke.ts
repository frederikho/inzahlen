// Einblicke: eine Grafik mit kurzer Einordnung, je Sprache als Markdown in
// src/inhalte/einblicke/<id>/<sprache>.md
import type { Sprache } from "../i18n";
import { grafikenIn, type Grafik } from "./grafiken";
import { STRENG, VORSCHAU } from "./umgebung";

interface Kopfdaten {
  titel: string;
  beschreibung: string;
  adresse: string;
  /** Slug aus grafiken.toml */
  grafik: string;
  stand: string;
  /** Entwürfe erscheinen nur in der Ansicht „alles“ und kommen nicht in den Export */
  entwurf: boolean;
}
interface Markdown {
  frontmatter: Kopfdaten;
  compiledContent: () => Promise<string>;
}
export interface Einblick extends Omit<Kopfdaten, "grafik"> {
  id: string;
  grafik: Grafik;
  html: () => Promise<string>;
}

const dateien = import.meta.glob<Markdown>("../inhalte/einblicke/*/*.md", { eager: true });

/** die Einblicke, die in dieser Sprache gezeigt werden, neueste zuerst */
export function einblickeIn(sprache: Sprache): Einblick[] {
  const grafiken = grafikenIn(sprache);
  return Object.entries(dateien)
    .flatMap(([pfad, inhalt]): Einblick[] => {
      const [id, datei] = pfad.split("/").slice(-2) as [string, string];
      const kopf = inhalt.frontmatter;
      if (datei !== `${sprache}.md` || (kopf.entwurf !== false && !VORSCHAU)) return [];
      const grafik = grafiken.find((g) => g.slug === kopf.grafik);
      if (!grafik) {
        const meldung = `Einblick ${id}: Grafik ${kopf.grafik} fehlt oder ist nicht veröffentlicht`;
        if (STRENG) throw new Error(meldung);
        console.warn(meldung);
        return [];
      }
      const html = async () => {
        const text = await inhalt.compiledContent();
        // Links auf andere Grafiken müssen in dieser Ansicht ein Ziel haben
        for (const [, slug] of text.matchAll(/href="\/(?:[a-z]{2}\/)?(?:grafiken|charts)\/([^/"]+)\/"/g)) {
          if (!grafiken.some((g) => g.slug === slug)) {
            const meldung = `Einblick ${id} verweist auf die fehlende Grafik ${slug}`;
            if (STRENG) throw new Error(meldung);
            console.warn(meldung);
          }
        }
        return text;
      };
      return [{ ...kopf, entwurf: kopf.entwurf !== false, id, grafik, html }];
    })
    .sort((a, b) => b.stand.localeCompare(a.stand) || a.id.localeCompare(b.id));
}

export function findeEinblick(sprache: Sprache, id: string): Einblick {
  const einblick = einblickeIn(sprache).find((e) => e.id === id);
  if (!einblick) throw new Error(`Kein Einblick ${id} in ${sprache}`);
  return einblick;
}
