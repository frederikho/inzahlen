// Interne Notizen, im Browser. Der Text kommt nie aus dem Seitenquelltext, sondern vom
// Entwicklungsserver (redaktion.mjs), und nur am eigenen Rechner. Sonst bleiben die Felder verborgen.

const sende = (daten: object) =>
  fetch("/redaktion/notizen", { method: "POST", body: JSON.stringify(daten) });

/** füllt alle Felder [data-notiz] und speichert Änderungen; `geaendert` wird danach aufgerufen */
export async function starteNotizen(geaendert: () => void = () => {}) {
  const kaesten = [...document.querySelectorAll<HTMLElement>("[data-notiz]")];
  if (!kaesten.length) return;
  let alle: Record<string, Record<string, { text: string }>>;
  try {
    const antwort = await sende({});
    if (!antwort.ok) return;
    alle = await antwort.json();
  } catch {
    return;
  }
  for (const kasten of kaesten) {
    const { art, notiz: id } = kasten.dataset as { art: string; notiz: string };
    const feld = kasten.querySelector("textarea")!;
    const meldung = kasten.querySelector<HTMLElement>("[role=status]")!;
    let gespeichert = alle[art]?.[id]?.text ?? "";
    let warten: ReturnType<typeof setTimeout> | undefined;
    feld.value = gespeichert;
    kasten.hidden = false;

    const speichere = async () => {
      clearTimeout(warten);
      const text = feld.value;
      if (text === gespeichert) return;
      let fehler = "";
      try {
        const antwort = await sende({ art, id, text });
        if (!antwort.ok) fehler = await antwort.text();
      } catch {
        fehler = "Server nicht erreichbar";
      }
      if (!fehler) gespeichert = text;
      meldung.textContent = fehler ? `Nicht gespeichert: ${fehler}` : "Gespeichert";
      geaendert();
    };
    feld.addEventListener("input", () => {
      meldung.textContent = "";
      clearTimeout(warten);
      warten = setTimeout(speichere, 800);
    });
    feld.addEventListener("change", speichere);
    addEventListener("beforeunload", (e) => {
      if (feld.value !== gespeichert) e.preventDefault();
    });
  }
  geaendert();
}
