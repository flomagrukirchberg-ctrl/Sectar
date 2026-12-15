"""
Eine Zone für eine Runde spielen.

Ablauf pro Schritt (20 Schritte pro Sekunde):
  1. Denken (denken.py): Jeder Spieler entscheidet nach seiner Reaktionszeit neu.
  2. Spieler bewegen sich, Körper blockieren sich, die Kugel fliegt/rollt.
  3. Fangen, Aufheben, Zweikämpfe, Kugel herausschlagen.
  4. Regeln prüfen: Treffer, Endzone, Aus, Zeit.
  5. Alles wird für die Ansicht gespeichert.

Noch nicht drin: Trainer/Aufstellung/Runden (Teil 3), Ermüdung/Wechsel/Kapitän (Teil 4),
Fouls und Nachspielzeit.
"""

import math
import random

import denken
from angriff import NEUTRAL, seitlichkeit
from feld import (BREITE, DT, ENDZONE, KORB_ABSTAND, KORB_HOEHE, KORB_RADIUS, KUGEL_RADIUS, LAENGE, SCHWERKRAFT,
                  ziellinie, korb)
from kugel import Kugel
from spieler import AKTIONEN

RUNDENZEIT = 300.0
# Regel-Test (noch nicht im Handbuch): Wie lange darf ein Spieler die Kugel tragen? (Sekunden, None = unbegrenzt)
TRAGE_LIMIT = None
JUBEL_ZEIT = 3.0


class Team:
    def __init__(self, name, farbe, richtung, spieler, angriff=NEUTRAL):
        self.name = name
        self.farbe = farbe
        self.richtung = richtung
        self.spieler = spieler
        self.angriff = angriff
        for s in spieler:
            s.team = self


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pos(s):
    return (s.x, s.y)


