import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import path from "node:path";
import { test } from "node:test";

// @ts-ignore: Hilfsdatei des Entwicklungsservers ohne Typen
import { istLokal, redaktion, setzeNotiz, setzePlatz, setzeStand } from "../redaktion.mjs";

const toml = `# Kopf mit status

[[grafik]]
slug = "erste"
status = "bearbeitung"

# --- Abschnitt ---

[[grafik]]
slug = "zweite"
quellen = ["q"]

[[grafik]]
slug = "dritte"
status = "intern"
`;

test("ändert nur die Zeile der gewählten Grafik", () => {
  const slug = "zweite";
  const entwurf = setzeStand(toml, slug, "entwurf");
  const intern = setzeStand(entwurf, slug, "intern");
  assert.equal(intern.split("\n").length, entwurf.split("\n").length + 1);
  assert.match(intern, /slug = "zweite"\n(?:.+\n)*status = "intern"\n\n/);
  assert.match(setzeStand(intern, slug, "freigegeben"), /slug = "zweite"\n(?:.+\n)*status = "freigegeben"\n\n/);
  assert.equal(setzeStand(intern, slug, "entwurf"), entwurf);
});

test("lehnt Unbekanntes ab", () => {
  assert.throws(() => setzeStand(toml, "gibt-es-nicht", "intern"));
  assert.throws(() => setzeStand(toml, "zweite", "veroeffentlicht"));
});

test("nur vom eigenen Rechner und von der eigenen Seite", () => {
  assert.ok(istLokal({ host: "localhost:4321", origin: "http://localhost:4321" }));
  assert.ok(!istLokal({ host: "localhost:4321", origin: "https://example.org" }));
  assert.ok(!istLokal({ host: "x.ngrok-free.app", origin: "http://x.ngrok-free.app" }));
  assert.ok(!istLokal({ host: "localhost:4321" }));
});

test("Startseitenplatz: setzen, tauschen, entfernen", () => {
  const start = (t: string) =>
    Object.fromEntries([...t.matchAll(/slug = "(.*)"\n(?:.+\n)*?start = (\d)/g)].map((m) => [m[1], m[2]]));
  const a = setzePlatz(setzePlatz(toml, "erste", 1), "zweite", 3);
  assert.deepEqual(start(a), { erste: "1", zweite: "3" });
  assert.deepEqual(start(setzePlatz(a, "erste", 3)), { erste: "3", zweite: "1" });
  assert.deepEqual(start(setzePlatz(a, "dritte", 1)), { dritte: "1", zweite: "3" });
  assert.equal(setzePlatz(setzePlatz(toml, "erste", 1), "erste", null), toml);
  for (const falsch of [0, 7, 1.5, "1"]) assert.throws(() => setzePlatz(toml, "erste", falsch));
});

test("Server speichert Stand und Platz", async () => {
  const ordner = mkdtempSync(path.join(tmpdir(), "redaktion-"));
  writeFileSync(path.join(ordner, "grafiken.toml"), toml);
  const wege = new Map<string, any>();
  const notizdatei = path.join(ordner, "privat", "notes.json");
  redaktion(ordner, notizdatei).configureServer({ middlewares: { use: (pfad: string, f: any) => wege.set(pfad, f) } });
  const server = createServer((a, b) => wege.get(a.url!)(a, b));
  await new Promise<void>((fertig) => server.listen(0, "127.0.0.1", fertig));
  const basis = `http://127.0.0.1:${(server.address() as { port: number }).port}`;
  const sende = async (weg: string, daten: object) =>
    (await fetch(basis + weg, { method: "POST", headers: { origin: basis }, body: JSON.stringify(daten) })).status;
  try {
    assert.equal(await sende("/redaktion/stand", { slug: "zweite", stand: "freigegeben" }), 200);
    assert.equal(await sende("/redaktion/platz", { slug: "zweite", platz: 2 }), 200);
    assert.equal(await sende("/redaktion/platz", { slug: "zweite", platz: 9 }), 400);
    const erwartet = setzePlatz(setzeStand(toml, "zweite", "freigegeben"), "zweite", 2);
    assert.equal(readFileSync(path.join(ordner, "grafiken.toml"), "utf-8"), erwartet);
    assert.equal(await sende("/redaktion/notizen", { art: "grafik", id: "zweite", text: "Quelle prüfen" }), 200);
    assert.equal(JSON.parse(readFileSync(notizdatei, "utf-8")).grafik.zweite.text, "Quelle prüfen");
    // ohne eigene Herkunft, etwa über einen Tunnel, kommt nichts heraus
    const fremd = await fetch(`${basis}/redaktion/notizen`, { method: "POST", headers: { origin: "https://x.example" }, body: "{}" });
    assert.equal(fremd.status, 403);
    assert.ok(!(await fremd.text()).includes("Quelle"));
  } finally {
    server.close();
    rmSync(ordner, { recursive: true });
  }
});

test("Notizen: setzen, ändern, löschen", () => {
  const a = setzeNotiz({}, { art: "grafik", id: "erste", text: "offen" }, "2026-01-01");
  assert.deepEqual(a, { grafik: { erste: { text: "offen", geaendert: "2026-01-01" } } });
  const b = setzeNotiz(a, { art: "einblick", id: "x", text: "y" }, "2026-01-02");
  assert.equal(b.grafik.erste.text, "offen");
  assert.deepEqual(setzeNotiz(a, { art: "grafik", id: "erste", text: "  " }), { grafik: {} });
  assert.throws(() => setzeNotiz({}, { art: "seite", id: "x", text: "y" }));
  assert.throws(() => setzeNotiz({}, { art: "grafik", id: "__proto__", text: "y" }));
});

test("Zwischenergebnisse: nur aus ihrem Ordner und nur am eigenen Rechner", async () => {
  const ordner = mkdtempSync(path.join(tmpdir(), "vorschau-"));
  const vorschau = path.join(ordner, "preview");
  mkdirSync(vorschau);
  writeFileSync(path.join(vorschau, "probe.html"), "<title>Meine Probe</title>");
  writeFileSync(path.join(vorschau, "probe.txt"), "Text");
  writeFileSync(path.join(ordner, "geheim.txt"), "geheim");
  const wege = new Map<string, (a: unknown, b: unknown) => void>();
  redaktion(ordner, "unbenutzt", vorschau).configureServer({ middlewares: { use: (pfad: string, f: any) => wege.set(pfad, f) } });
  const hole = (url: string, host = "localhost:4321") => {
    const antwort = { statusCode: 200, text: "", setHeader() {}, end(t = "") { this.text = String(t); } };
    wege.get("/vorschau")!({ url, originalUrl: `/vorschau${url}`, headers: { host } }, antwort);
    return antwort;
  };
  try {
    assert.match(hole("/").text, /href="probe\.html">Meine Probe</);
    // jede Seite bekommt den Kopf der Website, andere Dateien bleiben unverändert
    assert.match(hole("/probe.html").text, /^<title>Meine Probe<\/title>\n<script>.*seitenkopf/);
    assert.match(hole("/").text, /seitenkopf/);
    assert.equal(hole("/probe.txt").text, "Text");
    assert.equal(hole("/probe.html", "x.example").statusCode, 403);
    for (const url of ["/../geheim.txt", "/%2e%2e/geheim.txt", "/..%2fgeheim.txt", "/fehlt.html"])
      assert.equal(hole(url).statusCode, 404);
  } finally {
    rmSync(ordner, { recursive: true });
  }
});
