// Name und Anschrift der verantwortlichen Person kommen erst beim Bauen aus der
// Umgebungsvariablen ANBIETER und stehen in keinem Repository. Zeilen sind durch
// Zeilenumbruch oder „|“ getrennt; die erste ist der Name.
const maskiere = (text: string) =>
  text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

export function anbieterZeilen(roh: string | undefined): string[] {
  return (roh ?? "")
    .split(/\r?\n|\|/)
    .map((z) => z.trim())
    .filter(Boolean);
}

/** Ersetzt [[ANBIETER]] (Name und Anschrift) und [[ANBIETER_NAME]] im fertigen HTML */
export function setzeAnbieterEin(html: string, roh: string | undefined, streng: boolean): string {
  if (!html.includes("[[ANBIETER")) return html;
  const zeilen = anbieterZeilen(roh);
  // Name, Straße, Ort: mit weniger ist die Angabe unvollständig
  if (zeilen.length < 3) {
    if (streng) throw new Error("ANBIETER fehlt oder ist unvollständig (Name|Straße Nr.|PLZ Ort)");
    zeilen.splice(0, zeilen.length, "(Name und Anschrift werden beim Veröffentlichen eingesetzt)");
  }
  const sicher = zeilen.map(maskiere);
  return html
    .replaceAll("[[ANBIETER]]", () => sicher.join("<br>"))
    .replaceAll("[[ANBIETER_NAME]]", () => sicher[0]!);
}
