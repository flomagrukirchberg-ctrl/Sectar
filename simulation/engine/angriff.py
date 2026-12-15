"""Kombinierbare Vorlieben für die Bewertung von Angriffsoptionen."""

from dataclasses import dataclass, fields
import math

from feld import BREITE


@dataclass(frozen=True)
class Angriff:
    kurz: float = 0
    tiefe: float = 0
    breite: float = 0
    tempo: float = 0
    wechsel: float = 0
    rueckhalt: float = 0
    doppelpass: float = 0
    bogen: float = 0
    einzel: float = 0
    korb: float = 0
    ueberzahl: float = 0
    konter: float = 0


STILE = {
    "neutral": Angriff(),
    "tiki-taka": Angriff(kurz=1, doppelpass=0.8, rueckhalt=0.35),
    "blitz": Angriff(tempo=1, tiefe=0.55),
    "konter": Angriff(konter=1),
    "fluegel": Angriff(breite=1, wechsel=0.35),
    "zentrum": Angriff(breite=-1, kurz=0.35),
    "laufpaesse": Angriff(tiefe=1, tempo=0.3),
    "ballkontrolle": Angriff(rueckhalt=1, kurz=0.65, tempo=-0.35),
    "seitenwechsel": Angriff(wechsel=1, breite=0.6, bogen=0.25),
    "doppelpass": Angriff(doppelpass=1, kurz=0.65),
    "ueberzahl": Angriff(ueberzahl=1, kurz=0.35),
    "einzelaktionen": Angriff(einzel=1, breite=0.35),
    "bogenpaesse": Angriff(bogen=1, tiefe=0.35),
    "korbfokus": Angriff(korb=1, rueckhalt=0.35),
}
NEUTRAL = STILE["neutral"]


def mischen(*namen):
    """Stile addieren und jede Vorliebe auf den gleichen Wertebereich begrenzen."""
    profile = [STILE[name] for name in dict.fromkeys(namen)]
    return Angriff(**{
        f.name: max(-1, min(1, sum(getattr(stil, f.name) for stil in profile)))
        for f in fields(Angriff)
    })


def befolgen(s):
    """Disziplin und Taktikverständnis bestimmen den Einfluss der Vorgabe."""
    return 0.35 + 0.45 * s.wert("disziplin") + 0.20 * s.wert("taktikverstaendnis")


def seitlichkeit(y):
    return min(1, abs(y - BREITE / 2) / (BREITE / 2 - 1))


def tempo(stil, im_konter):
    return min(1.5, stil.tempo + stil.konter * im_konter)


def pass_bonus(stil, s, ziel, art, erfolg, rueckgabe, im_konter):
    dx = (ziel[0] - s.x) * s.team.richtung
    distanz = math.hypot(ziel[0] - s.x, ziel[1] - s.y)
    kurz = max(0, 1 - abs(distanz - 4.5) / 4.5) if art in ("pass", "rollpass") else 0
    tief = min(1, max(0, dx / 10)) if art == "steilpass" else 0
    quer = min(1, abs(ziel[1] - s.y) / BREITE * 1.7)
    if (ziel[1] - BREITE / 2) * (s.y - BREITE / 2) >= 0:
        quer = 0
    bonus = (11 * stil.kurz * kurz + 17 * stil.tiefe * tief
             + 5 * stil.breite * (2 * seitlichkeit(ziel[1]) - 1)
             + 20 * stil.wechsel * quer + 13 * stil.doppelpass * rueckgabe
             + 22 * stil.bogen * (art == "bogenpass")
             + (6 * tempo(stil, im_konter) + 8 * stil.konter * im_konter)
             * min(1, max(-1, dx / 8))
             + 6 * stil.rueckhalt * (2 * erfolg - 1))
    return bonus * befolgen(s) * erfolg


def lauf_bonus(stil, s, tr, ziel, im_konter):
    vor = (ziel[0] - tr.x) * s.team.richtung
    abstand = math.hypot(ziel[0] - tr.x, ziel[1] - tr.y)
    kurz = max(0, 1 - abs(abstand - 4.5) / 4.5)
    tiefe = min(1, max(-1, vor / 10))
    ruckraum = max(0, 1 - abs(vor + 4) / 5)
    bonus = (7 * stil.kurz * kurz + 7 * stil.tiefe * tiefe
             + (7 * stil.breite + 3 * stil.wechsel) * (2 * seitlichkeit(ziel[1]) - 1)
             + 5 * tempo(stil, im_konter) * tiefe + 7 * stil.rueckhalt * ruckraum
             + 4 * stil.einzel * min(1, abstand / 12))
    return bonus * befolgen(s)
