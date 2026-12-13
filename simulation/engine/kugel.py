"""
Die Kugel (Handbuch Kapitel 2): 2,5 kg, 25 cm, springt kaum, rollt nicht weit.
"""

import math

from feld import DT, KUGEL_RADIUS, SCHWERKRAFT

ROLLREIBUNG = 4.0        # m/s² Bremsung am Boden (Rasen)
ABPRALL = 0.15           # springt kaum


class Kugel:
    def __init__(self, x, y):
        self.x, self.y, self.z = x, y, KUGEL_RADIUS
        self.vx = self.vy = self.vz = 0.0
        self.traeger = None      # Spieler, der sie gerade hält
        self.zuletzt = None      # Spieler, der sie zuletzt berührt hat
        self.flug = 0            # Nummer des aktuellen Flugs (jeder Wurf/Abpraller = neuer Flug)
        self.wurf = None         # Infos zum aktuellen Wurf: dict(werfer, art, empfaenger)
        self.versucht = set()    # wer hat in diesem Flug schon zu fangen versucht

    def frei(self):
        return self.traeger is None

    def am_boden(self):
        return self.z <= KUGEL_RADIUS + 0.02

    def neuer_flug(self):
        self.flug += 1
        self.versucht = set()

    def schritt(self, t):
        if self.traeger is not None:
            s = self.traeger
            # Kugel liegt in den Händen, etwas vor dem Körper
            abstand = 0.35
            self.x = s.x + math.cos(s.blick) * abstand
            self.y = s.y + math.sin(s.blick) * abstand
            self.z = 0.35 if s.liegt(t) else 1.1
            self.vx, self.vy, self.vz = s.vx, s.vy, 0.0
            return

        # Freie Kugel: Schwerkraft, Boden, Rollen
        self.vz -= SCHWERKRAFT * DT
        self.x += self.vx * DT
        self.y += self.vy * DT
        self.z += self.vz * DT
        if self.z <= KUGEL_RADIUS:
            self.z = KUGEL_RADIUS
            if self.vz < -1.5:
                self.vz = -self.vz * ABPRALL
                self.vx *= 0.6      # beim Aufprall bremst der Rasen stark
                self.vy *= 0.6
            else:
                self.vz = 0.0
        if self.am_boden():
            v = math.hypot(self.vx, self.vy)
            if v > 0:
                neu = max(0.0, v - ROLLREIBUNG * DT)
                self.vx *= neu / v
                self.vy *= neu / v

    def landepunkt(self):
        """Wo kommt eine fliegende Kugel ungefähr am Boden an? (für Laufwege)"""
        if self.am_boden():
            # rollt noch ein Stück
            v = math.hypot(self.vx, self.vy)
            weg = v * v / (2 * ROLLREIBUNG) if v > 0 else 0
            if v > 0:
                return self.x + self.vx / v * weg, self.y + self.vy / v * weg
            return self.x, self.y
        # Zeit bis z = 1,2 m (Fanghöhe) auf dem Weg nach unten
        h = self.z - 1.2
        disk = self.vz * self.vz + 2 * SCHWERKRAFT * max(h, 0)
        t = (self.vz + math.sqrt(disk)) / SCHWERKRAFT
        return self.x + self.vx * t, self.y + self.vy * t
