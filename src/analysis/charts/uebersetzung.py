"""Englische Texte der Grafiken aus englisch.toml.

Die Grafikmodule schreiben nur Deutsch. In einem englischen Lauf (grafiken.py
--sprache en) ersetzt stil.py jeden Text, bevor er gemessen und gezeichnet wird.
Gezeichnet werden nur Grafiken, die in englisch.toml stehen. Fehlt darin ein Text,
bricht der Lauf ab und nennt ihn; so fällt auch auf, wenn sich der deutsche ändert.
"""
import re
import tomllib
from functools import lru_cache
from pathlib import Path

DATEI = Path(__file__).with_name("englisch.toml")
PLATZHALTER = re.compile(r"\{(\w+)\}")


class Woerterbuch:
    """Paare [deutsch, englisch]. `{a}` steht für einen eingesetzten Wert; ist er selbst
    ein bekannter Text, etwa ein Land, wird er mitübersetzt."""

    def __init__(self, paare):
        self.fest = {de: en for de, en in paare if not PLATZHALTER.search(de)}
        self.muster = []
        for de, en in paare:
            if namen := PLATZHALTER.findall(de):
                if set(namen) != set(PLATZHALTER.findall(en)):
                    raise SystemExit(f"englisch.toml: Platzhalter verschieden: {de!r}")
                teile = PLATZHALTER.split(de)  # abwechselnd Text und Name
                ausdruck = "".join(f"(?P<{x}>.+?)" if i % 2 else re.escape(x) for i, x in enumerate(teile))
                self.muster.append((re.compile(ausdruck, re.DOTALL), en))
        self.finde = lru_cache(maxsize=None)(self._finde)

    def _finde(self, text: str) -> str | None:
        """Übersetzung oder None"""
        if text in self.fest:
            return self.fest[text]
        for muster, en in self.muster:
            if m := muster.fullmatch(text):
                return PLATZHALTER.sub(lambda p: self._wert(m[p[1]]), en)
        return None

    def _wert(self, text: str) -> str:
        """eingesetzter Wert, auch eine Aufzählung wie „Kanada, Irland und Australien“"""
        teile = re.split(r"(, | und )", text)
        worte = [self.finde(x) for x in teile[::2]]
        if None in worte:
            return text
        return "".join(w + z.replace("und", "and") for w, z in zip(worte, [*teile[1::2], ""]))


@lru_cache
def _datei() -> dict:
    return tomllib.loads(DATEI.read_text(encoding="utf-8"))


def fuer(name: str) -> Woerterbuch | None:
    """Wörterbuch einer Grafik; None, wenn es sie nur auf Deutsch gibt"""
    eintrag = _datei()["grafik"].get(name)
    return eintrag and Woerterbuch([*eintrag["texte"], *_datei()["allgemein"]["texte"]])


def website(name: str) -> dict:
    """Adresse, Titel und Beschreibung für die englische Website"""
    return {feld: _datei()["grafik"][name][feld] for feld in ("adresse", "seitentitel", "beschreibung")}


def quelle(text: str) -> str:
    """Quellenzeile: nur unsere eigenen Wörter; amtliche Titel bleiben, damit man sie wiederfindet"""
    for de, en in _datei()["allgemein"]["quelle"]:
        text = text.replace(de, en)
    return text


def zahlen(text: str) -> str:
    """„12 %“ → “12%”"""
    return re.sub(r"(?<=\d) %", "%", text)
