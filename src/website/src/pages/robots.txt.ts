import type { APIRoute } from "astro";

import { VORSCHAU } from "../lib/umgebung";

export const GET: APIRoute = ({ site }) =>
  new Response(
    VORSCHAU
      ? "User-agent: *\nDisallow: /\n"
      : `User-agent: *\nAllow: /\n\nSitemap: ${new URL("/sitemap.xml", site).href}\n`,
  );
