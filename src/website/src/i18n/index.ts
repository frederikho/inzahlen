import { SPRACHEN } from "../einstellungen.mjs";
import { de, type Texte } from "./de";
import { en } from "./en";

const ALLE = { de, en };

export type Sprache = keyof typeof ALLE;

export const sprachen: Sprache[] = SPRACHEN.map((s) => {
  if (!(s in ALLE)) throw new Error(`Keine Texte für die Sprache „${s}“ in src/i18n`);
  return s as Sprache;
});

export const standardSprache: Sprache = sprachen[0]!;

/** alle Sprachen, auch die auf der anderen Domain; die Hauptsprache zuerst */
export const alleSprachen = Object.keys(ALLE) as Sprache[];
export const hauptsprache: Sprache = alleSprachen[0]!;

export const texte = (sprache: Sprache): Texte => ALLE[sprache];

export type { Texte };
