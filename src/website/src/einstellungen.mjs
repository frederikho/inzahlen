// Alles, was sich ändern kann, ohne dass Code angefasst werden muss.

// Ansicht „wie veröffentlicht“: beide Seiten laufen lokal und verweisen aufeinander
const LOKAL = process.env.VORGEMERKT === "1";

/** Jede Sprache hat ihre eigene Domain. Die erste ist die Hauptsprache. */
const ONLINE = { de: "https://inzahlen.org", en: "https://infigures.org" };

/** Ziel der Links zur jeweils anderen Sprache */
export const DOMAINS = LOKAL ? { de: "http://localhost:4322", en: "http://localhost:4323" } : ONLINE;

/**
 * Sprachen dieses Baus; die erste liegt ohne Vorsilbe unter "/", weitere (nur in
 * der lokalen Ansicht „alles“) unter "/<sprache>/". Veröffentlicht wird je Sprache
 * ein eigener Bau: npm run build und npm run build:englisch
 * @type {string[]}
 */
export const SPRACHEN = (process.env.SPRACHEN ?? "de").split(",");

/** Adresse dieses Baus */
export const DOMAIN = ONLINE[/** @type {keyof typeof ONLINE} */ (SPRACHEN[0])];

/** Sprachumschalter und hreflang zur anderen Domain, erst wenn beide online sind */
export const BEIDE_DOMAINS = LOKAL || process.env.BEIDE_DOMAINS === "1";

/**
 * Newsletter: Zieladresse des Anmeldeformulars aus Brevo, also das "action" im
 * HTML-Einbettungscode (https://….sibforms.com/…serve/…). Solange null, gibt es
 * die Anmeldung nur in der Vorschau, ohne zu senden. Die Adresse ist kein
 * Geheimnis, sie steht im Quelltext der Seite.
 * @type {string | null}
 */
export const NEWSLETTER_FORMULAR =
  process.env.NEWSLETTER_FORMULAR ||
  "https://80761a85.sibforms.com/v2/serve/MUIFABKk7syESSVTHYyC7HXCWcjgRsKY1YNwgAZhkLFSeE5VE0qRnyVTZhHMqroLphKLDA-Ep_sk-YCL2EUUFWLPBFdk5r4kstq0KSG7y9R1THHSoO0R-Q93HzGIm_dd79KQNt2qCBEUvN-DxTDWXziqNtdHAB22eq0QSwAzvMhZU2BpJrznClnHcLKX5uhxTNXmTaIZbqVYQrjAVQ==";

/**
 * Suchhilfe: Adresse der Funktion in AWS (Code privat, nicht Teil dieses
 * Repositorys). Sie ist kein Geheimnis. Bei null erscheint keine Suchhilfe.
 * @type {string | null}
 */
export const SUCHHILFE = "https://lmprxzbhrvjkwlpbmfwhc53uye0hvkux.lambda-url.eu-central-1.on.aws/";

/**
 * Feedbackformular: Adresse der Funktion, die Nachrichten per E-Mail zustellt
 * (dieselbe wie bei der Suchhilfe). Bei null gibt es kein Formular.
 * @type {string | null}
 */
export const FEEDBACK = SUCHHILFE;

/**
 * Reichweitenmessung mit GoatCounter: Zähladresse. Das Skript liegt als Kopie in
 * public/count.js. Bei null und in der Vorschau wird nicht gezählt.
 * @type {string | null}
 */
export const GOATCOUNTER = "https://inzahlen.goatcounter.com/count";

/** Logo: "kreise-a", "kreise-b" oder "wellen" (Entwürfe in img/) */
export const LOGO = /** @type {"kreise-a" | "kreise-b" | "wellen"} */ ("kreise-b");

/**
 * Lizenz unserer Grafiken und Texte (siehe LICENSE im Projektordner)
 * @type {{ name: string, url: Record<"de" | "en", string> } | null}
 */
export const GRAFIK_LIZENZ = {
  name: "CC BY 4.0",
  url: {
    de: "https://creativecommons.org/licenses/by/4.0/deed.de",
    en: "https://creativecommons.org/licenses/by/4.0/deed.en",
  },
};

/**
 * Adresse des öffentlichen Repositorys, sobald es öffentlich ist
 * @type {string | null}
 */
export const REPOSITORY = "https://github.com/frederikho/inzahlen";
