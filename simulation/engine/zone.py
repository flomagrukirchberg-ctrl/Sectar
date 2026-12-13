"""
Eine Zone für eine Runde spielen (Teil 1 der neuen Simulation).

Ablauf pro Schritt (20 Schritte pro Sekunde):
  1. Jeder Spieler entscheidet, wohin er läuft und was er tut (Teil 1: einfache Faustregeln).
  2. Spieler bewegen sich, die Kugel fliegt/rollt.
  3. Fangen, Aufheben, Zweikämpfe.
  4. Regeln prüfen: Treffer, Endzone, Aus, Zeit.
  5. Alles wird für die Ansicht gespeichert.

Noch NICHT in Teil 1: echtes Denken (Teil 2), Trainer/Aufstellung (Teil 3),
Ermüdung/Wechsel/Kapitän (Teil 4), Fouls, Nachspielzeit.
"""

import math
import random

from feld import (BREITE, DT, KORB_HOEHE, KORB_RADIUS, KUGEL_RADIUS, LAENGE, SCHWERKRAFT,
                  abstand_zur_linie, korb, ziellinie)
from kugel import Kugel
from spieler import AKTIONEN

RUNDENZEIT = 300.0
JUBEL_ZEIT = 3.0       # nach einem Treffer läuft die Aufzeichnung noch kurz weiter


class Team:
    def __init__(self, name, farbe, richtung, spieler):
        self.name = name
        self.farbe = farbe
        self.richtung = richtung    # +1 greift nach rechts an, -1 nach links
        self.spieler = spieler
        for s in spieler:
            s.team = self


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pos(s):
    return (s.x, s.y)


def abstand_punkt_strecke(p, a, b):
    """Kürzester Abstand von Punkt p zur Strecke a-b (für freie Passwege)."""
    ax, ay = b[0] - a[0], b[1] - a[1]
    l2 = ax * ax + ay * ay
    if l2 == 0:
        return dist(p, a)
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / l2))
    return dist(p, (a[0] + t * ax, a[1] + t * ay))


