import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { parse } from "smol-toml";

import { jsonLd, sitemapXml, strukturierteDaten } from "../src/lib/seo.ts";

const katalog = parse(readFileSync(new URL("../grafiken.toml", import.meta.url), "utf-8")).grafik as unknown as {
  slug: string;
  seitentitel?: string;
  beschreibung?: string;
}[];

test("jede Grafik hat Suchtitel und Beschreibung in passender Länge", () => {
  for (const g of katalog) {
    assert.ok(g.seitentitel && g.seitentitel.length <= 75, `${g.slug}: seitentitel ${g.seitentitel?.length}`);
    assert.match(g.seitentitel, /Deutschland|USA|Schweiz/, g.slug);
    const n = g.beschreibung?.length ?? 0;
    assert.ok(n >= 70 && n <= 160, `${g.slug}: beschreibung ${n}`);
  }
  assert.equal(new Set(katalog.map((g) => g.seitentitel)).size, katalog.length, "Suchtitel doppelt");
});

const angaben = {
  name: "Titel",
  beschreibung: "Beschreibung",
  sprache: "de",
  seite: "https://example.org/g/",
  bild: "https://example.org/g.png",
  csv: "https://example.org/g.csv",
  herausgeber: "Seite",
  quelle: "BKA",
  quellenLinks: ["https://example.org/q"],
  pfad: [{ name: "Migration", adresse: "https://example.org/m/" }],
};
const arten = (d: ReturnType<typeof strukturierteDaten>) => d["@graph"] as Record<string, any>[];

test("strukturierte Daten: Datensatz, Bild und Brotkrumen", () => {
  const [daten, bild, pfad] = arten(strukturierteDaten(angaben));
  assert.equal(daten!["@type"], "Dataset");
  assert.equal(daten!.distribution.contentUrl, angaben.csv);
  assert.deepEqual(daten!.isBasedOn, angaben.quellenLinks);
  assert.equal(bild!.contentUrl, angaben.bild);
  assert.equal(pfad!.itemListElement[0].position, 1);
});

test("ohne entschiedene Lizenz wird keine behauptet", () => {
  assert.ok(!JSON.stringify(strukturierteDaten(angaben)).includes('"license"'));
  const [daten, bild] = arten(strukturierteDaten({ ...angaben, lizenz: "https://example.org/l" }));
  assert.equal(daten!.license, "https://example.org/l");
  assert.equal(bild!.license, "https://example.org/l");
});

test("JSON-LD kann das script-Element nicht beenden", () => {
  assert.ok(!jsonLd({ name: "</script>" }).includes("<"));
});

test("Sitemap nennt lastmod nur, wo ein Datum bekannt ist", () => {
  const xml = sitemapXml([{ adresse: "https://example.org/a/", geaendert: "2026-12-07" }, { adresse: "https://example.org/b/" }]);
  assert.match(xml, /a\/<\/loc><lastmod>2026-12-07<\/lastmod>/);
  assert.match(xml, /b\/<\/loc><\/url>/);
});
