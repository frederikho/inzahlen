// Welche Artikel sichtbar sind, und die Daten, die sie lesen.
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";

import type { Sprache } from "../i18n";
import { ARTIKEL, type Artikel } from "../inhalte/artikel";
import { leseCsv } from "./format";
import { aktuellerStand, dateienVon, FREI, grafikenIn, PROJEKT, type Grafik } from "./grafiken";
import { VORSCHAU } from "./umgebung";

const TABELLEN = path.join(PROJEKT, "data", "processed");

/** Was einem Artikel zum Erscheinen fehlt */
function hindernisse(sprache: Sprache, artikel: Artikel): string[] {
  const grafiken = grafikenIn(sprache);
  const fehlt: string[] = [];
  for (const slug of artikel.grafiken) {
    const grafik = grafiken.find((g) => g.slug === slug);
    if (!grafik) fehlt.push(`Grafik ${slug} fehlt`);
    else if (!artikel.entwurf && grafik.entwurf) fehlt.push(`Grafik ${slug} ist nicht veröffentlicht`);
  }
  const register = aktuellerStand();
  for (const tabelle of artikel.tabellen) {
    if (!existsSync(path.join(TABELLEN, tabelle.datei))) {
      fehlt.push(`data/processed/${tabelle.datei} fehlt (erzeugt src/analysis/erheben.py)`);
    }
    const offen = tabelle.quellen.filter((id) => !FREI.includes(register.get(id) ?? ""));
    if (!artikel.entwurf && offen.length) {
      fehlt.push(`Weitergabe laut Register nicht frei: ${offen.join(", ")}`);
    }
  }
  return fehlt;
}

const gemeldet = new Set<string>();

/** die Artikel, die in dieser Sprache gezeigt werden */
export function artikelIn(sprache: Sprache): Artikel[] {
  return ARTIKEL.filter((artikel) => {
    if (!artikel.texte[sprache] || (artikel.entwurf && !VORSCHAU)) return false;
    const fehlt = hindernisse(sprache, artikel);
    if (!fehlt.length) return true;
    // Ein freigegebener Artikel darf nicht stillschweigend verschwinden
    if (!artikel.entwurf) throw new Error(`Artikel ${artikel.id}: ${fehlt.join("; ")}`);
    if (!gemeldet.has(artikel.id)) console.warn(`Artikelentwurf ${artikel.id} ausgelassen: ${fehlt.join("; ")}`);
    gemeldet.add(artikel.id);
    return false;
  });
}

export function findeArtikel(sprache: Sprache, id: string) {
  const artikel = artikelIn(sprache).find((a) => a.id === id);
  if (!artikel) throw new Error(`Kein Artikel ${id} in ${sprache}`);
  return { ...artikel, ...artikel.texte[sprache]! };
}

type Zeile = Record<string, string>;

function zeilen(datei: string): Zeile[] {
  const [kopf = [], ...rest] = leseCsv(readFileSync(datei, "utf-8"));
  return rest.map((z) => Object.fromEntries(kopf.map((name, i) => [name, z[i] ?? ""])));
}

/** Zeilen einer Tabelle aus data/processed */
export const tabelle = (datei: string) => zeilen(path.join(TABELLEN, datei));

/** die gezeigten Zahlen einer Grafik samt ihren Angaben */
export function grafikdaten(sprache: Sprache, slug: string): { grafik: Grafik; zeilen: Zeile[] } {
  const grafik = grafikenIn(sprache).find((g) => g.slug === slug);
  if (!grafik) throw new Error(`Grafik ${slug} fehlt`);
  const { csv } = dateienVon(grafik, sprache);
  if (!csv) throw new Error(`Grafik ${slug} erscheint nur als Bild; ihre Daten sind nicht frei`);
  return { grafik, zeilen: zeilen(path.join(grafik.ordner, csv)) };
}
