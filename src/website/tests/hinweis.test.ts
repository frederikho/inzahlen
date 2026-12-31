import assert from "node:assert/strict";
import { test } from "node:test";

import { zerlege } from "../src/lib/hinweis.ts";

test("Hinweise: Verweise auf Grafiken werden erkannt", () => {
  assert.deepEqual(zerlege("Etwa [Einkommen](grafik:lohn-1) (nur Vollzeit)."), [
    { text: "Etwa " },
    { text: "Einkommen", slug: "lohn-1" },
    { text: " (nur Vollzeit)." },
  ]);
  assert.deepEqual(zerlege("Ohne [Verweis] (hier)."), [{ text: "Ohne [Verweis] (hier)." }]);
});
