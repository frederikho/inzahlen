import assert from "node:assert/strict";
import test from "node:test";

import { setzeAnbieterEin } from "../src/lib/anbieter.ts";

const HTML = "<p>[[ANBIETER]]</p><p>[[ANBIETER_NAME]], wie oben</p>";

test("Name und Anschrift werden eingesetzt und maskiert", () => {
  for (const roh of ["A & B|Weg 1|00000 Ort", "A & B\nWeg 1\r\n00000 Ort\n"]) {
    assert.equal(
      setzeAnbieterEin(HTML, roh, true),
      "<p>A &amp; B<br>Weg 1<br>00000 Ort</p><p>A &amp; B, wie oben</p>",
    );
  }
});

test("Fehlende oder unvollständige Angaben brechen den strengen Bau ab", () => {
  for (const roh of [undefined, "", "Nur Name", "Name|Ort"]) {
    assert.throws(() => setzeAnbieterEin(HTML, roh, true), /ANBIETER/);
    assert.match(setzeAnbieterEin(HTML, roh, false), /beim Veröffentlichen eingesetzt/);
  }
});

test("Seiten ohne Platzhalter bleiben unverändert", () => {
  assert.equal(setzeAnbieterEin("<p>x</p>", undefined, true), "<p>x</p>");
});
