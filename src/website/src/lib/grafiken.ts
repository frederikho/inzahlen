// Liest die Grafiken: veröffentlichte aus charts/, in der Vorschau auch Entwürfe
// aus ../../output/website. Hier wird nichts berechnet oder neu erzeugt.
import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { parse } from "smol-toml";

import { findeThema } from "../inhalte/themen";
import { leseCsv } from "./format";
import type { Sprache, Texte } from "../i18n";
import { STRENG, VORGEMERKT, VORSCHAU } from "./umgebung";
import { zerlege } from "./hinweis";
import { verwandte } from "./verwandt";

const WEBSITE = process.cwd(); // die npm-Befehle laufen in src/website
export const PROJEKT = path.resolve(WEBSITE, "../..");
const VEROEFFENTLICHT = path.join(WEBSITE, "charts");
const ENTWUERFE = path.join(PROJEKT, "output", "website");
export const FREI = ["ja", "entfaellt"];

export interface GrafikTexte {
  titel: string;
  untertitel: string;
  hinweise: string[];
  quelle: string;
  /** nur Übersetzungen, aus charts/englisch.toml; auf Deutsch stehen sie im Katalog */
  adresse?: string;
  seitentitel?: string;
  beschreibung?: string;
  stichworte?: string[];
}

export interface Quelle {
  id: string;
  anbieter: string;
  inhalt: string;
  lizenz: string;
  auszuege: string;
  bedingungen: string[];
  /** wo Leser die Originaldaten finden */
  datenseite?: string;
  /** vom Anbieter verlangter Satz, im Wortlaut */
  pflichthinweis?: string;
  links: string[];
}

/** Stand der Bearbeitung: Namen in i18n (vorschau), Farben in styles/basis.css (.stand-…) */
export type Stand = "veroeffentlicht" | "freigegeben" | "bearbeitung" | "entwurf" | "intern";
/** Die Redaktion wählt unter diesen; „veröffentlicht“ ergibt sich aus src/website/charts */
export const WAEHLBAR: Stand[] = ["freigegeben", "bearbeitung", "entwurf", "intern"];

export interface Dateien {
  png: string;
  /** fehlen bei Grafiken, die nur als Bild erscheinen */
  svg?: string;
  csv?: string;
  vorschau: string;
  teilen: string;
}

interface Meta {
  slug: string;
  stand: string;
  veroeffentlicht: string | null;
  geaendert?: string;
  /** Gründe, aus denen der veröffentlichte Stand ersetzt wurde, älteste zuerst */
  korrekturen?: { datum: string; grund: Partial<Record<Sprache, string>> }[];
  breite: number;
  hoehe: number;
  /** Maße des Vorschaubilds (ohne Titel und Fußzeilen) */
  vorschau: { breite: number; hoehe: number };
  /** Anfang und Ende des Diagramms ohne Titel und Fußzeilen, als Anteil der Höhe */
  ausschnitt: [number, number];
  /** abweichende Maße der Übersetzungen */
  masse: Partial<Record<Sprache, Pick<Meta, "breite" | "hoehe" | "vorschau" | "ausschnitt">>>;
  texte: Partial<Record<Sprache, GrafikTexte>>;
  quellen: Quelle[];
  dateien: Partial<Record<Sprache, Dateien>>;
  pruefsummen: Record<string, string>;
}

export interface Grafik extends Meta {
  entwurf: boolean;
  /** Stand der Bearbeitung; `stand` ist das Datum der Daten */
  status: Stand;
  ordner: string;
  /** Name der Grafikdatei, beginnt mit ihrer Nummer */
  name: string;
  thema: string;
  rubrik: string;
  bereich: string;
  start: number | null;
  /** nur im Artikel zeigen: Die Seite gibt es, sie steht aber in keiner Übersicht */
  nurImArtikel: boolean;
  /** von Hand gesetzte Verknüpfungen (Adressen anderer Grafiken) */
  verwandt: string[];
  /** zusätzliche Suchwörter aus grafiken.toml */
  suchworte: string[];
  /** Quellen, deren Daten wir nicht weitergeben dürfen: Die Grafik erscheint nur als Bild */
  ohneDaten: Quelle[];
  /** Titel und Beschreibung für Suchmaschinen aus grafiken.toml (deutsch) */
  seitentitel?: string;
  beschreibung?: string;
}

