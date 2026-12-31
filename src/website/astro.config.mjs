import { defineConfig } from "astro/config";

import { redaktion, seitenlisteAuffrischen } from "./redaktion.mjs";
import { DOMAIN } from "./src/einstellungen.mjs";

export default defineConfig({
  site: DOMAIN,
  devToolbar: { enabled: false },
  vite: {
    plugins: [
      seitenlisteAuffrischen(import.meta.dirname),
      ...(process.env.ENTWUERFE === "1" ? [redaktion(import.meta.dirname)] : []),
    ],
    // eigener Zwischenspeicher, damit beide Ansichten gleichzeitig laufen können
    cacheDir: process.env.VORGEMERKT === "1" ? "node_modules/.vite-website" : "node_modules/.vite",
    // Unter WSL melden Windows-Laufwerke keine Dateiänderungen, deshalb wird
    // regelmäßig nachgesehen. Mit der Voreinstellung (alle 0,1 s) blockiert das
    // die langsamen Laufwerke: Der erste Seitenaufbau dauerte Minuten.
    server: {
      watch: {
        usePolling: process.cwd().startsWith("/mnt/"),
        interval: 1000,
        binaryInterval: 3000,
        ignored: ["**/dist/**", "**/dist-vorschau/**", "**/dist-englisch/**", "**/.astro/**"],
      },
    },
  },
});