class Zone:
    def __init__(self, team_a, team_b, kugel_x=LAENGE / 2, kugel_y=BREITE / 2,
                 zonenart="aussen", dauer=RUNDENZEIT):
        self.teams = [team_a, team_b]
        self.alle = team_a.spieler + team_b.spieler
        self.kugel = Kugel(kugel_x, kugel_y)
        self.zonenart = zonenart
        self.dauer = dauer
        self.t = 0.0
        self.protokoll = []           # (zeit, text)
        self.frames = []              # Aufzeichnung für die Ansicht
        self.ergebnis = None          # "linie", "korb", "endzone", "zeit"
        self.punkte = {team_a.name: 0, team_b.name: 0}
        self.ende_bei = None
        self.ruhend_fuer = None       # Team, das nach Aus einwerfen darf
        self.statistik = {"paesse": 0, "angekommen": 0, "abgefangen": 0, "verloren": 0,
                          "zweikaempfe": 0, "umgeworfen": 0, "fumbles": 0, "aus": 0, "korbwuerfe": 0}
        self._aufstellen()

    # ------------------------------------------------------------------
    # Hilfen
    # ------------------------------------------------------------------
    def log(self, text):
        self.protokoll.append((self.t, text))

    def gegner(self, team):
        return self.teams[1] if team is self.teams[0] else self.teams[0]

    def besitz(self):
        """Welches Team hat die Kugel? (None = freie Kugel)"""
        k = self.kugel
        if k.traeger is not None:
            return k.traeger.team
        return None

    def name(self, s):
        return f"{s.team.name} Nr. {s.nummer}"

    # ------------------------------------------------------------------
    # Start: Wettlauf zur Kugel (Handbuch 4.3)
    # ------------------------------------------------------------------
    def _aufstellen(self):
        k = self.kugel
        for team in self.teams:
            n = len(team.spieler)
            for i, s in enumerate(team.spieler):
                # jedes Team auf seiner eigenen Seite, mindestens 5 m von der Kugel weg
                x = k.x - team.richtung * (5.0 + random.uniform(0, 4))
                # liegt die Kugel nah an der Linie: notfalls in der eigenen Endzone
                x = max(-5.5, min(55.5, x))
                y = BREITE * (i + 1) / (n + 1) + random.uniform(-1, 1)
                s.x, s.y = x, y
                s.blick = 0.0 if team.richtung == 1 else math.pi

    # ------------------------------------------------------------------
    # Hauptschleife
    # ------------------------------------------------------------------
    def spielen(self):
        self.log("Anpfiff")
        self._aufzeichnen()
        while True:
            self.t = round(self.t + DT, 4)
            if self.ende_bei is None:
                self._entscheiden()
            else:
                self._jubeln()
            for s in self.alle:
                s.bewegen(self.t, s is self.kugel.traeger)
            self._koerper_trennen()
            self.kugel.schritt(self.t)
            if self.ende_bei is None:
                self._kugel_kontakte()
                self._zweikaempfe()
                self._regeln_pruefen()
                if self.t >= self.dauer and self.ende_bei is None:
                    self.ergebnis = "zeit"
                    self.log(f"Zeit abgelaufen, Kugel bleibt bei x = {self.kugel.x:.1f} m liegen")
                    self.ende_bei = self.t
            self._aktionen_setzen()
            self._aufzeichnen()
            if self.ende_bei is not None and self.t >= self.ende_bei + (JUBEL_ZEIT if self.ergebnis in ("linie", "korb") else 1.0):
                break
        return self.ergebnis

    # ------------------------------------------------------------------
    # 1. Entscheidungen (Teil 1: Faustregeln, in Teil 2 echtes Denken)
    # ------------------------------------------------------------------
    def _entscheiden(self):
        k = self.kugel
        team_besitz = self.besitz()
        for s in self.alle:
            s.tempo_wunsch = 1.0

        if self.ruhend_fuer is not None:
            self._nach_aus_verhalten()
            return

        if team_besitz is None:
            self._freie_kugel_verhalten()
            return

        angriff = team_besitz
        abwehr = self.gegner(angriff)
        traeger = k.traeger
        self._traeger_verhalten(traeger)
        self._unterstuetzer_verhalten(angriff, traeger)
        self._abwehr_verhalten(abwehr, angriff, traeger)

    def _traeger_verhalten(self, s):
        t = self.t
        r = s.team.richtung
        gegner = self.gegner(s.team).spieler
        if s.liegt(t):
            # Liegt er am Boden, darf ihn niemand angreifen (wehrlos). Er kann aber passen.
            if random.random() < 0.15:
                self._pass_versuchen(s, unter_druck=True)
            return

        # Grundrichtung: zur gegnerischen Linie; Gegnern ausweichen
        zx, zy = ziellinie(r) + r * 2.0, s.y
        ax, ay = zx - s.x, zy - s.y
        laenge = math.hypot(ax, ay) or 1.0
        ax, ay = ax / laenge, ay / laenge
        druck = 99.0
        for g in gegner:
            if g.liegt(t):
                continue
            d = dist(pos(s), pos(g))
            druck = min(druck, d)
            if d < 7.0:
                # wegdrücken, je näher desto stärker
                gx, gy = (s.x - g.x) / (d or 0.1), (s.y - g.y) / (d or 0.1)
                staerke = (7.0 - d) / 7.0 * 1.6
                ax += gx * staerke
                ay += gy * staerke
        # nicht ins Seitenaus laufen
        if s.y < 2.0:
            ax, ay = ax, ay + (2.0 - s.y)
        if s.y > BREITE - 2.0:
            ax, ay = ax, ay - (s.y - (BREITE - 2.0))
        laenge = math.hypot(ax, ay) or 1.0
        ax, ay = ax / laenge, ay / laenge
        # Nicht weit zurücklaufen: höchstens leicht nach hinten ausweichen
        if ax * r < -0.3:
            ax = -0.3 * r
            ay = math.copysign(math.sqrt(1 - 0.09), ay if ay != 0 else 1)
        s.ziel = (s.x + ax * 5.0, s.y + ay * 5.0)

        # Alle 0,25 s überlegt er: Pass oder Korbwurf?
        if int(round(t / DT)) % 5 != 0:
            return
        bis_linie = abstand_zur_linie(s.x, r)
        if 3.0 < bis_linie < 12.0 and druck < 3.0 and random.random() < 0.03:
            self._korbwurf(s)
            return
        if bis_linie > 1.5:
            self._pass_versuchen(s, unter_druck=druck < 3.0)

    def _pass_versuchen(self, s, unter_druck):
        r = s.team.richtung
        gegner = [g for g in self.gegner(s.team).spieler if not g.liegt(self.t)]
        beste, beste_wert = None, -99.0
        max_weite = 8.0 + 7.0 * s.wert("wurfkraft")              # 8 bis 15 m (Handbuch 2.6)
        for m in s.team.spieler:
            if m is s or m.liegt(self.t):
                continue
            d = dist(pos(s), pos(m))
            if d < 2.5 or d > max_weite:
                continue
            frei = min([dist(pos(m), pos(g)) for g in gegner] or [99])
            weg = min([abstand_punkt_strecke(pos(g), pos(s), pos(m)) for g in gegner] or [99])
            if weg < 1.2 + d * 0.06:
                continue                                       # Passweg zu
            gewinn = (m.x - s.x) * r                            # Raumgewinn Richtung Linie
            wert = gewinn * 0.6 + min(frei, 6.0) - d * 0.15
            if wert > beste_wert:
                beste, beste_wert = m, wert
        if beste is None:
            return
        if unter_druck and beste_wert > -2.0:
            self._passen(s, beste)
        elif beste_wert > 6.0 and random.random() < 0.08:
            self._passen(s, beste)

    def _passen(self, s, m):
        k = self.kugel
        d = dist(pos(s), pos(m))
        rollen = d < 7.0 and random.random() < 0.2
        # Flugzeit schätzen und Empfänger vorhalten (dort, wo er gleich sein wird)
        flugzeit = 0.35 + d / 13.0 if not rollen else d / 6.0
        zx, zy = m.x + m.vx * flugzeit, m.y + m.vy * flugzeit
        # Ungenauigkeit: je schlechter und je weiter, desto mehr Streuung
        genau = s.wert("rollpass") if rollen else (s.wert("pass_kurz") if d < 8 else s.wert("pass_lang"))
        streuung = 0.2 + d * (0.10 - 0.08 * genau)
        zx += random.gauss(0, streuung)
        zy += random.gauss(0, streuung)
        d2 = math.hypot(zx - s.x, zy - s.y) or 0.1
        k.traeger = None
        k.neuer_flug()
        k.versucht.add(s)
        k.wurf = {"werfer": s, "art": "rollpass" if rollen else "pass", "empfaenger": m, "von": pos(s), "zeit": self.t}
        k.x, k.y = s.x, s.y       # Kugel verlässt die Hand dort, wo der Spieler steht
        if rollen:
            v = math.sqrt(2 * 4.0 * d2) + 0.5
            k.vx, k.vy = (zx - s.x) / d2 * v, (zy - s.y) / d2 * v
            k.z, k.vz = KUGEL_RADIUS, 0.0
        else:
            k.z = 1.5
            k.vx, k.vy = (zx - s.x) / flugzeit, (zy - s.y) / flugzeit
            k.vz = (1.2 - k.z + 0.5 * SCHWERKRAFT * flugzeit ** 2) / flugzeit
        s.aktion, s.aktion_bis = "wirft", self.t + 0.4
        self.statistik["paesse"] += 1
        art = "Rollpass" if rollen else "Pass"
        self.log(f"{art} {self.name(s)} auf Nr. {m.nummer} ({d:.0f} m)")

    def _korbwurf(self, s):
        k = self.kugel
        kx, ky = korb(s.team.richtung)
        d = math.hypot(kx - s.x, ky - s.y)
        flugzeit = 0.7 + d / 14.0
        streuung = 0.12 + d * 0.035 * (1.25 - s.wert("korbwurf"))
        zx, zy = kx + random.gauss(0, streuung), ky + random.gauss(0, streuung)
        k.traeger = None
        k.neuer_flug()
        k.versucht.add(s)
        k.wurf = {"werfer": s, "art": "korb", "empfaenger": None, "von": pos(s), "zeit": self.t}
        k.x, k.y = s.x, s.y
        k.z = 1.8
        k.vx, k.vy = (zx - s.x) / flugzeit, (zy - s.y) / flugzeit
        k.vz = (KORB_HOEHE + 0.05 - k.z + 0.5 * SCHWERKRAFT * flugzeit ** 2) / flugzeit
        s.aktion, s.aktion_bis = "wirft", self.t + 0.5
        self.statistik["korbwuerfe"] += 1
        self.log(f"KORBWURF {self.name(s)} aus {d:.0f} m")

    def _unterstuetzer_verhalten(self, team, traeger):
        """Mitspieler ohne Kugel: anbieten, freilaufen, Richtung Endzone."""
        r = team.richtung
        andere = [m for m in team.spieler if m is not traeger]
        k = self.kugel
        # Fliegt gerade ein Pass auf ihn? Dann zur Kugel.
        if k.frei() and k.wurf and k.wurf.get("empfaenger") in andere:
            e = k.wurf["empfaenger"]
            e.ziel = k.landepunkt()
        # Jeder Mitspieler bekommt eine eigene "Bahn" quer über die Zone
        bahnen = [BREITE * (i + 1) / (len(andere) + 1) for i in range(len(andere))]
        gegner = self.gegner(team).spieler
        for i, m in enumerate(sorted(andere, key=lambda m: m.y)):
            if k.frei() and k.wurf and k.wurf.get("empfaenger") is m:
                continue
            vor = 5.0 + 4.0 * (i % 2) + random.uniform(-0.5, 0.5)
            zx = traeger.x + r * vor
            linie = ziellinie(r)
            zx = min(zx, linie + 3.0) if r == 1 else max(zx, linie - 3.0)
            zy = bahnen[i]
            # vom nächsten Gegner weg
            g = min(gegner, key=lambda g: dist(pos(g), pos(m)))
            dg = dist(pos(g), pos(m))
            if dg < 3.0:
                zy += (m.y - g.y) / (dg or 0.1) * 2.0
            m.ziel = (zx, max(1.0, min(BREITE - 1.0, zy)))
            m.tempo_wunsch = 0.85

    def _abwehr_verhalten(self, abwehr, angriff, traeger):
        """Abwehr: immer zwischen Gegner und eigener Linie bleiben ("torseitig").

        - Ein Verteidiger, der schon vor dem Träger steht, greift ihn an.
        - Wer hinter dem Träger ist, läuft auf einem Abfangweg zurück vor ihn.
        - Die anderen decken Angreifer, torseitig versetzt.
        """
        ra = angriff.richtung                     # in diese Richtung will der Angriff
        verfuegbar = [d for d in abwehr.spieler if not d.liegt(self.t)]
        if not verfuegbar:
            return
        k = self.kugel

        def vor_ihm(d, a):
            """Wie weit steht Verteidiger d zwischen Angreifer a und der Linie? (positiv = gut)"""
            return (d.x - a.x) * ra

        # Angreifer: wer steht vor dem Träger und ist am nächsten?
        vorne = [d for d in verfuegbar if vor_ihm(d, traeger) > -1.5]
        if vorne:
            jaeger = min(vorne, key=lambda d: dist(pos(d), pos(traeger)))
        else:
            jaeger = min(verfuegbar, key=lambda d: dist(pos(d), pos(traeger)))
        if traeger.liegt(self.t):
            # Liegender Träger ist wehrlos und darf nicht angegriffen werden: davor stellen
            jaeger.ziel = (traeger.x + ra * 2.0, traeger.y)
        elif vor_ihm(jaeger, traeger) > -0.5:
            # Er steht vor dem Träger: zwischen Träger und Linie bleiben, seitlich spiegeln,
            # und zupacken, wenn der Träger auf ihn zukommt.
            kommt = (traeger.vx * ra) > 1.0
            luecke = 0.8 if kommt else 2.5
            jaeger.ziel = (traeger.x + ra * luecke + traeger.vx * 0.3, traeger.y + traeger.vy * 0.3)
        else:
            # Er ist hinter dem Träger: auf dem schnellsten Weg wieder vor ihn kommen
            px, py = self._abfangpunkt(jaeger, traeger)
            jaeger.ziel = (px + ra * 3.0, py)

        # Die anderen decken je einen Angreifer, torseitig
        rest = [d for d in verfuegbar if d is not jaeger]
        gegenspieler = [a for a in angriff.spieler if a is not traeger]
        gegenspieler.sort(key=lambda a: abstand_zur_linie(a.x, ra))
        for a in gegenspieler:
            if not rest:
                break
            d = min(rest, key=lambda d: dist(pos(d), pos(a)))
            rest.remove(d)
            versatz = 1.0 + 2.0 * (1 - d.wert("manndeckung"))
            d.ziel = (a.x + ra * versatz, a.y + (traeger.y - a.y) * 0.2)
        # Wer übrig ist, sichert ab: einige Meter vor dem Träger
        for d in rest:
            d.ziel = (traeger.x + ra * 7.0, (traeger.y + BREITE / 2) / 2)

        # Fliegt ein Pass: nächster Verteidiger geht zur Kugel
        if k.frei() and k.wurf and k.wurf.get("art") in ("pass", "rollpass"):
            lp = k.landepunkt()
            d = min(verfuegbar, key=lambda d: dist(pos(d), lp))
            d.ziel = lp

    def _abfangpunkt(self, d, ziel):
        """Wo kann Verteidiger d den laufenden Gegner frühestens erreichen?
        Geht in Schritten von 0,1 s in die Zukunft, bis d rechtzeitig dort sein kann."""
        v = d.max_tempo(False)
        for i in range(1, 41):
            zeit = i * 0.1
            px, py = ziel.x + ziel.vx * zeit, ziel.y + ziel.vy * zeit
            if math.hypot(px - d.x, py - d.y) / v <= zeit:
                return px, py
        return ziel.x + ziel.vx * 4.0, ziel.y + ziel.vy * 4.0

    def _freie_kugel_verhalten(self):
        k = self.kugel
        ziel = k.landepunkt()
        for team in self.teams:
            freie = [s for s in team.spieler if not s.liegt(self.t)]
            freie.sort(key=lambda s: dist(pos(s), ziel))
            for i, s in enumerate(freie):
                if i < 2:
                    s.ziel = ziel
                else:
                    # zwischen Kugel und eigener Linie absichern
                    eigene = ziellinie(-team.richtung)
                    s.ziel = ((ziel[0] * 2 + eigene) / 3, s.y)
                    s.tempo_wunsch = 0.7

    def _nach_aus_verhalten(self):
        """Nach Aus: ein Spieler holt die Kugel, Gegner halten 3 m Abstand."""
        k = self.kugel
        team = self.ruhend_fuer
        holer = min([s for s in team.spieler if not s.liegt(self.t)], key=lambda s: dist(pos(s), (k.x, k.y)))
        holer.ziel = (k.x, k.y)
        for s in team.spieler:
            if s is not holer:
                s.ziel = (k.x + team.richtung * 6, s.y)
                s.tempo_wunsch = 0.6
        for g in self.gegner(team).spieler:
            d = dist(pos(g), (k.x, k.y))
            if d < 3.5:
                g.ziel = (k.x + (g.x - k.x) / (d or 0.1) * 4.0, k.y + (g.y - k.y) / (d or 0.1) * 4.0)
            else:
                g.ziel = (g.x, g.y)

    def _jubeln(self):
        for s in self.alle:
            s.ziel = (s.x, s.y)
            s.tempo_wunsch = 0.3

    def _koerper_trennen(self):
        """Zwei Spieler können nicht am selben Ort stehen: Wer zu nah ist, wird auseinandergeschoben.
        So kann ein Verteidiger dem Träger wirklich den Weg versperren."""
        mindest = 0.6
        for i, a in enumerate(self.alle):
            for b in self.alle[i + 1:]:
                dx, dy = b.x - a.x, b.y - a.y
                d = math.hypot(dx, dy)
                if 0 < d < mindest:
                    schub = (mindest - d) / 2
                    # der Schwerere wird weniger weggeschoben
                    anteil_a = b.gewicht / (a.gewicht + b.gewicht)
                    a.x -= dx / d * schub * 2 * anteil_a
                    a.y -= dy / d * schub * 2 * anteil_a
                    b.x += dx / d * schub * 2 * (1 - anteil_a)
                    b.y += dy / d * schub * 2 * (1 - anteil_a)

    # ------------------------------------------------------------------
    # 3. Kugel fangen / aufheben
    # ------------------------------------------------------------------
    def _kugel_kontakte(self):
        k = self.kugel
        if not k.frei():
            return
        kandidaten = []
        for s in self.alle:
            if s.liegt(self.t):
                continue
            if k.wurf and k.wurf.get("werfer") is s and self.t - k.wurf.get("zeit", -9) < 0.8:
                continue
            # Eine fliegende Kugel kann jeder nur einmal zu fangen versuchen,
            # eine liegende Kugel darf man immer wieder aufzuheben versuchen.
            if s in k.versucht and not k.am_boden():
                continue
            if self.ruhend_fuer is not None and s.team is not self.ruhend_fuer:
                continue
            d = math.hypot(k.x - s.x, k.y - s.y)
            if d <= s.reichweite() and k.z <= s.fanghoehe():
                kandidaten.append((d, s))
        if not kandidaten:
            return
        kandidaten.sort(key=lambda e: e[0])
        for _, s in kandidaten:
            k.versucht.add(s)
            if self._fangversuch(s):
                return

    def _fangversuch(self, s):
        k = self.kugel
        tempo = math.hypot(k.vx, k.vy)
        if k.z < 0.4 and tempo < 4.0:
            # Aufheben einer liegenden/rollenden Kugel
            chance = 0.75 + 0.2 * s.wert("fangen")
        else:
            chance = 0.45 + 0.45 * s.wert("fangen") - max(0, tempo - 10) * 0.03
            if k.wurf and k.wurf.get("empfaenger") is s:
                chance += 0.10
            elif k.wurf and k.wurf.get("werfer") and k.wurf["werfer"].team is not s.team:
                chance -= 0.20                                 # Abfangen ist schwerer
            druck = min([dist(pos(s), pos(g)) for g in self.gegner(s.team).spieler] or [99])
            if druck < 1.5:
                chance -= 0.30 * (1.5 - druck) / 1.5 + 0.05   # Gegner direkt dran stört den Fang
        if random.random() < chance:
            self._kugel_nehmen(s)
            return True
        # nicht gefangen: Kugel prallt ab (nur in der Luft)
        if k.z >= 0.4:
            winkel = random.uniform(0, 2 * math.pi)
            k.vx = k.vx * 0.25 + math.cos(winkel) * 1.5
            k.vy = k.vy * 0.25 + math.sin(winkel) * 1.5
            k.vz = abs(k.vz) * 0.2
            k.zuletzt = s
            self.log(f"{self.name(s)} kann die Kugel nicht festhalten")
            if k.wurf and k.wurf.get("werfer") and k.wurf["werfer"].team is s.team:
                self.statistik["verloren"] += 1
            k.wurf = None
            k.neuer_flug()
            k.versucht.add(s)
        return False

    def _kugel_nehmen(self, s):
        k = self.kugel
        wurf = k.wurf
        vorher = k.zuletzt
        k.traeger = s
        k.zuletzt = s
        k.wurf = None
        k.vx = k.vy = k.vz = 0.0
        s.aktion, s.aktion_bis = "faengt", self.t + 0.3
        if self.ruhend_fuer is not None:
            self.ruhend_fuer = None
            # Beim Einwurf steht er außerhalb: kurz Zeit geben, ins Feld zu kommen oder zu passen
            s.einwurf_bis = self.t + 2.0
            self.log(f"{self.name(s)} setzt das Spiel fort")
            return
        if wurf and wurf.get("art") in ("pass", "rollpass"):
            if wurf["werfer"].team is s.team:
                self.statistik["angekommen"] += 1
                self.log(f"gefangen von {self.name(s)}")
            else:
                self.statistik["abgefangen"] += 1
                self.log(f"ABGEFANGEN von {self.name(s)}")
        else:
            if vorher is None or vorher.team is not s.team:
                self.log(f"{self.name(s)} sichert sich die Kugel")

    # ------------------------------------------------------------------
    # 3b. Zweikämpfe (erlaubter Kontakt nach Kapitel 7.3: nur von vorne/seitlich)
    # ------------------------------------------------------------------
    def _zweikaempfe(self):
        k = self.kugel
        tr = k.traeger
        if tr is None or tr.liegt(self.t):
            return
        if self.t < getattr(tr, "einwurf_bis", -1):
            return  # beim Einwurf müssen die Gegner Abstand halten
        for d in self.gegner(tr.team).spieler:
            if d.liegt(self.t) or self.t < d.zweikampf_pause_bis:
                continue
            # Reichweite: Arme + Hechtsprung, abhängig von der Spannweite
            if dist(pos(d), pos(tr)) > 0.7 + 0.45 * d.spannweite:
                continue
            # von vorne oder seitlich? (Winkel zur Blickrichtung des Trägers höchstens 90°)
            bx, by = math.cos(tr.blick), math.sin(tr.blick)
            if (d.x - tr.x) * bx + (d.y - tr.y) * by < 0:
                continue  # von hinten wäre ein Foul -> in Teil 1 nicht erlaubt
            self.statistik["zweikaempfe"] += 1
            chance = (0.40 + 0.35 * (d.wert("zweikampf") - tr.wert("gleichgewicht"))
                      + 0.15 * (d.wert("kraft") - tr.wert("kraft"))
                      + (d.gewicht - tr.gewicht) * 0.004)
            chance = max(0.10, min(0.85, chance))
            d.aktion, d.aktion_bis = "zweikampf", self.t + 0.4
            if random.random() < chance:
                self.statistik["umgeworfen"] += 1
                tr.liegt_bis = self.t + random.uniform(1.2, 2.0)
                d.zweikampf_pause_bis = self.t + 1.0
                fumble = 0.35 * (1 - 0.7 * tr.wert("ballsicherheit"))
                if random.random() < fumble:
                    self.statistik["fumbles"] += 1
                    k.traeger = None
                    k.neuer_flug()
                    k.wurf = None
                    k.z = 0.6
                    w = random.uniform(0, 2 * math.pi)
                    k.vx, k.vy, k.vz = math.cos(w) * 2.0, math.sin(w) * 2.0, 0.5
                    self.log(f"{self.name(d)} wirft {self.name(tr)} um - FUMBLE, Kugel frei")
                else:
                    self.log(f"{self.name(d)} wirft {self.name(tr)} um, Kugel gesichert")
            elif random.random() < 0.75:
                # Nicht umgeworfen, aber festgehalten/abgedrängt: Träger verliert sein Tempo
                tr.vx *= 0.2
                tr.vy *= 0.2
                d.zweikampf_pause_bis = self.t + 0.6
                tr.aktion, tr.aktion_bis = "zweikampf", self.t + 0.4
            else:
                # Träger weicht aus, Verteidiger stolpert ins Leere
                d.zweikampf_pause_bis = self.t + 1.0
                d.stolpert_bis = self.t + 0.6
            return

    # ------------------------------------------------------------------
    # 4. Regeln
    # ------------------------------------------------------------------
    def _regeln_pruefen(self):
        k = self.kugel
        # Ein geworfener Pass, der am Boden landet, ist nicht angekommen
        if k.frei() and k.wurf and k.wurf.get("art") == "pass" and k.am_boden():
            self.log("Pass kommt nicht an, Kugel am Boden")
            self.statistik["verloren"] += 1
            k.wurf = None
        # Treffer über die Linie: Kugel komplett hinter der gegnerischen Linie + Angreifer berührt sie
        if k.traeger is not None:
            s = k.traeger
            r = s.team.richtung
            linie = ziellinie(r)
            hinter = (k.x - KUGEL_RADIUS > linie) if r == 1 else (k.x + KUGEL_RADIUS < linie)
            if hinter:
                self._treffer(s, "linie")
            elif (s.y < 0 or s.y > BREITE) and self.t > getattr(s, "einwurf_bis", -1):
                # Träger ist mit der Kugel über die Seitenlinie gelaufen
                k.traeger = None
                self._aus(self.gegner(s.team), max(0.5, min(LAENGE - 0.5, s.x)), 0.0 if s.y < 0 else BREITE)
            return

        # Korb: Kugel fällt von oben in die Öffnung
        for team in self.teams:
            kx, ky = korb(team.richtung)
            hd = math.hypot(k.x - kx, k.y - ky)
            if k.vz < 0 and KORB_HOEHE - 0.15 < k.z <= KORB_HOEHE + 0.05:
                if hd < KORB_RADIUS - KUGEL_RADIUS + 0.05:
                    werfer = k.wurf["werfer"] if k.wurf else k.zuletzt
                    if werfer and werfer.team is team and k.wurf and k.wurf.get("art") == "korb":
                        self._treffer(werfer, "korb")
                        return
                elif hd < KORB_RADIUS + KUGEL_RADIUS:
                    # Rand getroffen: prallt ab
                    w = random.uniform(0, 2 * math.pi)
                    k.vx, k.vy, k.vz = math.cos(w) * 1.5, math.sin(w) * 1.5, 1.0
                    k.z = KORB_HOEHE + 0.06
                    self.log("Kugel prallt vom Korbrand ab")
                    k.wurf = None

        # Kugel in einer Endzone am Boden -> Zone beendet, keine Punkte (Handbuch 6.3.4)
        if k.am_boden() and (k.x - KUGEL_RADIUS > LAENGE or k.x + KUGEL_RADIUS < 0):
            if self.ruhend_fuer is None:
                self.ergebnis = "endzone"
                self.log("Kugel in der Endzone am Boden - Zone beendet, keine Punkte")
                self.ende_bei = self.t
                return

        # Hinter der Endzone raus (Handbuch 6.6)
        if k.x > LAENGE + 6.0 or k.x < -6.0:
            verteidiger = self.teams[0] if (k.x < 0) == (self.teams[0].richtung == 1) else self.teams[1]
            self._aus(verteidiger, ziellinie(-verteidiger.richtung), max(1.0, min(BREITE - 1.0, k.y)))
            return

        # Seitenaus (Handbuch 6.5): Team, das NICHT zuletzt berührt hat, bekommt sie
        if k.y < -KUGEL_RADIUS or k.y > BREITE + KUGEL_RADIUS:
            letzter = k.zuletzt
            team = self.gegner(letzter.team) if letzter else self.teams[0]
            self._aus(team, max(0.5, min(LAENGE - 0.5, k.x)), 0.0 if k.y < 0 else BREITE)

    def _aus(self, team, x, y):
        k = self.kugel
        self.statistik["aus"] += 1
        k.x, k.y, k.z = x, y, KUGEL_RADIUS
        k.vx = k.vy = k.vz = 0.0
        k.wurf = None
        k.neuer_flug()
        self.ruhend_fuer = team
        self.log(f"Aus - Kugel für {team.name} bei x = {x:.0f} m")

    def _treffer(self, s, art):
        punkte = {("aussen", "linie"): 2, ("aussen", "korb"): 6,
                  ("mitte", "linie"): 3, ("mitte", "korb"): 9}[(self.zonenart, art)]
        self.punkte[s.team.name] += punkte
        self.ergebnis = art
        text = "TREFFER ÜBER DIE LINIE" if art == "linie" else "KORB"
        self.log(f"{text}: {self.name(s)} +{punkte}")
        self.ende_bei = self.t
        self.torschuetze = s

    # ------------------------------------------------------------------
    # 5. Aufzeichnung für die Ansicht
    # ------------------------------------------------------------------
    def _aktionen_setzen(self):
        k = self.kugel
        for s in self.alle:
            if s.liegt(self.t):
                s.aktion = "liegt"
            elif self.ende_bei is not None and self.ergebnis in ("linie", "korb"):
                s.aktion = "jubelt" if s.team is self.torschuetze.team else "steht"
            elif self.t < s.aktion_bis:
                pass  # kurze Aktion (werfen, fangen, Zweikampf) läuft noch
            elif s is k.traeger:
                s.aktion = "traegt"
            elif s.tempo() > 0.8:
                s.aktion = "laeuft"
            else:
                s.aktion = "steht"

    def _aufzeichnen(self):
        k = self.kugel
        f = [round(k.x, 2), round(k.y, 2), round(k.z, 2)]
        for s in self.alle:
            f += [round(s.x, 2), round(s.y, 2), round(s.blick, 2), AKTIONEN.index(s.aktion)]
        self.frames.append(f)
