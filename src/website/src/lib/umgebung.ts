/** Ansicht „alles“: auch Entwürfe, die nicht freigegeben sind (`dev`, `build:vorschau`) */
export const VORSCHAU = process.env.ENTWUERFE === "1";

/** Ansicht „wie veröffentlicht“: dazu die in grafiken.toml freigegebenen Grafiken,
 * dargestellt, als wären sie schon veröffentlicht (`dev:website`) */
export const VORGEMERKT = process.env.VORGEMERKT === "1";

/** Vor der Veröffentlichung: bricht bei fehlenden Pflichtangaben ab */
export const STRENG = process.env.STRENG === "1";

if (Number(VORSCHAU) + Number(VORGEMERKT) + Number(STRENG) > 1) {
  throw new Error("ENTWUERFE, VORGEMERKT und STRENG schließen sich aus");
}
