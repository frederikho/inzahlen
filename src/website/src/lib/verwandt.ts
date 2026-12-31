// Auswahl für „Das könnte Sie auch interessieren“. Ohne Importe, damit die Tests
// sie direkt laden können.

export interface Kandidat {
  slug: string;
  thema: string;
  bereich: string;
  /** von Hand gesetzte Verknüpfungen aus grafiken.toml */
  verwandt: string[];
  /** Länder, Straftaten und zusätzliche Suchwörter */
  worte: string[];
}

/** Anteil gemeinsamer Wörter an allen Wörtern beider Grafiken, 0 bis 1 */
function ueberschneidung(a: string[], b: string[]): number {
  const [x, y] = [new Set(a), new Set(b)];
  const gemeinsam = [...x].filter((w) => y.has(w)).length;
  return gemeinsam ? gemeinsam / (x.size + y.size - gemeinsam) : 0;
}

/**
 * Zuerst alle von Hand verknüpften Grafiken: die eigenen in ihrer Reihenfolge,
 * dann jene, die auf diese Grafik verweisen. Danach bis `anzahl` die ähnlichsten
 * desselben Bereichs: Ein gemeinsames Thema zählt mehr als gemeinsame Länder und
 * Straftaten; bei Gleichstand gewinnt, was im Katalog näher steht.
 */
export function verwandte<K extends Kandidat>(slug: string, alle: K[], anzahl = 3): K[] {
  const platz = alle.findIndex((k) => k.slug === slug);
  const selbst = alle[platz];
  if (!selbst) throw new Error(`Unbekannte Grafik: ${slug}`);
  const vonHand = [
    ...selbst.verwandt.flatMap((s) => alle.find((k) => k.slug === s) ?? []),
    ...alle.filter((k) => k.verwandt.includes(slug)),
  ];
  const aehnlich = alle
    .map((k, i) => ({
      k,
      punkte: (k.thema === selbst.thema ? 2 : 0) + ueberschneidung(k.worte, selbst.worte),
      abstand: Math.abs(i - platz),
    }))
    .filter(({ k }) => k !== selbst && k.bereich === selbst.bereich && !vonHand.includes(k))
    .sort((a, b) => b.punkte - a.punkte || a.abstand - b.abstand)
    .map(({ k }) => k);
  const zuerst = [...new Set(vonHand)];
  return [...zuerst, ...aehnlich.slice(0, Math.max(0, anzahl - zuerst.length))];
}
