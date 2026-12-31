// Suche in Listen, im Browser. Ohne Importe, damit die Tests sie direkt laden können.

/** ohne Unterschied zwischen Groß und klein, Umlauten und Grundbuchstaben */
export const glatt = (s: string) =>
  s.toLowerCase().replaceAll("ß", "ss").normalize("NFD").replace(/\p{Diacritic}/gu, "");

/** alle Wörter der Eingabe kommen vor; `text` ist schon geglättet. Mit `nummer` findet
 * eine ein- oder zweistellige Zahl („3“, „08a“) nur die Grafik mit dieser Nummer. */
export function passt(eingabe: string, text: string, nummer?: string): boolean {
  return glatt(eingabe)
    .split(/\s+/)
    .filter(Boolean)
    .every((w) =>
      nummer !== undefined && /^\d{1,2}[a-z]?$/.test(w)
        ? nummer.replace(/^0/, "").startsWith(w.replace(/^0/, "")) && parseInt(nummer) === parseInt(w)
        : text.includes(w),
    );
}
