"""
Ein Spieler mit allen Werten (0-99) aus der bestätigten Werteliste.

In Teil 1 wirken nur die Werte für Bewegung, Ball und Zweikampf.
Die anderen sind schon da und kommen in den späteren Teilen dazu.
"""

import math
import random

from feld import DT

# Alle Werte, gruppiert wie in der Werteliste
WERTE = {
    "athletik": ["antritt", "hoechstgeschwindigkeit", "wendigkeit", "kraft", "sprungkraft",
                 "gleichgewicht", "ausdauer", "erholung", "verletzungsanfaelligkeit"],
    "ball": ["fangen", "ballsicherheit", "pass_kurz", "pass_lang", "rollpass", "wurfkraft", "korbwurf"],
    "abwehr": ["zweikampf", "stellungsspiel", "passwege_lesen", "manndeckung"],
    "kopf": ["spieluebersicht", "antizipation", "entscheidung", "reaktion", "taktikverstaendnis",
             "kommunikation", "nervenstaerke", "konzentration", "disziplin"],
    "persoenlichkeit": ["drive", "teamgeist", "ego", "coachbarkeit", "fuehrung", "professionalitaet",
                        "temperament", "loyalitaet", "konstanz", "grosses_spiel"],
}

# Aktionen, die für die Ansicht gespeichert werden (Nummer = Platz in dieser Liste)
AKTIONEN = ["steht", "laeuft", "traegt", "wirft", "faengt", "zweikampf", "liegt", "jubelt"]


class Spieler:
    def __init__(self, name, nummer, team, groesse, gewicht, spannweite, werte):
        self.name = name
        self.nummer = nummer
        self.team = team            # wird vom Team gesetzt
        self.groesse = groesse      # Meter
        self.gewicht = gewicht      # kg
        self.spannweite = spannweite
        self.w = werte              # dict: Wertname -> 0..99

        # Zustand auf dem Feld
        self.x = self.y = 0.0
        self.vx = self.vy = 0.0
        self.blick = 0.0            # Blickrichtung in Radiant
        self.ziel = (0.0, 0.0)      # wohin er gerade will
        self.tempo_wunsch = 1.0     # 1 = Vollgas, 0.5 = locker
        self.aktion = "steht"
        self.aktion_bis = 0.0       # kurze Aktionen (werfen, fangen) dauern etwas
        self.liegt_bis = 0.0        # am Boden nach Zweikampf
        self.stolpert_bis = 0.0     # nach misslungenem Zweikampf langsamer
        self.zweikampf_pause_bis = 0.0

    # --- abgeleitete Fähigkeiten ---------------------------------------------
    def wert(self, name):
        return self.w[name] / 99.0

    def max_tempo(self, traegt_kugel):
        v = 6.0 + 3.0 * self.wert("hoechstgeschwindigkeit")    # 6 bis 9 m/s
        if traegt_kugel:
            v *= 0.88                                          # 2,5 kg Kugel bremst
        return v

    def beschleunigung(self):
        return 3.5 + 4.0 * self.wert("antritt")                 # m/s²

    def reichweite(self):
        """Wie weit er seitlich nach einer Kugel greifen kann."""
        return 0.55 + (self.spannweite - 1.6) * 0.5

    def fanghoehe(self):
        return self.groesse * 1.25 + 0.5 * self.wert("sprungkraft")

    def liegt(self, t):
        return t < self.liegt_bis

    # --- Bewegung -------------------------------------------------------------
    def bewegen(self, t, traegt_kugel):
        if self.liegt(t):
            self.vx = self.vy = 0.0
            return
        dx, dy = self.ziel[0] - self.x, self.ziel[1] - self.y
        dist = math.hypot(dx, dy)
        v_max = self.max_tempo(traegt_kugel) * self.tempo_wunsch
        if t < self.stolpert_bis:
            v_max *= 0.4
        # Kurz vor dem Ziel abbremsen statt drüberlaufen
        v_soll = min(v_max, dist * 2.0)
        if dist > 0.01:
            sx, sy = dx / dist * v_soll, dy / dist * v_soll
        else:
            sx = sy = 0.0
        # Geschwindigkeit ändert sich nur so schnell, wie es die Beschleunigung erlaubt.
        # Wendigkeit hilft bei Richtungswechseln.
        ax, ay = sx - self.vx, sy - self.vy
        a = math.hypot(ax, ay)
        a_max = self.beschleunigung() * (0.8 + 0.4 * self.wert("wendigkeit")) * DT
        if a > a_max:
            ax, ay = ax / a * a_max, ay / a * a_max
        self.vx += ax
        self.vy += ay
        self.x += self.vx * DT
        self.y += self.vy * DT
        # Grenzen der Zone (Spieler dürfen kurz neben das Feld)
        self.x = max(-6.0, min(56.0, self.x))
        self.y = max(-1.0, min(21.0, self.y))
        if math.hypot(self.vx, self.vy) > 0.5:
            self.blick = math.atan2(self.vy, self.vx)

    def tempo(self):
        return math.hypot(self.vx, self.vy)


def zufallswert(niveau, streuung=12):
    return int(max(1, min(99, random.gauss(niveau, streuung))))


def zufallsspieler(name, nummer, niveau):
    """Erfundener Testspieler. niveau = ungefähres Durchschnittskönnen (0-99)."""
    groesse = round(random.gauss(1.83, 0.07), 2)
    gewicht = round(random.gauss(82, 8) + (groesse - 1.83) * 60, 1)
    spannweite = round(groesse * random.gauss(1.03, 0.02), 2)
    werte = {}
    for gruppe in WERTE.values():
        for w in gruppe:
            werte[w] = zufallswert(niveau)
    return Spieler(name, nummer, None, groesse, gewicht, spannweite, werte)
