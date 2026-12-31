// Newsletter-Anmeldung: wann es sie gibt und wohin das Formular sendet.
import { NEWSLETTER_FORMULAR } from "../einstellungen.mjs";
import { VORSCHAU } from "./umgebung";

const ZIEL = /^https:\/\/[a-z0-9-]+\.sibforms\.com\/(v2\/)?serve\/[\w-]+={0,2}$/i;

if (NEWSLETTER_FORMULAR !== null && !ZIEL.test(NEWSLETTER_FORMULAR)) {
  throw new Error(`NEWSLETTER_FORMULAR ist keine Brevo-Formularadresse: ${NEWSLETTER_FORMULAR}`);
}

export const newsletterZiel = NEWSLETTER_FORMULAR;

/** Ohne Zieladresse erscheint die Anmeldung nur in der Vorschau */
export const NEWSLETTER = NEWSLETTER_FORMULAR !== null || VORSCHAU;
