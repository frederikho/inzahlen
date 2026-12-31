// Nur im Entwicklungsserver der Ansicht „alles“: speichert Stand und Startseitenplatz,
// die man auf /redaktion/ wählt, in grafiken.toml, und zeigt Zwischenergebnisse aus
// output/preview unter /vorschau/. Auf der gebauten Website gibt es das nicht.
import { existsSync, mkdirSync, readdirSync, readFileSync, renameSync, statSync, writeFileSync } from "node:fs";
import path from "node:path";

/** Wählbare Stände und ihre Zeile in grafiken.toml; ohne Zeile ist es ein erster Entwurf */
export const STAENDE = {
  freigegeben: 'status = "freigegeben"',
  bearbeitung: 'status = "bearbeitung"',
  entwurf: null,
  intern: 'status = "intern"',
};

/** So viele Grafiken zeigt die Startseite */
export const PLAETZE = 6;

/** ersetzt in grafiken.toml bei einer Grafik die Zeilen mit diesen Feldern durch `neu` (oder nichts) */
function setzeZeile(toml, slug, felder, neu) {
  const [kopf, ...bloecke] = toml.split(/^(?=\[\[grafik\]\]$)/m);
  const i = bloecke.findIndex((b) => b.split("\n").includes(`slug = ${JSON.stringify(slug)}`));
  if (i < 0) throw new Error(`nicht im Katalog: ${slug}`);
  const zeilen = bloecke[i].split("\n").filter((z) => !felder.some((f) => new RegExp(`^${f}\\s*=`).test(z)));
  const ende = zeilen.indexOf("");
  if (neu) zeilen.splice(ende < 0 ? zeilen.length : ende, 0, neu);
  bloecke[i] = zeilen.join("\n");
  return kopf + bloecke.join("");
}

export function setzeStand(toml, slug, stand) {
  if (!Object.hasOwn(STAENDE, stand)) throw new Error(`unbekannter Stand: ${stand}`);
  return setzeZeile(toml, slug, ["status"], STAENDE[stand]);
}

/** Platz auf der Startseite, null = keiner. Ist er belegt, tauschen die beiden Grafiken. */
export function setzePlatz(toml, slug, platz) {
  if (platz !== null && !(Number.isInteger(platz) && platz >= 1 && platz <= PLAETZE)) {
    throw new Error(`unbekannter Platz: ${platz}`);
  }
  const plaetze = new Map(
    toml.split(/^(?=\[\[grafik\]\]$)/m).slice(1).map((b) => [
      /^slug\s*=\s*"(.*)"/m.exec(b)?.[1],
      Number(/^start\s*=\s*(\d+)/m.exec(b)?.[1]) || null,
    ]),
  );
  const zeile = (p) => (p ? `start = ${p}` : null);
  const vorher = plaetze.get(slug) ?? null;
  let neu = setzeZeile(toml, slug, ["start"], zeile(platz));
  for (const [andere, p] of plaetze) {
    if (platz && andere !== slug && p === platz) neu = setzeZeile(neu, andere, ["start"], zeile(vorher));
  }
  return neu;
}

/** nur Aufrufe von diesem Rechner, nicht über Netzwerk, Tunnel oder fremde Seiten */
export function istLokal({ host = "", origin = "" }) {
  return /^(localhost|127\.0\.0\.1)(:\d+)?$/.test(host) && origin === `http://${host}`;
}

/** Wozu es Notizen gibt */
const NOTIZARTEN = ["grafik", "einblick", "artikel"];

/** setzt eine Notiz; ein leerer Text löscht sie */
export function setzeNotiz(notizen, { art, id, text }, heute = new Date().toISOString().slice(0, 10)) {
  if (!NOTIZARTEN.includes(art)) throw new Error(`unbekannte Art: ${art}`);
  if (typeof id !== "string" || !/^[a-z0-9-]+$/.test(id)) throw new Error("ungültige Kennung");
  if (typeof text !== "string" || text.length > 20000) throw new Error("ungültiger Text");
  const { [id]: _, ...andere } = notizen[art] ?? {};
  return { ...notizen, [art]: text.trim() ? { ...andere, [id]: { text, geaendert: heute } } : andere };
}

