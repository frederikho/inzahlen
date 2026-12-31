/** speichert eine Auswahl der Redaktion (redaktion.mjs) und meldet das Ergebnis daneben;
 * gibt die Fehlermeldung zurück, sonst "" */
export async function speichere(wahl: HTMLSelectElement, meldung: HTMLElement, was: string, daten: object) {
  wahl.disabled = true;
  let fehler = "";
  try {
    const antwort = await fetch(`/redaktion/${was}`, { method: "POST", body: JSON.stringify(daten) });
    if (!antwort.ok) fehler = await antwort.text();
  } catch {
    fehler = "Server nicht erreichbar";
  }
  wahl.disabled = false;
  meldung.textContent = fehler ? `Nicht gespeichert: ${fehler}` : "Gespeichert";
  meldung.classList.toggle("fehler", !!fehler);
  return fehler;
}