class Zone:
    def __init__(self, team_a, team_b, kugel_x=LAENGE / 2, kugel_y=BREITE / 2,
                 zonenart="aussen", dauer=RUNDENZEIT, anstoss=None, kugel_liegt=False):
        self.teams = [team_a, team_b]
        self.alle = team_a.spieler + team_b.spieler
        self.kugel = Kugel(kugel_x, kugel_y)
        self.zonenart = zonenart
        self.dauer = dauer
        self.t = 0.0
        self.protokoll = []
        self.frames = []
        self.laufmuster = {}
        self.laufplaene = {}
        self.plan_traeger = None
        self.letztes_besitzteam = None
        self.konter_bis = 0.0
        self.rueckpass_an = None
        self.rueckpass_bis = 0
        self.rueckpass_ziel = None
        self.ergebnis = None
        self.punkte = {team_a.name: 0, team_b.name: 0}
        self.ende_bei = None
        self.torschuetze = None
        self.ruhend_fuer = None
        self.ruhend_abstand = 3.0      # so weit müssen Gegner von einer ruhenden Kugel weg bleiben
        # Anstoß (Handbuch 4.3): dieses Team bekommt die Kugel, Gegner mindestens 5 m weg
        self.anstoss = anstoss or team_a
        self.kugel_liegt = kugel_liegt   # True = Kugel liegt noch aus der Vorrunde (keine Verschiebung)
        self.statistik = {k: 0 for k in ["paesse", "steilpaesse", "angekommen", "abgefangen", "verloren",
                                          "zweikaempfe", "umgeworfen", "fumbles", "herausgeschlagen",
                                          "finten", "finten_geglueckt", "passfinten", "trickfolgen",
                                          "finte_ausweichen", "finte_abbruch", "aus", "korbwuerfe",
                                          "kurzpaesse", "fluegelpaesse", "seitenwechsel", "bogenpaesse",
                                          "ballgewinne", "konterpaesse", "kontertreffer",
                                          "laufweg_gelesen", "lauf_fortgesetzt", "zurufe", "abgestimmt",
                                          "doppelpaesse", "gezielt", "scheinlauf", "kreuzen", "ueberzahl"]}
        self._aufstellen()

    # ------------------------------------------------------------------
    def log(self, text):
        self.protokoll.append((self.t, text))

    def gegner(self, team):
        return self.teams[1] if team is self.teams[0] else self.teams[0]

    def besitz(self):
        k = self.kugel
        return k.traeger.team if k.traeger is not None else None

    def name(self, s):
        return f"{s.team.name} Nr. {s.nummer}"

    def _aufstellen(self):
        """Anstoß (Handbuch 4.3): Beide Teams stehen in einer Reihe über die Breite.
        Nach Treffer/Endzone: beide 5 m vom Startpunkt, Kugel 3 m Richtung Anstoßteam verschoben.
        Nach "Kugel bleibt liegen": Anstoßteam 2 m hinter der Kugel, Gegner mindestens 5 m entfernt."""
        k = self.kugel
        ra = self.anstoss.richtung
        if self.kugel_liegt:
            mitte = k.x                       # Bezugspunkt ist die liegende Kugel
            abst_anstoss, abst_gegner = 2.0, 5.0
        else:
            mitte = LAENGE / 2
            k.x = mitte - ra * 3.0            # Kugel 3 m Richtung Anstoßteam
            abst_anstoss, abst_gegner = 5.0 - 3.0, 5.0 + 3.0   # gemessen von der Kugel
        for team in self.teams:
            n = len(team.spieler)
            r = team.richtung
            abstand = abst_anstoss if team is self.anstoss else abst_gegner
            for i, s in enumerate(team.spieler):
                x = k.x - r * (abstand + random.uniform(0.0, 0.8))
                y = BREITE * (i + 1) / (n + 1) + random.uniform(-0.4, 0.4)
                s.x = max(-ENDZONE + 0.5, min(LAENGE + ENDZONE - 0.5, x))
                s.y = max(0.5, min(BREITE - 0.5, y))
                s.blick = 0.0 if r == 1 else math.pi
        self.ruhend_fuer = self.anstoss
        self.ruhend_abstand = 5.0

    # ------------------------------------------------------------------
    # Hauptschleife
    # ------------------------------------------------------------------
    def spielen(self):
        self.log("Anpfiff")
        self._aufzeichnen()
        while True:
            self.t = round(self.t + DT, 4)
            if self.ende_bei is None:
                denken.alle_denken(self)
            else:
                for s in self.alle:
                    s.ziel = (s.x, s.y)
                    s.tempo_wunsch = 0.3
            for s in self.alle:
                s.kugel_pos = (self.kugel.x, self.kugel.y)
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
            nach = JUBEL_ZEIT if self.ergebnis in ("linie", "korb") else 1.0
            if self.ende_bei is not None and self.t >= self.ende_bei + nach:
                break
        return self.ergebnis

    def _koerper_trennen(self):
        """Zwei Spieler können nicht am selben Ort stehen."""
        mindest = 0.6
        for i, a in enumerate(self.alle):
            for b in self.alle[i + 1:]:
                dx, dy = b.x - a.x, b.y - a.y
                d = math.hypot(dx, dy)
                if 0 < d < mindest:
                    schub = mindest - d
                    anteil_a = b.gewicht / (a.gewicht + b.gewicht)
                    a.x -= dx / d * schub * anteil_a
                    a.y -= dy / d * schub * anteil_a
                    b.x += dx / d * schub * (1 - anteil_a)
                    b.y += dy / d * schub * (1 - anteil_a)

    # ------------------------------------------------------------------
    # Würfe (werden vom Denken ausgelöst)
    # ------------------------------------------------------------------
    def passen(self, s, m, ziel, art, flugzeit):
        """art: pass, steilpass, bogenpass, rollpass. ziel = Punkt, an dem der Empfänger fangen soll."""
        k = self.kugel
        d = math.hypot(ziel[0] - s.x, ziel[1] - s.y)
        druck = min([dist(pos(s), pos(g)) for g in self.gegner(s.team).spieler] or [99])
        grund = {"pass": "pass_kurz" if d < 9 else "pass_lang", "steilpass": "steilpass",
                 "bogenpass": "bogenpass", "rollpass": "rollpass"}[art]
        genau = s.wert(grund)
        if druck < 2.5:
            genau = genau * 0.5 + s.wert("pass_unter_druck") * 0.5
        if self.t < getattr(s, "festgehalten_bis", 0):
            genau *= 0.7          # festgehalten: Wurf aus dem Klammergriff
        streuung = 0.15 + d * (0.09 - 0.075 * genau)
        zx = ziel[0] + random.gauss(0, streuung)
        zy = ziel[1] + random.gauss(0, streuung)
        d2 = math.hypot(zx - s.x, zy - s.y) or 0.1
        k.traeger = None
        k.neuer_flug()
        rueckpass = m is self.rueckpass_an and self.t < self.rueckpass_bis
        k.wurf = {"rueckpass": rueckpass, "werfer": s, "art": art, "empfaenger": m, "zeit": self.t, "ziel": (zx, zy)}
        k.x, k.y = s.x, s.y
        if art == "rollpass":
            v = math.sqrt(2 * 4.0 * d2) + 0.6
            k.vx, k.vy = (zx - s.x) / d2 * v, (zy - s.y) / d2 * v
            k.z, k.vz = KUGEL_RADIUS, 0.0
        else:
            k.z = 1.5
            fangh = 1.3 if art != "bogenpass" else 1.6
            k.vx, k.vy = (zx - s.x) / flugzeit, (zy - s.y) / flugzeit
            k.vz = (fangh - k.z + 0.5 * SCHWERKRAFT * flugzeit ** 2) / flugzeit
        s.aktion, s.aktion_bis = "wirft", self.t + 0.4
        s.manoever = None
        self.statistik["paesse"] += 1
        self.statistik["kurzpaesse"] += int(d < 6)
        self.statistik["bogenpaesse"] += int(art == "bogenpass")
        self.statistik["fluegelpaesse"] += int(seitlichkeit(ziel[1]) > 0.65)
        mitte = BREITE / 2
        wechsel = (s.y - mitte) * (ziel[1] - mitte) < 0 and abs(ziel[1] - s.y) >= BREITE / 2
        self.statistik["seitenwechsel"] += int(wechsel)
        self.statistik["konterpaesse"] += int(self.t < self.konter_bis)
        if art == "steilpass":
            self.statistik["steilpaesse"] += 1
        namen = {"pass": "Pass", "steilpass": "STEILPASS", "bogenpass": "Bogenpass", "rollpass": "Rollpass"}
        self.log(f"{namen[art]} {self.name(s)} auf Nr. {m.nummer} ({d:.0f} m)")

    def korbwurf(self, s):
        k = self.kugel
        kx, ky = korb(s.team.richtung)
        d = math.hypot(kx - s.x, ky - s.y)
        druck = min([dist(pos(s), pos(g)) for g in self.gegner(s.team).spieler] or [99])
        genau = s.wert("korbwurf")
        if d > 9:
            genau = genau * 0.5 + s.wert("korbwurf_distanz") * 0.5
        if druck < 2.5:
            genau = genau * 0.5 + s.wert("korbwurf_druck") * 0.5
        flugzeit = 0.7 + d / 14.0
        streuung = 0.10 + d * 0.032 * (1.25 - genau)
        zx, zy = kx + random.gauss(0, streuung), ky + random.gauss(0, streuung)
        k.traeger = None
        k.neuer_flug()
        k.wurf = {"werfer": s, "art": "korb", "empfaenger": None, "zeit": self.t}
        k.x, k.y, k.z = s.x, s.y, 1.8
        k.vx, k.vy = (zx - s.x) / flugzeit, (zy - s.y) / flugzeit
        k.vz = (KORB_HOEHE + 0.05 - k.z + 0.5 * SCHWERKRAFT * flugzeit ** 2) / flugzeit
        s.aktion, s.aktion_bis = "wirft", self.t + 0.5
        s.manoever = None
        self.statistik["korbwuerfe"] += 1
        self.log(f"KORBWURF {self.name(s)} aus {d:.0f} m")

    # ------------------------------------------------------------------
    # Fangen / Aufheben
    # ------------------------------------------------------------------
    def _kugel_kontakte(self):
        k = self.kugel
        if not k.frei():
            return
        kandidaten = []
        for s in self.alle:
            if s.liegt(self.t):
                continue
            # Den eigenen Pass in der Luft selbst wieder fangen gilt nicht (erst wenn ihn jemand
            # berührt hat oder er am Boden liegt)
            if k.wurf and k.wurf.get("werfer") is s and (not k.am_boden() or self.t - k.wurf.get("zeit", -9) < 0.8):
                continue
            if s in k.versucht and not k.am_boden():
                continue
            # Direkt nach dem Wurf greift kein Mitspieler neben dem Werfer zu (nur ein Gegner kann blocken)
            if (k.wurf and k.wurf.get("werfer") and k.wurf["werfer"].team is s.team
                    and k.wurf.get("empfaenger") is not s and self.t - k.wurf.get("zeit", -9) < 0.25):
                continue
            if self.ruhend_fuer is not None and s.team is not self.ruhend_fuer:
                continue
            d = math.hypot(k.x - s.x, k.y - s.y)
            if d <= s.reichweite() and k.z <= s.fanghoehe():
                kandidaten.append((d, s))
        kandidaten.sort(key=lambda e: e[0])
        for _, s in kandidaten:
            in_der_luft = k.z >= 0.4
            if in_der_luft:
                k.versucht.add(s)
            if self._fangversuch(s) or in_der_luft:
                return          # pro Schritt nur ein Fangversuch an einer fliegenden Kugel

    def _fangversuch(self, s):
        k = self.kugel
        tempo = math.hypot(k.vx, k.vy)
        if k.z < 0.4 and tempo < 4.0:
            chance = 0.55 + 0.4 * s.wert("aufheben")
        else:
            if k.z > s.groesse * 1.05:
                grund = s.wert("fangen_sprung")
            elif s.tempo() > 3.0:
                grund = s.wert("fangen_lauf")
            else:
                grund = s.wert("fangen_stand")
            # Schwache Hand: Kugel kommt auf der Seite der schwachen Hand an
            seite = (k.x - s.x) * -math.sin(s.blick) + (k.y - s.y) * math.cos(s.blick)  # >0 = links
            if (s.starke_hand == "rechts" and seite > 0.25) or (s.starke_hand == "links" and seite < -0.25):
                grund = grund * 0.5 + s.wert("fangen_schwache_hand") * 0.5
            chance = 0.40 + 0.52 * grund - max(0, tempo - 11) * 0.03
            if k.wurf and k.wurf.get("empfaenger") is s:
                chance += 0.08
            elif k.wurf and k.wurf.get("werfer") and k.wurf["werfer"].team is not s.team:
                chance = 0.20 + 0.45 * s.wert("abfangen")
            druck = min([dist(pos(s), pos(g)) for g in self.gegner(s.team).spieler] or [99])
            if druck < 1.5:
                chance -= (0.35 - 0.25 * s.wert("fangen_druck")) * (1.5 - druck) / 1.5
        if random.random() < chance:
            self._kugel_nehmen(s)
            return True
        if k.z >= 0.4:
            w = random.uniform(0, 2 * math.pi)
            k.vx = k.vx * 0.25 + math.cos(w) * 1.5
            k.vy = k.vy * 0.25 + math.sin(w) * 1.5
            k.vz = abs(k.vz) * 0.2
            k.zuletzt = s
            self.log(f"{self.name(s)} kann die Kugel nicht festhalten")
            k.wurf = None
            k.neuer_flug()
            k.versucht.add(s)
        return False

    def _kugel_nehmen(self, s):
        k = self.kugel
        wurf = k.wurf
        vorher = k.zuletzt
        self.rueckpass_an = None
        if self.ruhend_fuer is not None:
            self.konter_bis = 0.0
        elif self.letztes_besitzteam is not None and self.letztes_besitzteam is not s.team:
            self.konter_bis = self.t + 2.5
            self.statistik["ballgewinne"] += 1
        self.letztes_besitzteam = s.team
        k.traeger = s
        k.zuletzt = s
        k.wurf = None
        s.hat_kugel_seit = self.t
        k.vx = k.vy = k.vz = 0.0
        s.aktion, s.aktion_bis = "faengt", self.t + 0.3
        s.naechste_entscheidung = self.t + s.reaktion_sek() * 0.5
        if self.ruhend_fuer is not None:
            self.ruhend_fuer = None
            if self.ruhend_abstand >= 5.0:
                self.log(f"Anstoß: {self.name(s)} nimmt die Kugel auf")
            else:
                s.einwurf_bis = self.t + 2.0
                self.log(f"{self.name(s)} setzt das Spiel fort")
            self.ruhend_abstand = 3.0
            return
        if wurf and wurf.get("art") in ("pass", "steilpass", "bogenpass", "rollpass"):
            if wurf["werfer"].team is s.team:
                self.statistik["angekommen"] += 1
                self.statistik["gezielt"] += int(s is wurf.get("empfaenger"))
                if s is wurf.get("empfaenger") and "anschluss" in wurf:
                    if wurf["rueckpass"]:
                        self.statistik["doppelpaesse"] += 1
                    self.rueckpass_an = wurf["werfer"]
                    self.rueckpass_bis = self.t + 1.5
                    self.rueckpass_ziel = wurf["anschluss"]
                self.log(f"gefangen von {self.name(s)}")
            else:
                self.statistik["abgefangen"] += 1
                self.log(f"ABGEFANGEN von {self.name(s)}")
        elif vorher is None or vorher.team is not s.team:
            self.log(f"{self.name(s)} sichert sich die Kugel")

    # ------------------------------------------------------------------
    # Zweikampf (nur von vorne/seitlich) und Herausschlagen (von überall)
    # ------------------------------------------------------------------
    def _von_vorne(self, d, tr):
        bx, by = math.cos(tr.blick), math.sin(tr.blick)
        return (d.x - tr.x) * bx + (d.y - tr.y) * by >= 0

    def _ringen_aufloesen(self):
        r = getattr(self, "ringen", None)
        if not r or self.t < r["ende"]:
            return
        self.ringen = None
        d, tr = r["d"], r["tr"]
        if self.kugel.traeger is not tr or d.liegt(self.t):
            return          # er hat inzwischen abgespielt
        chance = (0.5 + 0.35 * (d.wert("festhalten") - 0.5 * (tr.wert("kraft") + tr.wert("gleichgewicht")))
                  + 0.1 * (d.wert("kraft") - tr.wert("kraft")))
        if random.random() < max(0.15, min(0.85, chance)):
            self._umwerfen(d, tr)
        else:
            tr.festgehalten_bis = self.t
            d.zweikampf_pause_bis = self.t + 0.8
            d.stolpert_bis = self.t + 0.5
            self.log(f"{self.name(tr)} reißt sich von {self.name(d)} los")

    def _zweikaempfe(self):
        self._ringen_aufloesen()
        k = self.kugel
        tr = k.traeger
        if tr is None or tr.liegt(self.t) or self.t < getattr(tr, "einwurf_bis", -1):
            return
        for d in self.gegner(tr.team).spieler:
            if d.liegt(self.t) or self.t < d.zweikampf_pause_bis or self.t < d.getaeuscht_bis:
                continue
            abstand = dist(pos(d), pos(tr))
            absicht = d.plan or ""
            if absicht.startswith("herausschlagen") and abstand < 0.6 + 0.4 * d.spannweite:
                self._herausschlagen(d, tr)
                return
            reichweite = 0.7 + 0.45 * d.spannweite
            if abstand < reichweite and self._von_vorne(d, tr):
                if absicht.startswith("angreifen"):
                    self._zweikampf(d, tr)
                    return
                # Reflex: Steht der Träger plötzlich direkt vor ihm, packt er zu (je nach Reaktion)
                if abstand < 1.1:
                    # bei Körperkontakt (Brust an Brust) packt fast jeder zu
                    chance = (0.7 + 0.25 * d.wert("reaktionszeit")) if abstand < 0.75 else (0.25 + 0.4 * d.wert("reaktionszeit"))
                    if random.random() < chance:
                        self._zweikampf(d, tr)
                        return

    def _herausschlagen(self, d, tr):
        k = self.kugel
        d.zweikampf_pause_bis = self.t + 0.45
        d.aktion, d.aktion_bis = "schlaegt", self.t + 0.3
        schutz = 0.6 * tr.wert("abschirmen") + 0.4 * tr.wert("ballsicherheit")
        if not self._von_vorne(d, tr):
            schutz *= 0.85       # von hinten sieht der Träger es nicht kommen
        chance = max(0.05, min(0.6, 0.18 + 0.4 * (d.wert("herausschlagen") - schutz)))
        if random.random() < chance:
            self.statistik["herausgeschlagen"] += 1
            k.traeger = None
            k.neuer_flug()
            k.wurf = None
            k.zuletzt = d
            k.z = 0.9
            w = math.atan2(tr.y - d.y, tr.x - d.x) + random.uniform(-1, 1)
            k.vx, k.vy, k.vz = math.cos(w) * 3.0, math.sin(w) * 3.0, 0.5
            tr.schaut_auf = None
            tr.manoever = None
            self.log(f"{self.name(d)} schlägt {self.name(tr)} die Kugel aus der Hand")
        else:
            d.stolpert_bis = self.t + 0.3

    def _zweikampf(self, d, tr):
        k = self.kugel
        self.statistik["zweikaempfe"] += 1
        d.aktion, d.aktion_bis = "zweikampf", self.t + 0.4
        # Drehung im Kontakt: guter Dreher kann sich aus dem Zweikampf winden
        if tr.manoever and tr.manoever["art"] == "drehung":
            if random.random() < 0.25 + 0.45 * (tr.wert("drehung") - d.wert("umwerfen") * 0.5):
                d.zweikampf_pause_bis = self.t + 1.0
                d.stolpert_bis = self.t + 0.5
                self.log(f"{self.name(tr)} dreht sich aus dem Zweikampf mit {self.name(d)}")
                return
        chance = (0.42 + 0.35 * (d.wert("umwerfen") - tr.wert("gleichgewicht"))
                  + 0.15 * (d.wert("kraft") - tr.wert("kraft")) + (d.gewicht - tr.gewicht) * 0.004)
        chance = max(0.10, min(0.85, chance))
        if random.random() < chance:
            self._umwerfen(d, tr)
        elif random.random() < 0.3 + 0.5 * d.wert("festhalten"):
            # Festgehalten: kurzes Ringen (0,4-0,8 s), danach ist es entschieden:
            # umgeworfen oder losgerissen. In der Zeit kann der Träger noch abspielen.
            tr.vx *= 0.2
            tr.vy *= 0.2
            ende = self.t + random.uniform(0.3, 0.6)
            tr.festgehalten_bis = ende
            tr.festhalter = d
            d.zweikampf_pause_bis = ende + 0.05
            tr.aktion, tr.aktion_bis = "zweikampf", ende
            self.ringen = {"d": d, "tr": tr, "ende": ende}
            self.log(f"{self.name(d)} hält {self.name(tr)} fest")
        else:
            d.zweikampf_pause_bis = self.t + 1.0
            d.stolpert_bis = self.t + 0.6
            self.log(f"{self.name(tr)} reißt sich von {self.name(d)} los")

    def _umwerfen(self, d, tr):
        k = self.kugel
        self.statistik["umgeworfen"] += 1
        bis = (ziellinie(tr.team.richtung) - tr.x) * tr.team.richtung
        if bis < 1.3 and random.random() < 0.3 + 0.6 * tr.wert("strecken"):
            k.x = ziellinie(tr.team.richtung) + tr.team.richtung * 0.3
            self.log(f"{self.name(tr)} streckt sich im Fallen über die Linie")
            self._treffer(tr, "linie")
            return
        tr.liegt_bis = self.t + random.uniform(0.9, 1.5) * (1.2 - 0.4 * tr.wert("gleichgewicht"))
        tr.schaut_auf = None
        tr.manoever = None
        d.zweikampf_pause_bis = self.t + 1.0
        # Regel 6.4: Wer umgeworfen wird, muss die Kugel sofort loslassen. Sie ist frei.
        # Ballsicherheit: ein guter Träger legt sie kontrolliert nah bei sich ab.
        self.statistik["fumbles"] += 1
        k.traeger = None
        k.neuer_flug()
        k.wurf = None
        k.zuletzt = tr
        k.z = 0.5
        w = random.uniform(0, 2 * math.pi)
        schwung = 0.6 + 2.2 * (1 - tr.wert("ballsicherheit"))
        k.vx, k.vy, k.vz = math.cos(w) * schwung + tr.vx * 0.3, math.sin(w) * schwung + tr.vy * 0.3, 0.3
        self.log(f"{self.name(d)} wirft {self.name(tr)} um - Kugel frei")

    # ------------------------------------------------------------------
    # Regeln
    # ------------------------------------------------------------------
    def _regeln_pruefen(self):
        k = self.kugel
        if self.ende_bei is not None:
            return
        if k.frei() and k.wurf and k.wurf.get("art") in ("pass", "steilpass", "bogenpass") and k.am_boden():
            self.log("Pass kommt nicht an, Kugel am Boden")
            self.statistik["verloren"] += 1
            k.wurf = None

        if k.traeger is not None:
            s = k.traeger
            r = s.team.richtung
            if TRAGE_LIMIT is not None and not s.liegt(self.t) and self.t - getattr(s, "hat_kugel_seit", self.t) > TRAGE_LIMIT:
                k.traeger = None
                self.log(f"{self.name(s)} trägt die Kugel zu lange - Ballbesitz wechselt")
                self._aus(self.gegner(s.team), max(0.5, min(LAENGE - 0.5, s.x)), max(0.5, min(BREITE - 0.5, s.y)))
                return
            linie = ziellinie(r)
            hinter = (k.x - KUGEL_RADIUS > linie) if r == 1 else (k.x + KUGEL_RADIUS < linie)
            if hinter:
                self._treffer(s, "linie")
            elif (s.y < 0 or s.y > BREITE) and self.t > getattr(s, "einwurf_bis", -1):
                k.traeger = None
                self.log(f"{self.name(s)} läuft mit der Kugel ins Aus")
                self._aus(self.gegner(s.team), max(0.5, min(LAENGE - 0.5, s.x)), 0.0 if s.y < 0 else BREITE)
            return

        for team in self.teams:
            kx, ky = korb(team.richtung)
            hd = math.hypot(k.x - kx, k.y - ky)
            if k.vz < 0 and KORB_HOEHE - 0.15 < k.z <= KORB_HOEHE + 0.05:
                if hd < KORB_RADIUS - KUGEL_RADIUS + 0.05:
                    if k.wurf and k.wurf.get("art") == "korb" and k.wurf["werfer"].team is team:
                        self._treffer(k.wurf["werfer"], "korb")
                        return
                elif hd < KORB_RADIUS + KUGEL_RADIUS:
                    w = random.uniform(0, 2 * math.pi)
                    k.vx, k.vy, k.vz = math.cos(w) * 1.5, math.sin(w) * 1.5, 1.0
                    k.z = KORB_HOEHE + 0.06
                    self.log("Kugel prallt vom Korbrand ab")
                    k.wurf = None

        if k.am_boden() and (k.x - KUGEL_RADIUS > LAENGE or k.x + KUGEL_RADIUS < 0) and self.ruhend_fuer is None:
            self.ergebnis = "endzone"
            self.log("Kugel in der Endzone am Boden - Zone beendet, keine Punkte")
            self.ende_bei = self.t
            return

        if k.x > LAENGE + ENDZONE or k.x < -ENDZONE:
            verteidiger = self.teams[0] if (k.x < 0) == (self.teams[0].richtung == 1) else self.teams[1]
            self._aus(verteidiger, ziellinie(-verteidiger.richtung), max(1.0, min(BREITE - 1.0, k.y)))
            return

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
        self.statistik["kontertreffer"] += int(self.t < self.konter_bis)

    # ------------------------------------------------------------------
    # Aufzeichnung
    # ------------------------------------------------------------------
    def _aktionen_setzen(self):
        k = self.kugel
        for s in self.alle:
            if s.liegt(self.t):
                s.aktion = "liegt"
            elif self.ende_bei is not None and self.ergebnis in ("linie", "korb"):
                s.aktion = "jubelt" if s.team is self.torschuetze.team else "steht"
            elif self.t < s.aktion_bis:
                pass
            elif s.manoever is not None:
                s.aktion = "finte"
            elif self.t < s.getaeuscht_bis:
                s.aktion = "getaeuscht"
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
