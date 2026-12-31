// Gibt die Dateien der Grafiken unverändert aus.
import { readFileSync } from "node:fs";
import path from "node:path";
import type { APIRoute } from "astro";

import { sprachen } from "../../../i18n";
import { alleGrafiken } from "../../../lib/grafiken";

const TYPEN: Record<string, string> = {
  ".png": "image/png",
  ".svg": "image/svg+xml",
  ".webp": "image/webp",
  ".csv": "text/csv; charset=utf-8",
};

export function getStaticPaths() {
  return alleGrafiken().flatMap((g) => {
    // jede Datei einmal, auch wenn mehrere Sprachen sie teilen (etwa die CSV)
    const namen = new Set(sprachen.flatMap((s) => Object.values(g.dateien[s] ?? {}) as string[]));
    return [...namen].map((datei) => ({
      params: { slug: g.slug, datei },
      props: { pfad: path.join(g.ordner, datei) },
    }));
  });
}

export const GET: APIRoute = ({ props }) => {
  const pfad = props.pfad as string;
  return new Response(new Uint8Array(readFileSync(pfad)), {
    headers: { "Content-Type": TYPEN[path.extname(pfad)] ?? "application/octet-stream" },
  });
};