interface Eintrag {
  name: string;
  slug: string;
  thema: string;
  quellen: string[];
  status?: string;
  start?: number;
  nur_im_artikel?: boolean;
  stichworte?: string[];
  verwandt?: string[];
  seitentitel?: string;
  beschreibung?: string;
}

const toml = (datei: string) => parse(readFileSync(datei, "utf-8"));

/** Weitergabestatus der Auszüge je Quelle laut Lizenzregister */
export function aktuellerStand(): Map<string, string> {
  const register = toml(path.join(PROJEKT, "data", "lizenzen.toml")).quelle as unknown as {
    id: string;
    auszuege: string;
  }[];
  return new Map(register.map((q) => [q.id, q.auszuege]));
}

function pruefeStand(ordner: string, meta: Meta) {
  for (const [name, erwartet] of Object.entries(meta.pruefsummen)) {
    const ist = createHash("sha256").update(readFileSync(path.join(ordner, name))).digest("hex");
    if (ist !== erwartet) {
      throw new Error(`Veröffentlichte Datei wurde verändert: ${meta.slug}/${name}`);
    }
  }
}

function lade(): Grafik[] {
  const eintraege = toml(path.join(WEBSITE, "grafiken.toml")).grafik as unknown as Eintrag[];
  const register = aktuellerStand();

  const slugs = new Set(eintraege.map((e) => e.slug));
  const verwaist = existsSync(VEROEFFENTLICHT)
    ? readdirSync(VEROEFFENTLICHT, { withFileTypes: true }).filter((d) => d.isDirectory() && !slugs.has(d.name))
    : [];
  if (verwaist.length) {
    throw new Error(`Veröffentlicht, aber nicht in grafiken.toml: ${verwaist.map((d) => d.name).join(", ")}`);
  }

  for (const { slug, verwandt = [] } of eintraege) {
    const falsch = verwandt.filter((s) => s === slug || !slugs.has(s));
    if (falsch.length) throw new Error(`${slug}: „verwandt“ nennt ungültige Grafiken: ${falsch.join(", ")}`);
  }

  const grafiken: Grafik[] = [];
  for (const eintrag of eintraege) {
    const veroeffentlicht = path.join(VEROEFFENTLICHT, eintrag.slug);
    const eingefroren = existsSync(path.join(veroeffentlicht, "meta.json"));
    const status = (eintrag.status ?? "entwurf") as Stand;
    if (!WAEHLBAR.includes(status)) throw new Error(`${eintrag.slug}: unbekannter status „${status}“`);
    if (status === "intern" && eingefroren) throw new Error(`${eintrag.slug}: „intern“, aber veröffentlicht`);
    const alsVeroeffentlicht = VORGEMERKT && !eingefroren && status === "freigegeben";
    const ordner = !eingefroren ? path.join(ENTWUERFE, eintrag.slug) : veroeffentlicht;
    if (!eingefroren) {
      if (!VORSCHAU && !alsVeroeffentlicht) continue;
      if (!existsSync(path.join(ordner, "meta.json"))) {
        if (alsVeroeffentlicht) console.warn(`${eintrag.slug}: freigegeben, aber kein Entwurf (website.py entwurf)`);
        continue;
      }
    }
    const entwurf = !eingefroren && !alsVeroeffentlicht;

    const meta = JSON.parse(readFileSync(path.join(ordner, "meta.json"), "utf-8")) as Meta;
    for (const { slug } of Object.values(meta.texte).flatMap((x) => x.hinweise.flatMap(zerlege))) {
      // Im öffentlichen Katalog fehlen zurückgezogene Grafiken; der Verweis erscheint dort als Text (Hinweis.astro)
      if ((VORSCHAU || VORGEMERKT) && slug && !slugs.has(slug)) throw new Error(`${eintrag.slug}: Hinweis verweist auf unbekannte Grafik „${slug}“`);
    }
    const ohneDaten = meta.quellen.filter(
      (q) => !FREI.includes(q.auszuege) || !FREI.includes(register.get(q.id) ?? ""),
    );
    if (eingefroren) pruefeStand(ordner, meta);
    if (ohneDaten.length && Object.keys(meta.pruefsummen).some((n) => /\.(csv|svg)$/.test(n))) {
      throw new Error(
        `${eintrag.slug}: enthält Daten, die laut Register nicht frei sind (${ohneDaten.map((q) => q.id).join(", ")}); ` +
          "Entwurf neu erzeugen (website.py entwurf)",
      );
    }
    if (alsVeroeffentlicht) meta.veroeffentlicht = new Date().toISOString().slice(0, 10);
    grafiken.push({
      ...meta,
      entwurf,
      status: entwurf ? status : "veroeffentlicht",
      ordner,
      name: eintrag.name,
      thema: eintrag.thema,
      rubrik: findeThema(eintrag.thema).rubrik.id,
      bereich: findeThema(eintrag.thema).bereich.id,
      start: eintrag.start ?? null,
      nurImArtikel: eintrag.nur_im_artikel ?? false,
      verwandt: eintrag.verwandt ?? [],
      suchworte: eintrag.stichworte ?? [],
      ohneDaten,
      seitentitel: eintrag.seitentitel,
      beschreibung: eintrag.beschreibung,
    });
  }
  if (VORSCHAU && !grafiken.length) {
    console.warn("Keine Entwürfe gefunden. Zuerst: python src/analysis/website.py entwurf");
  }
  if (STRENG && !grafiken.length) throw new Error("Keine veröffentlichte Grafik");
  return grafiken;
}

