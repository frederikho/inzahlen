// Frühere Adressen von Grafiken. Dort steht eine kleine Seite, die zur neuen weiterleitet,
// damit geteilte Links weiter funktionieren (GitHub Pages kennt keine eigenen Weiterleitungen).
import type { Sprache } from "../i18n";

/** heutiger slug → frühere letzte Teile der Adresse je Sprache */
export const UMZUEGE: Record<string, Partial<Record<Sprache, string[]>>> = {
  "algerier-und-marokkaner": { de: ["algerier-und-aegypter"], en: ["algerians-and-egyptians"] },
};
