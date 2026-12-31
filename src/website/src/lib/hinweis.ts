// Verweise in den Hinweisen zu einer Grafik: [Text](grafik:adresse). Ohne Importe,
// damit die Tests sie direkt laden können.

export interface Teil {
  text: string;
  /** Adresse der Grafik, auf die der Text verweist */
  slug?: string;
}

export function zerlege(hinweis: string): Teil[] {
  const teile: Teil[] = [];
  let ende = 0;
  for (const m of hinweis.matchAll(/\[([^\]]+)\]\(grafik:([a-z0-9-]+)\)/g)) {
    if (m.index > ende) teile.push({ text: hinweis.slice(ende, m.index) });
    teile.push({ text: m[1]!, slug: m[2]! });
    ende = m.index + m[0].length;
  }
  if (ende < hinweis.length) teile.push({ text: hinweis.slice(ende) });
  return teile;
}
