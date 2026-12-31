// Verzeichnis der Artikel. Jeder Artikel hat einen Ordner mit seiner Kennung als
// Namen: artikel.ts (Angaben), <sprache>.astro (Text) und eigene Bausteine. So
// lässt sich ein Entwurf als Ganzes vom Export ausnehmen.
import type { Sprache } from "../../i18n";

export interface Artikel {
  id: string;
  /** Entwürfe erscheinen nur in der Vorschau */
  entwurf: boolean;
  /** Stand des Textes */
  stand: string;
  /** Grafiken, deren Daten der Artikel liest (Slugs aus grafiken.toml) */
  grafiken: string[];
  /** Tabellen aus data/processed, die er liest, mit ihren Quellen im Lizenzregister */
  tabellen: { datei: string; quellen: string[] }[];
  texte: Partial<Record<Sprache, { adresse: string; titel: string; beschreibung: string }>>;
}

const eintraege = import.meta.glob<Artikel>("./*/artikel.ts", { eager: true, import: "default" });

export const ARTIKEL: Artikel[] = Object.entries(eintraege)
  .map(([pfad, artikel]) => {
    if (pfad !== `./${artikel.id}/artikel.ts`) throw new Error(`Artikel ${artikel.id} liegt unter ${pfad}`);
    return artikel;
  })
  .sort((a, b) => a.id.localeCompare(b.id));
