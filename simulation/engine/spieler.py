"""
Ein Spieler mit allen Werten (0-99).

Werteliste bestätigt am 13.12.2026: rund 80 Spielwerte in 9 Gruppen.
Alle Werte können später durch Training steigen und mit dem Alter sinken (Liga-Welt).
"""

import math
import random

from feld import DT, ENDZONE, LAENGE

WERTE = {
    "tricks": ["koerpertaeuschung", "uebersteiger", "drehung", "tempowechsel", "haken",
               "abschirmen", "handwechsel", "ballsicherheit"],
    "passen": ["pass_kurz", "pass_lang", "rollpass", "bogenpass", "steilpass", "direktpass",
               "pass_unter_druck", "pass_schwache_hand", "verdeckter_pass", "pass_timing"],
    "fangen": ["fangen_stand", "fangen_lauf", "fangen_sprung", "fangen_druck",
               "fangen_schwache_hand", "aufheben"],
    "abschluss": ["korbwurf", "korbwurf_druck", "korbwurf_distanz", "strecken"],
    "ohne_kugel": ["freilaufen", "laufweg_timing", "hinterlaufen", "luecken_erkennen", "ball_fordern"],
    "abwehr": ["umwerfen", "festhalten", "herausschlagen", "stellungsspiel", "manndeckung",
               "raumdeckung", "passwege_lesen", "abfangen", "abdraengen", "geduld", "absichern",
               "zurueckkommen", "tricks_erkennen"],
    "athletik": ["antritt", "hoechstgeschwindigkeit", "beschleunigung_drehung", "wendigkeit",
                 "gleichgewicht", "kraft", "sprungkraft", "wurfkraft", "ausdauer", "sprint_ausdauer",
                 "erholung", "robustheit"],
    "kopf": ["reaktionszeit", "spieluebersicht", "antizipation", "entscheidung", "taktikverstaendnis",
             "kreativitaet", "risikobereitschaft", "konzentration", "nervenstaerke", "disziplin",
             "kommunikation", "lernfaehigkeit"],
    "persoenlichkeit": ["drive", "teamgeist", "ego", "coachbarkeit", "fuehrung", "professionalitaet",
                        "temperament", "loyalitaet", "konstanz", "grosses_spiel"],
}
ALLE_WERTE = [w for gruppe in WERTE.values() for w in gruppe]
VERSTECKT = set(WERTE["persoenlichkeit"]) | {"robustheit"}

# Aktionen für die Ansicht (Nummer = Platz in der Liste)
AKTIONEN = ["steht", "laeuft", "traegt", "wirft", "faengt", "zweikampf", "liegt", "jubelt",
            "finte", "getaeuscht", "schlaegt"]

# Spielertypen: welche Werte bei diesem Typ höher sind (für erfundene Testspieler)
TYPEN = {
    "Spielmacher": ["pass_kurz", "pass_lang", "steilpass", "bogenpass", "direktpass", "pass_timing",
                    "spieluebersicht", "entscheidung", "kreativitaet", "verdeckter_pass", "kommunikation"],
    "Sprinter": ["antritt", "hoechstgeschwindigkeit", "wendigkeit", "haken", "tempowechsel",
                 "beschleunigung_drehung", "fangen_lauf", "laufweg_timing", "sprint_ausdauer"],
    "Techniker": ["koerpertaeuschung", "uebersteiger", "drehung", "handwechsel", "abschirmen",
                  "wendigkeit", "kreativitaet", "ballsicherheit", "fangen_schwache_hand"],
    "Kraftpaket": ["kraft", "umwerfen", "festhalten", "gleichgewicht", "ballsicherheit",
                   "abschirmen", "strecken", "fangen_druck", "robustheit"],
    "Abwehrchef": ["stellungsspiel", "raumdeckung", "manndeckung", "geduld", "absichern",
                   "passwege_lesen", "abfangen", "antizipation", "tricks_erkennen", "taktikverstaendnis"],
    "Allrounder": [],
}


