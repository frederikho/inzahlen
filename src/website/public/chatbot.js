// Suchassistent: ein Knopf, der erscheint, nachdem gesucht wurde, und ein Chatfenster.
// Einbinden:
//   <script src="/chatbot.js" data-api="https://….on.aws/" defer></script>
// Keine fremden Bibliotheken, keine Cookies. Das Gespräch bleibt bis zum
// Schließen des Tabs in sessionStorage, damit es Seitenwechsel übersteht.
(() => {
  const skript = document.currentScript;
  const api = skript?.dataset.api;
  if (!api) return;

  const en = document.documentElement.lang.startsWith("en");
  const t = en
    ? {
        knopf: "Can't find it?", titel: "Search help", art: "AI assistant", frage: "What are you looking for?",
        feld: "Your message", senden: "Send", zu: "Close", neu: "New conversation", warte: "Searching …",
        fehler: "That didn't work. Please try again later.",
      }
    : {
        knopf: "Nicht gefunden?", titel: "Suchhilfe", art: "KI-Assistent", frage: "Was suchen Sie?",
        feld: "Ihre Nachricht", senden: "Senden", zu: "Schließen", neu: "Neues Gespräch", warte: "Suche läuft …",
        fehler: "Das hat nicht geklappt. Bitte versuchen Sie es später wieder.",
      };

  const SCHLUESSEL = "suchhilfe";
  let stand = { gespraech: null, verlauf: [], suche: "" };
  try {
    stand = { ...stand, ...JSON.parse(sessionStorage.getItem(SCHLUESSEL) ?? "{}") };
  } catch {}
  const merke = () => {
    if (!stand.verlauf.length) return; // gespeichert wird erst, wenn etwas gesendet wurde
    try {
      sessionStorage.setItem(SCHLUESSEL, JSON.stringify(stand));
    } catch {}
  };

  // Sprechblase mit drei Punkten: Knopf, Kopfzeile und Antworten
  const SPRECHBLASE =
    '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 11.5a8 8 0 0 1-8 8H4l1.8-3.2A8 8 0 1 1 21 11.5z"/>' +
    '<path d="M9 11.5h.01M13 11.5h.01M17 11.5h.01"/></svg>';

  // Eigener Schattenbaum: Stile der Seite und des Fensters stören sich nicht.
  // Die Farben und die Schrift der Seite gelten über ihre CSS-Variablen.
  const wirt = document.createElement("div");
  wirt.hidden = true;
  const wurzel = wirt.attachShadow({ mode: "open" });
  wurzel.innerHTML = `
    <style>
      :host { --n: var(--nacht, #14213d); --l: var(--linie, #d9dde3); --f: var(--flaeche, #f3f6f7);
        --g: var(--verweis, #127054); --leise: var(--text-leise, #526679); }
      * { box-sizing: border-box; font-family: var(--schrift, system-ui, sans-serif); }
      [hidden] { display: none !important; }
      button { cursor: pointer; }
      button:focus-visible, a:focus-visible { outline: 3px solid var(--smaragd-hell, #3cc79b); outline-offset: 2px; }
      svg { display: block; width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2;
        stroke-linecap: round; stroke-linejoin: round; }
      .knopf, .fenster { position: fixed; right: 16px; bottom: 16px; z-index: 50; }
      .knopf { display: flex; align-items: center; gap: 10px; min-height: 52px; padding: 0 22px 0 18px;
        border: 2px solid #fff; border-radius: 999px; background: var(--g); color: #fff; font-size: 1rem;
        font-weight: 600; box-shadow: 0 6px 22px #0f253759; transition: background 0.15s; }
      .knopf:hover { background: var(--n); }
      .fenster { display: flex; flex-direction: column; width: min(390px, calc(100vw - 32px));
        height: min(580px, calc(100dvh - 32px)); background: #fff; color: var(--text, #1d2330);
        border-radius: 18px; box-shadow: 0 16px 48px #0f253759; overflow: hidden; }
      header { display: flex; align-items: center; gap: 12px; padding: 12px 8px 12px 16px;
        background: var(--n); color: #fff; }
      .bild { flex: none; display: grid; place-items: center; width: 38px; height: 38px; border-radius: 50%;
        background: var(--g); color: #fff; }
      .name { flex: 1; line-height: 1.25; }
      .name b { display: block; font-size: 1rem; }
      .name small { color: var(--kopf-leise, #b9c8d5); font-size: 0.8rem; }
      header button { display: grid; place-items: center; width: 44px; height: 44px; border: 0; border-radius: 50%;
        background: none; color: inherit; }
      header button:hover { background: #ffffff1f; }
      .verlauf { flex: 1; display: flex; flex-direction: column; gap: 12px; overflow-y: auto; padding: 16px 14px;
        background: var(--f); font-size: 0.94rem; line-height: 1.45; }
      .zeile { display: flex; align-items: flex-end; gap: 8px; max-width: 92%; }
      .zeile .bild { width: 28px; height: 28px; }
      .zeile .bild svg { width: 16px; height: 16px; }
      .zeile.ich { align-self: flex-end; max-width: 82%; }
      .blase { min-width: 0; padding: 10px 14px; border-radius: 18px 18px 18px 5px; background: #fff;
        box-shadow: 0 1px 2px #0f253726; overflow-wrap: anywhere; }
      .ich .blase { border-radius: 18px 18px 5px 18px; background: var(--g); color: #fff; }
      .blase p { margin: 0; white-space: pre-wrap; }
      .blase ul { margin: 10px 0 2px; padding: 0; list-style: none; }
      .blase li { margin-top: 6px; }
      .blase li a { display: block; padding: 8px 12px; border: 1px solid var(--l); border-radius: 10px;
        text-decoration: none; }
      .blase li a:hover { border-color: var(--g); text-decoration: underline; }
      .blase a { color: var(--g); }
      .punkte { display: flex; gap: 5px; padding: 6px 0; }
      .punkte i { width: 8px; height: 8px; border-radius: 50%; background: var(--leise); animation: puls 1.2s infinite; }
      .punkte i:nth-child(2) { animation-delay: 0.2s; }
      .punkte i:nth-child(3) { animation-delay: 0.4s; }
      @keyframes puls { 0%, 60%, 100% { opacity: 0.3; } 30% { opacity: 1; } }
      @media (prefers-reduced-motion: reduce) { .punkte i { animation: none; } .knopf { transition: none; } }
      .nur-vorlesen { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
      form { display: flex; align-items: center; gap: 8px; margin: 12px; padding: 4px 4px 4px 6px;
        border: 1px solid #8494a3; border-radius: 999px; }
      form:focus-within { border-color: var(--g); box-shadow: 0 0 0 2px var(--g); }
      input { flex: 1; min-width: 0; min-height: 40px; padding: 0 10px; border: 0; outline: 0; background: none;
        color: inherit; font-size: 16px; }
      form button { flex: none; display: grid; place-items: center; width: 40px; height: 40px; border: 0;
        border-radius: 50%; background: var(--g); color: #fff; }
      form button:hover { background: var(--n); }
      form button:disabled { opacity: 0.5; }
      @media (max-width: 480px) {
        .fenster { right: 0; bottom: 0; width: 100vw; height: min(640px, 88dvh); border-radius: 18px 18px 0 0; }
      }
      @media print { .knopf, .fenster { display: none; } }
    </style>
    <button type="button" class="knopf" aria-expanded="false">${SPRECHBLASE}<span></span></button>
    <section class="fenster" role="dialog" hidden>
      <header>
        <span class="bild" aria-hidden="true">${SPRECHBLASE}</span>
        <span class="name"><b></b><small></small></span>
        <button type="button" class="neu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5H6a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h11a2 2 0 0 0 2-2v-6"/><path d="M18.5 3.5a2 2 0 0 1 2.8 2.8L13 14.5l-3.8 1 1-3.8z"/></svg></button>
        <button type="button" class="zu"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>
      </header>
      <div class="verlauf" role="log" aria-live="polite"></div>
      <form><input maxlength="2000" autocomplete="off" required><button><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M5 12l7-7 7 7"/></svg></button></form>
    </section>`;

  const $ = (w) => wurzel.querySelector(w);
  const knopf = $(".knopf"), fenster = $(".fenster"), verlauf = $(".verlauf");
  const form = $("form"), feld = $("input"), senden = $("form button"), zu = $(".zu"), neu = $(".neu");
  $(".knopf span").textContent = t.knopf;
  $(".name b").textContent = t.titel;
  $(".name small").textContent = t.art;
  fenster.setAttribute("aria-label", t.titel);
  for (const [k, text] of [[zu, t.zu], [neu, t.neu]]) {
    k.setAttribute("aria-label", text);
    k.title = text;
  }
  feld.placeholder = t.feld;
  feld.setAttribute("aria-label", t.feld);
  senden.setAttribute("aria-label", t.senden);

  // Texte nur als textContent, Links nur als http(s)
  function blase(von, text, links = []) {
    const zeile = document.createElement("div");
    zeile.className = von === "ich" ? "zeile ich" : "zeile";
    if (von !== "ich") zeile.innerHTML = `<span class="bild" aria-hidden="true">${SPRECHBLASE}</span>`;
    const el = document.createElement("div");
    el.className = "blase";
    const p = document.createElement("p");
    p.textContent = text;
    el.append(p);
    if (links.length) {
      const ul = document.createElement("ul");
      for (const { titel, url } of links) {
        if (!/^https?:\/\//.test(url)) continue;
        const a = document.createElement("a");
        a.href = url;
        a.textContent = titel;
        const li = document.createElement("li");
        li.append(a);
        ul.append(li);
      }
      el.append(ul);
    }
    zeile.append(el);
    verlauf.append(zeile);
    verlauf.scrollTop = verlauf.scrollHeight;
    return zeile;
  }

  // drei Punkte, solange die Antwort unterwegs ist
  function tippt() {
    const zeile = blase("bot", t.warte);
    zeile.querySelector("p").className = "nur-vorlesen";
    zeile.querySelector(".blase").insertAdjacentHTML("beforeend", '<div class="punkte" aria-hidden="true"><i></i><i></i><i></i></div>');
    verlauf.scrollTop = verlauf.scrollHeight;
    return zeile;
  }

  function oeffne(auf) {
    fenster.hidden = !auf;
    knopf.hidden = auf;
    knopf.setAttribute("aria-expanded", String(auf));
    stand.offen = auf;
    merke();
    if (auf) verlauf.scrollTop = verlauf.scrollHeight;
  }

  knopf.addEventListener("click", () => {
    oeffne(true);
    feld.focus();
  });
  // Neues Gespräch: das alte verschwindet aus Fenster und Browser
  let laufend = null;
  neu.addEventListener("click", () => {
    laufend?.abort();
    laufend = null;
    senden.disabled = false;
    stand = { gespraech: null, verlauf: [], suche: stand.suche, offen: true };
    try {
      sessionStorage.removeItem(SCHLUESSEL);
    } catch {}
    verlauf.replaceChildren();
    blase("bot", t.frage);
    neu.hidden = true;
    feld.value = "";
    feld.focus();
  });
  zu.addEventListener("click", () => {
    oeffne(false);
    knopf.focus();
  });
  fenster.addEventListener("keydown", (e) => {
    if (e.key === "Escape") zu.click();
  });

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = feld.value.trim();
    if (!text || senden.disabled) return;
    feld.value = "";
    senden.disabled = true;
    blase("ich", text);
    stand.verlauf.push({ von: "ich", text });
    merke();
    neu.hidden = false;
    const abbruch = (laufend = new AbortController());
    const warte = tippt();
    try {
      const r = await fetch(api, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ nachricht: text, gespraech: stand.gespraech, suche: stand.suche, sprache: en ? "en" : "de" }),
        signal: AbortSignal.any([abbruch.signal, AbortSignal.timeout(45000)]),
      });
      const daten = await r.json();
      if (laufend !== abbruch) return; // inzwischen neues Gespräch
      if (typeof daten.antwort !== "string") throw new Error(r.status);
      stand.gespraech = daten.gespraech;
      stand.verlauf.push({ von: "bot", text: daten.antwort, links: daten.links });
      merke();
      warte.remove();
      blase("bot", daten.antwort, daten.links);
    } catch {
      if (laufend !== abbruch) return;
      warte.remove();
      blase("bot", t.fehler);
    } finally {
      if (laufend === abbruch) senden.disabled = false;
    }
  });

  function zeige(suche) {
    if (suche) stand.suche = suche.slice(0, 200);
    merke();
    wirt.hidden = false;
  }

  blase("bot", t.frage);
  for (const n of stand.verlauf) blase(n.von, n.text, n.links);
  neu.hidden = !stand.verlauf.length;
  document.body.append(wirt);

  // Erscheint, wenn gesucht wurde: Pause nach dem Tippen, Absenden, eine
  // Suche in der Adresse (?q=) oder ein schon begonnenes Gespräch.
  const istSuchfeld = (el) => el instanceof HTMLInputElement && el.type === "search";
  let warten;
  document.addEventListener("input", (e) => {
    if (!istSuchfeld(e.target)) return;
    clearTimeout(warten);
    const wert = e.target.value.trim();
    if (wert.length >= 3) warten = setTimeout(() => zeige(wert), 1500);
  });
  document.addEventListener("submit", (e) => {
    const eingabe = e.target.querySelector?.('input[type="search"]');
    if (eingabe?.value.trim()) zeige(eingabe.value.trim());
  });
  const ausAdresse = new URLSearchParams(location.search).get("q")?.trim();
  if (ausAdresse) zeige(ausAdresse);
  else if (stand.verlauf.length) zeige();
  if (stand.offen && stand.verlauf.length) oeffne(true);
})();