let zwischenstand: Grafik[] | undefined;
let gelesen = 0;

/** alle Grafiken in der Reihenfolge des Katalogs */
export function alleGrafiken(): Grafik[] {
  // Im Entwicklungsserver sollen Änderungen sofort sichtbar sein. Eine Seite fragt aber
  // dutzende Male; deshalb gilt der gelesene Stand eine halbe Sekunde (statt 3 s Ladezeit)
  if (import.meta.env.DEV && Date.now() - gelesen > 500) zwischenstand = undefined;
  if (!zwischenstand) {
    zwischenstand = lade();
    gelesen = Date.now();
  }
  return zwischenstand;
}

/** die Grafiken, die es in dieser Sprache gibt, mit deren Maßen */
export const grafikenIn = (sprache: Sprache): Grafik[] =>
  alleGrafiken()
    .filter((g) => g.texte[sprache])
    .map((g) => ({ ...g, ...g.masse[sprache] }));

/** die Grafiken für Übersichten, Startseite und Empfehlungen */
export const gelisteteGrafiken = (sprache: Sprache): Grafik[] => grafikenIn(sprache).filter((g) => !g.nurImArtikel);

/** Bereiche mit mindestens einer sichtbaren Grafik, gleich in welcher Sprache */
export const belegteBereiche = (): Set<string> => new Set(alleGrafiken().map((g) => g.bereich));

export const dateiAdresse = (g: Grafik, datei: string) => `/dateien/${g.slug}/${datei}`;

/** Kopf und Zeilen der gezeigten Daten; null, wenn die Grafik nur als Bild erscheint */
export function csvVon(g: Grafik, sprache: Sprache): string[][] | null {
  const { csv } = dateienVon(g, sprache);
  return csv ? leseCsv(readFileSync(path.join(g.ordner, csv), "utf-8")) : null;
}

/** Spalten der gezeigten Daten, deren Werte sich zum Suchen eignen */
const SUCHSPALTEN = ["land", "staatsangehoerigkeit", "delikt", "straftat", "kategorie"];

/** Suchwörter: aus grafiken.toml sowie Länder und Straftaten aus der CSV-Datei; Übersetzungen bringen eigene mit */
export function stichworte(g: Grafik, sprache: Sprache): string[] {
  const eigene = g.texte[sprache]?.stichworte;
  if (eigene) return eigene;
  const [kopf = [], ...zeilen] = csvVon(g, sprache) ?? [];
  const spalten = kopf.flatMap((name, i) => (SUCHSPALTEN.includes(name) ? [i] : []));
  return [...new Set([...g.suchworte, ...zeilen.flatMap((z) => spalten.map((i) => z[i]!))])];
}

/** Grafiken für „Das könnte Sie auch interessieren“ */
export function verwandteGrafiken(slug: string, sprache: Sprache): Grafik[] {
  const alle = grafikenIn(sprache)
    .filter((g) => !g.nurImArtikel || g.slug === slug)
    .map((grafik) => ({ ...grafik, grafik, worte: stichworte(grafik, "de") }));
  return verwandte(slug, alle).map((k) => k.grafik);
}

export function dateienVon(g: Grafik, sprache: Sprache): Dateien {
  const dateien = g.dateien[sprache];
  if (!dateien) throw new Error(`${g.slug}: keine Dateien für ${sprache}`);
  return dateien;
}

/** Stand eines Entwurfs in der Ansicht „alles“ */
export function etikett(g: Grafik, t: Texte): string {
  return t.vorschau[g.status];
}