function schreibe(datei, inhalt) {
  writeFileSync(`${datei}.neu`, inhalt);
  renameSync(`${datei}.neu`, datei);
}

const TYPEN = {
  ".html": "text/html", ".css": "text/css", ".js": "text/javascript", ".json": "application/json",
  ".csv": "text/plain", ".txt": "text/plain", ".md": "text/plain", ".svg": "image/svg+xml",
  ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".pdf": "application/pdf",
};

/** Läuft auf jeder Seite unter /vorschau/ im Browser: holt den Kopf der Website von einer kleinen Seite und
 * setzt ihn vor den Inhalt, gekapselt, damit sich seine Stile und die der Vorschauseite nicht stören. */
async function seitenkopf() {
  const halter = document.createElement("div");
  halter.style.cssText = "all:initial;display:block;min-height:71px;background:#0f2537";
  // vor dem body, damit dessen Ränder und Höchstbreite den Kopf nicht einengen
  document.documentElement.insertBefore(halter, document.body);
  const seite = new DOMParser().parseFromString(await (await fetch("/404")).text(), "text/html");
  const kopf = seite.querySelector("header");
  if (!kopf) return;
  const innen = halter.attachShadow({ mode: "open" });
  for (const stil of seite.querySelectorAll("style")) {
    // Schriften gelten nur, wenn sie im Dokument selbst stehen
    if (stil.textContent.includes("@font-face")) document.head.append(stil);
    else {
      stil.textContent = stil.textContent.replaceAll(":root", ":host");
      innen.append(stil);
    }
  }
  const schrift = document.createElement("style");
  schrift.textContent = ":host{font:400 17px/1.6 var(--schrift)!important}";
  innen.append(schrift, kopf);
  const knopf = innen.querySelector(".menueknopf");
  const menue = innen.querySelector("nav");
  knopf.hidden = false;
  menue.classList.add("einklappbar");
  knopf.addEventListener("click", () =>
    knopf.setAttribute("aria-expanded", String(menue.classList.toggle("offen"))));
}
const KOPFSKRIPT = `\n<script>(${seitenkopf})()</script>\n`;

