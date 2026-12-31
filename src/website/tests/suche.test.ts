import assert from "node:assert/strict";
import { test } from "node:test";

import { glatt, passt } from "../src/lib/suche.ts";

test("findet alle Wörter ohne Rücksicht auf Schreibweise", () => {
  const text = glatt("Körperverletzung: Staaten im Vergleich, Türkei, 100.000");
  assert.ok(passt("turkei KÖRPER", text));
  assert.ok(passt("", text));
  assert.ok(!passt("türkei raub", text));
});

test("Nummern treffen nur die Grafik mit dieser Nummer", () => {
  assert.ok(passt("3", "", "03") && passt("03", "", "03") && passt("8", "", "08a") && passt("08a", "", "08a"));
  assert.ok(!passt("3", "", "30") && !passt("10", "100.000", "03") && !passt("08b", "", "08a"));
});