class Spieler:
    def __init__(self, name, nummer, typ, groesse, gewicht, spannweite, starke_hand, alter, werte):
        self.name = name
        self.nummer = nummer
        self.typ = typ
        self.team = None
        # Körper
        self.groesse = groesse
        self.gewicht = gewicht
        self.spannweite = spannweite
        self.starke_hand = starke_hand     # "rechts", "links" oder "beide"
        self.alter = alter
        self.w = werte
        # Zustand (wirkt ab späteren Teilen: Ermüdung, Form, Moral)
        self.energie = 1.0
        self.form = 0.0
        self.moral = 0.0

        # auf dem Feld
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.blick = 0.0
        self.ziel = (0.0, 0.0)
        self.tempo_wunsch = 1.0
        self.aktion = "steht"
        self.aktion_bis = 0.0
        self.liegt_bis = 0.0
        self.stolpert_bis = 0.0
        self.zweikampf_pause_bis = 0.0
        self.naechste_entscheidung = 0.0
        self.plan = None           # aktueller Plan aus dem Denken (Text, für Protokoll/Ansicht)
        self.manoever = None       # laufender Trick
        self.getaeuscht_bis = 0.0  # fällt gerade auf eine Finte herein
        self.fordert_ball = False
        self.schaut_auf = None     # Punkt, den er im Blick behält (z. B. Verteidiger -> Träger)

    # ------------------------------------------------------------------
    def wert(self, name):
        return self.w[name] / 99.0

    def max_tempo(self, traegt_kugel=False):
        v = 6.2 + 3.0 * self.wert("hoechstgeschwindigkeit")
        if traegt_kugel:
            v *= 0.9
        return v

    def beschleunigung(self):
        return 3.5 + 4.0 * self.wert("antritt")

    def reaktion_sek(self):
        """Wie lange er braucht, um auf etwas Neues zu reagieren (0,12 bis 0,5 s)."""
        return 0.12 + 0.38 * (1 - self.wert("reaktionszeit"))

    def reichweite(self):
        return 0.55 + (self.spannweite - 1.6) * 0.5

    def fanghoehe(self):
        return self.groesse * 1.25 + 0.5 * self.wert("sprungkraft")

    def liegt(self, t):
        return t < self.liegt_bis

    def tempo(self):
        return math.hypot(self.vx, self.vy)

    # ------------------------------------------------------------------
    def bewegen(self, t, traegt_kugel):
        if self.liegt(t):
            self.vx = self.vy = 0.0
            return
        dx, dy = self.ziel[0] - self.x, self.ziel[1] - self.y
        dist = math.hypot(dx, dy)
        v_max = self.max_tempo(traegt_kugel) * self.tempo_wunsch
        if t < self.stolpert_bis:
            v_max *= 0.35
        if t < getattr(self, "festgehalten_bis", 0):
            v_max = min(v_max, 0.8)
        # Rückwärts und seitwärts ist man langsamer als vorwärts
        if dist > 0.01:
            cos_b = (dx * math.cos(self.blick) + dy * math.sin(self.blick)) / dist
            v_max *= 0.78 + 0.22 * cos_b if cos_b >= 0 else 0.78 + 0.27 * cos_b   # rückwärts ca. 51 %
        v_soll = min(v_max, dist * 2.5)
        sx, sy = (dx / dist * v_soll, dy / dist * v_soll) if dist > 0.01 else (0.0, 0.0)
        ax, ay = sx - self.vx, sy - self.vy
        a = math.hypot(ax, ay)
        # Richtungswechsel: Wendigkeit und Beschleunigung aus der Drehung helfen
        v_jetzt = self.tempo()
        wechsel = 0.0
        if v_jetzt > 1 and v_soll > 1:
            cos_w = (self.vx * sx + self.vy * sy) / (v_jetzt * v_soll)
            wechsel = (1 - cos_w) / 2               # 0 = gleiche Richtung, 1 = umdrehen
        kurve = 0.8 + 0.4 * self.wert("wendigkeit") * (1 - wechsel) + 0.4 * self.wert("beschleunigung_drehung") * wechsel
        a_max = self.beschleunigung() * kurve * DT
        if a > a_max:
            ax, ay = ax / a * a_max, ay / a * a_max
        self.vx += ax
        self.vy += ay
        self.x += self.vx * DT
        self.y += self.vy * DT
        self.x = max(-ENDZONE, min(LAENGE + ENDZONE, self.x))
        self.y = max(-1.5, min(13.5, self.y))
        # Körper drehen: zum Blickpunkt, sonst in Laufrichtung. Drehen braucht Zeit.
        if self.schaut_auf is not None:
            soll = math.atan2(self.schaut_auf[1] - self.y, self.schaut_auf[0] - self.x)
        elif dist < 1.5 and getattr(self, "kugel_pos", None) and not traegt_kugel:
            # Am Ziel angekommen / fast stehend: zur Kugel schauen
            soll = math.atan2(self.kugel_pos[1] - self.y, self.kugel_pos[0] - self.x)
        elif self.tempo() < 2.0 and dist > 0.3:
            # langsam/stehend: zuerst den Körper dorthin drehen, wo er hinwill
            soll = math.atan2(dy, dx)
        elif self.tempo() > 0.5:
            soll = math.atan2(self.vy, self.vx)
        else:
            soll = self.blick
        diff = (soll - self.blick + math.pi) % (2 * math.pi) - math.pi
        dreh_max = math.radians(300 + 300 * self.wert("wendigkeit")) * DT
        self.blick += max(-dreh_max, min(dreh_max, diff))


def _wert(basis, streuung=11):
    return int(max(1, min(99, round(random.gauss(basis, streuung)))))


def zufallsspieler(name, nummer, niveau, typ=None):
    """Erfundener Testspieler. niveau = Durchschnittskönnen (0-99), typ = Spielertyp."""
    typ = typ or random.choice(list(TYPEN))
    groesse = round(random.gauss(1.83, 0.06), 2)
    if typ == "Kraftpaket":
        groesse += 0.04
    if typ == "Sprinter":
        groesse -= 0.03
    gewicht = round(random.gauss(80, 6) + (groesse - 1.83) * 70 + (10 if typ == "Kraftpaket" else 0), 1)
    spannweite = round(groesse * random.gauss(1.03, 0.02), 2)
    hand = random.choices(["rechts", "links", "beide"], weights=[80, 17, 3])[0]
    werte = {}
    for w in ALLE_WERTE:
        basis = niveau + (12 if w in TYPEN[typ] else 0) - (4 if TYPEN[typ] else 0)
        werte[w] = _wert(basis)
    # Körper passt zu den Werten: Schwere sind kräftiger, Leichte schneller
    werte["kraft"] = _wert(werte["kraft"] + (gewicht - 82) * 0.8, 4)
    werte["hoechstgeschwindigkeit"] = _wert(werte["hoechstgeschwindigkeit"] - (gewicht - 82) * 0.4, 4)
    return Spieler(name, nummer, typ, groesse, gewicht, spannweite, hand, random.randint(19, 33), werte)