/** Übersicht der Zwischenergebnisse, neueste zuerst: HTML-Seiten und Bilder der obersten Ebene, je Ordner index.html */
function uebersicht(ordner) {
  const sicher = (text) => text.replace(/[&<>"]/g, (z) => `&#${z.charCodeAt(0)};`);
  const eintraege = !existsSync(ordner) ? [] : readdirSync(ordner, { withFileTypes: true })
    .map((e) => (e.isDirectory() ? `${e.name}/index.html` : e.name))
    .filter((name) => /\.(html|png|svg|pdf)$/.test(name) && existsSync(path.join(ordner, name)))
    .map((name) => {
      const datei = path.join(ordner, name);
      const titel = name.endsWith(".html") && /<title>([^<]+)</.exec(readFileSync(datei, "utf-8"))?.[1];
      return { name, titel: titel || sicher(name), zeit: statSync(datei).mtime };
    })
    .sort((a, b) => b.zeit - a.zeit);
  const zeilen = eintraege.map(({ name, titel, zeit }) =>
    `<li><a href="${name.split("/").map(encodeURIComponent).join("/")}">${titel}</a> ` +
    `<small>${zeit.toLocaleString("de-DE", { dateStyle: "medium", timeStyle: "short" })}</small></li>`);
  return `<!DOCTYPE html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Zwischenergebnisse</title><style>body{font:17px/1.6 system-ui,sans-serif;max-width:46rem;margin:40px auto;padding:0 16px;color:#0f2438}
li{margin:8px 0}a{color:#0f7a5a}small{color:#526679}</style>
<h1>Zwischenergebnisse</h1><p>Nur an diesem Rechner, wird nie veröffentlicht. <a href="/redaktion/">Redaktionsübersicht</a></p>
${zeilen.length ? `<ul>${zeilen.join("\n")}</ul>` : "<p>Noch nichts da.</p>"}</html>`;
}

/** `notizdatei` und `vorschau` liegen außerhalb von allem, was src/publish/freigabe.toml erlaubt */
export function redaktion(ordner, notizdatei = path.join(ordner, "../../editorial/notes.json"),
  vorschau = path.join(ordner, "../../output/preview")) {
  const katalog = path.join(ordner, "grafiken.toml");
  return {
    name: "redaktion",
    apply: "serve",
    configureServer(server) {
      server.middlewares.use("/vorschau", (anfrage, antwort) => {
        const sende = (status, typ, inhalt) => {
          antwort.statusCode = status;
          antwort.setHeader("content-type", /^text|json|svg/.test(typ) ? `${typ}; charset=utf-8` : typ);
          antwort.setHeader("cache-control", "no-store");
          antwort.end(inhalt);
        };
        // beim Aufruf einer Seite schickt der Browser keine Herkunft mit
        if (!istLokal({ host: anfrage.headers.host, origin: `http://${anfrage.headers.host}` }))
          return sende(403, "text/plain", "nur von diesem Rechner");
        if (/^\/vorschau(\?|$)/.test(anfrage.originalUrl ?? "")) {
          antwort.statusCode = 302;
          antwort.setHeader("location", "/vorschau/");
          return antwort.end();
        }
        try {
          const pfad = decodeURIComponent(anfrage.url.split("?")[0]);
          if (pfad === "/") return sende(200, "text/html", uebersicht(vorschau) + KOPFSKRIPT);
          const datei = path.join(vorschau, pfad.endsWith("/") ? `${pfad}index.html` : pfad);
          const typ = TYPEN[path.extname(datei)];
          if (!typ || !datei.startsWith(vorschau + path.sep)) throw new Error("nicht erlaubt");
          const inhalt = readFileSync(datei);
          sende(200, typ, typ === "text/html" ? inhalt + KOPFSKRIPT : inhalt);
        } catch {
          sende(404, "text/plain", "nicht gefunden");
        }
      });
      const annehmen = (pfad, bearbeite) => server.middlewares.use(pfad, (anfrage, antwort) => {
        const sende = (status, text) => {
          antwort.statusCode = status;
          antwort.setHeader("content-type", "text/plain; charset=utf-8");
          antwort.end(text);
        };
        if (anfrage.method !== "POST" || !istLokal(anfrage.headers)) return sende(403, "nur von diesem Rechner");
        let text = "";
        anfrage.on("data", (teil) => (text += teil));
        anfrage.on("end", () => {
          try {
            sende(200, bearbeite(JSON.parse(text)) ?? "gespeichert");
          } catch (fehler) {
            sende(400, fehler.message);
          }
        });
      });
      annehmen("/redaktion/stand", ({ slug, stand }) => {
        if (existsSync(path.join(ordner, "charts", slug))) throw new Error(`schon veröffentlicht: ${slug}`);
        schreibe(katalog, setzeStand(readFileSync(katalog, "utf-8"), slug, stand));
      });
      annehmen("/redaktion/platz", ({ slug, platz }) => {
        schreibe(katalog, setzePlatz(readFileSync(katalog, "utf-8"), slug, platz));
      });
      // ohne Angaben: alle Notizen lesen
      annehmen("/redaktion/notizen", (daten) => {
        const notizen = existsSync(notizdatei) ? JSON.parse(readFileSync(notizdatei, "utf-8")) : {};
        if (!daten.art) return JSON.stringify(notizen);
        mkdirSync(path.dirname(notizdatei), { recursive: true });
        schreibe(notizdatei, JSON.stringify(setzeNotiz(notizen, daten), null, 2) + "\n");
      });
    },
  };
}

/** Astro merkt sich im Entwicklungsserver, welche Seiten es gibt. Ändert sich der Stand einer
 * Grafik, wird diese Liste verworfen; sonst führten neu freigegebene Grafiken ins Leere. */
export function seitenlisteAuffrischen(ordner) {
  const katalog = path.join(ordner, "grafiken.toml");
  return {
    name: "seitenliste-auffrischen",
    apply: "serve",
    configureServer(server) {
      server.watcher.add(katalog);
      server.watcher.on("all", (_, datei) => {
        if (path.resolve(datei) !== katalog) return;
        for (const umgebung of Object.values(server.environments)) umgebung.hot.send("astro:content-changed", {});
      });
    },
  };
}
