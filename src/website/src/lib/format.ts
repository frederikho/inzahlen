import { texte, type Sprache } from "../i18n";

export function datum(sprache: Sprache, iso: string): string {
  return new Intl.DateTimeFormat(texte(sprache).sprache.locale, {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  }).format(new Date(`${iso}T00:00:00Z`));
}

/** Datum wie im Literaturverzeichnis nach APA: „2026, 29. Dezember“ */
export function datumApa(sprache: Sprache, iso: string): string {
  const tag = new Intl.DateTimeFormat(texte(sprache).sprache.locale, {
    day: "numeric",
    month: "long",
    timeZone: "UTC",
  }).format(new Date(`${iso}T00:00:00Z`));
  return `${iso.slice(0, 4)}, ${tag}`;
}

/** Liest CSV nach RFC 4180 (Anführungszeichen, Kommas und Zeilenumbrüche in Feldern) */
export function leseCsv(text: string): string[][] {
  const zeilen: string[][] = [];
  let zeile: string[] = [];
  let feld = "";
  let inAnfuehrung = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i]!;
    if (inAnfuehrung) {
      if (c !== '"') feld += c;
      else if (text[i + 1] === '"') {
        feld += '"';
        i++;
      } else inAnfuehrung = false;
    } else if (c === '"') inAnfuehrung = true;
    else if (c === ",") {
      zeile.push(feld);
      feld = "";
    } else if (c === "\n") {
      zeile.push(feld);
      zeilen.push(zeile);
      zeile = [];
      feld = "";
    } else if (c !== "\r") feld += c;
  }
  if (feld !== "" || zeile.length) zeilen.push([...zeile, feld]);
  return zeilen;
}

const ZAHL = /^-?\d+(\.\d+)?([eE][+-]?\d+)?$/;
/** Spalten, deren Ziffern Bezeichnungen sind und keine Mengen */
const BEZEICHNER = /jahr|schluessel|altersgruppe|^bildung$/;

export interface Zelle {
  text: string;
  zahl: boolean;
}

/** Zelle zur Anzeige: Zahlen in der Schreibweise der Sprache, gerundet */
export function zelle(sprache: Sprache, spalte: string, wert: string): Zelle {
  if (!ZAHL.test(wert) || BEZEICHNER.test(spalte)) return { text: wert, zahl: false };
  const zahl = Number(wert);
  const optionen: Intl.NumberFormatOptions =
    zahl !== 0 && Math.abs(zahl) < 1 ? { maximumSignificantDigits: 3 } : { maximumFractionDigits: 2 };
  return { text: new Intl.NumberFormat(texte(sprache).sprache.locale, optionen).format(zahl), zahl: true };
}
