import assert from "node:assert/strict";
import { test } from "node:test";

import { verwandte, type Kandidat } from "../src/lib/verwandt.ts";

const k = (slug: string, thema: string, mehr: Partial<Kandidat> = {}): Kandidat => ({
  slug,
  thema,
  bereich: "x",
  verwandt: [],
  worte: [],
  ...mehr,
});
const slugs = (slug: string, alle: Kandidat[], n?: number) => verwandte(slug, alle, n).map((g) => g.slug);

test("Verknüpfungen von Hand stehen vorn und gelten in beide Richtungen", () => {
  const alle = [k("a", "1"), k("b", "1"), k("c", "2", { verwandt: ["a"] }), k("d", "1")];
  assert.deepEqual(slugs("a", alle), ["c", "b", "d"]);
  assert.deepEqual(slugs("c", alle, 1), ["a"]);
});

test("alle Verknüpfungen von Hand erscheinen, ohne Dopplung", () => {
  const alle = [k("a", "1", { verwandt: ["d", "b"] }), k("b", "1", { verwandt: ["a"] }), k("c", "1"), k("d", "2")];
  assert.deepEqual(slugs("a", alle, 1), ["d", "b"]);
});

test("Thema zählt vor gemeinsamen Wörtern, dann die Nähe im Katalog", () => {
  const alle = [
    k("fern", "1"),
    k("raub", "2", { worte: ["Raub"] }),
    k("nah", "1"),
    k("a", "1", { worte: ["Raub"] }),
    k("anderes", "2"),
  ];
  assert.deepEqual(slugs("a", alle, 4), ["nah", "fern", "raub", "anderes"]);
});

test("andere Bereiche nur von Hand; noch nicht veröffentlichte Ziele fehlen still", () => {
  const alle = [k("a", "1", { verwandt: ["unveroeffentlicht"] }), k("b", "9", { bereich: "y" })];
  assert.deepEqual(slugs("a", alle), []);
});
