"""
Sektorenkrieg - Simulation Stufe 1
==================================

Würfelt ein ganzes Spiel nach dem Regelhandbuch aus.
Noch ohne echte Spieler: Jedes Team hat nur eine Gesamtstärke.

Grundidee (wie ein Brettspiel):
- Jede Zone wird in kleinen Zeitschritten ("Spielzüge", je SCHRITT_SEK Sekunden) gespielt.
- Bei jedem Spielzug wird gewürfelt, was passiert: Raumgewinn, Ballverlust,
  Foul, Korbwurf, Treffer über die Linie ...
- Die Wahrscheinlichkeiten hängen von Stärke und Spielerzahl in der Zone ab.

Alle Zahlen unter "EINSTELLUNGEN" sind Startwerte zum Kalibrieren.

Starten:  python stufe1.py            (ein Ligaspiel mit Protokoll)
          python stufe1.py --cup      (Cup-K.-o.-Spiel, bei Gleichstand Sudden Death)
          python stufe1.py --seed 42  (immer dasselbe Spiel)
"""

import argparse
import random

# ---------------------------------------------------------------------------
# EINSTELLUNGEN (Startwerte, werden kalibriert)
# ---------------------------------------------------------------------------

LAENGE = 50              # Spielfläche einer Zone in Metern (Ziellinie bis Ziellinie)
RUNDEN = 7
RUNDENZEIT = 300         # 5 Minuten pro Zone
SCHRITT_SEK = 5          # ein Spielzug dauert 5 Sekunden
SUDDEN_DEATH_ZEIT = 180  # 3 Minuten

# Raumgewinn pro Spielzug (Meter), bevor Stärke eingerechnet wird
RAUMGEWINN_MIN = -4.5
RAUMGEWINN_MAX = 5

# Grundwahrscheinlichkeit für Ballverlust pro Spielzug (Fumble, abgefangener Pass)
BALLVERLUST = 0.12

# Korbwurf: nur wenn nah genug (in Metern vor der Ziellinie)
KORB_DISTANZ_MAX = 8
KORB_VERSUCH = 0.01      # Chance pro Spielzug in Wurfdistanz, dass geworfen wird
KORB_QUOTE = 0.40        # Trefferquote eines Korbwurfs
# Bei einem Fehlwurf: Anteil, bei dem die Kugel in der Endzone am Boden landet
FEHLWURF_ENDZONE = 0.75

# Fouls pro Spielzug (vom verteidigenden Team)
FOUL_LEICHT = 0.04
FOUL_ZEITSTRAFE = 0.002
FOUL_PLATZVERWEIS = 0.0002
VERLETZUNG = 0.001
# Nachspielzeit (Sekunden), die eine lange Unterbrechung kostet
UNTERBRECHUNG_SEK = (20, 60)

PUNKTE = {
    ("aussen", "linie"): 2,
    ("aussen", "korb"): 6,
    ("mitte", "linie"): 3,
    ("mitte", "korb"): 9,
}

ZONEN = ["oben", "mitte", "unten"]


# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------

class Team:
    def __init__(self, name, staerke):
        self.name = name
        self.staerke = staerke        # 1 bis 100
        self.punkte = 0
        self.joker_frei = True
        self.zeitstrafen = 0          # Spieler, die in der nächsten Runde fehlen
        self.gesperrt = 0             # Spieler mit Platzverweis (fehlen bis Spielende)

    def verfuegbare_spieler(self):
        return 7 - self.zeitstrafen - self.gesperrt

    def aufstellung(self, runde):
        """Verteilt die Spieler geheim auf die 3 Zonen.
        Stufe 1: einfache Zufallstaktik. Kapitän immer in der Mitte (mind. 1 Spieler)."""
        n = self.verfuegbare_spieler()
        verteilung = {"oben": 1, "mitte": 1, "unten": 1}
        for _ in range(n - 3):
            # Die Mitte ist mehr wert, darum bekommt sie etwas öfter einen Spieler extra
            zone = random.choices(ZONEN, weights=[1, 1.3, 1])[0]
            verteilung[zone] += 1

        # Fokus-Joker: Chance steigt, je später das Spiel (in Runde 7 sicher)
        fokus = None
        if self.joker_frei and random.random() < runde / RUNDEN * 0.5 or (self.joker_frei and runde == RUNDEN):
            fokus = max(ZONEN, key=lambda z: verteilung[z])
            self.joker_frei = False
        return verteilung, fokus


# ---------------------------------------------------------------------------
# Eine Zone spielen
# ---------------------------------------------------------------------------

def zonenstaerke(team, spieler):
    """Stärke eines Teams in einer Zone: Teamstärke mal Spielerzahl.
    Ist niemand mehr da (z. B. Zeitstrafe), bleibt eine kleine Reststärke, damit nicht durch 0 geteilt wird."""
    return team.staerke * max(spieler, 0.3)


def spiele_zone(zone, heim, gast, spieler, pos, heim_richtung, fokus, protokoll, zeit_limit):
    """Spielt eine Zone für eine Runde.

    pos: Position der Kugel in Metern, gemessen von der linken Ziellinie (0 bis 50).
    heim_richtung: +1 wenn Heim nach rechts angreift, -1 wenn nach links.
    Gibt zurück: (neue Kugelposition, Ergebnis-Text, Zeit in Sekunden)
    """
    teams = {"heim": heim, "gast": gast}
    richtung = {"heim": heim_richtung, "gast": -heim_richtung}
    andere = {"heim": "gast", "gast": "heim"}
    zonenart = "mitte" if zone == "mitte" else "aussen"
    zeitstrafe_in_zone = {"heim": 0, "gast": 0}

    # Start: Wettlauf zur Kugel. Mehr Spieler und mehr Stärke = bessere Chance.
    s_h = zonenstaerke(heim, spieler["heim"])
    s_g = zonenstaerke(gast, spieler["gast"])
    besitz = "heim" if random.random() < s_h / (s_h + s_g) else "gast"
    protokoll.append(f"    [{zone}] {teams[besitz].name} gewinnt den Wettlauf zur Kugel ({pos:.0f} m)")

    zeit = 0
    nachspielzeit = 0
    while zeit < zeit_limit + nachspielzeit:
        zeit += SCHRITT_SEK
        ang, vert = besitz, andere[besitz]
        s_a = zonenstaerke(teams[ang], spieler[ang] - zeitstrafe_in_zone[ang])
        s_v = zonenstaerke(teams[vert], spieler[vert] - zeitstrafe_in_zone[vert])
        vorteil = s_a / (s_a + s_v)      # 0.5 = ausgeglichen

        # Abstand des Angreifers zur gegnerischen Ziellinie
        abstand = LAENGE - pos if richtung[ang] == 1 else pos

        # --- Fouls des verteidigenden Teams ---
        w = random.random()
        if w < FOUL_PLATZVERWEIS:
            teams[vert].gesperrt += 1
            zeitstrafe_in_zone[vert] += 1
            nachspielzeit += random.randint(*UNTERBRECHUNG_SEK)
            protokoll.append(f"    [{zone}] {zeit_txt(zeit)} PLATZVERWEIS gegen {teams[vert].name}")
            if abstand <= 3:
                return treffer(zone, zonenart, teams[ang], "linie", fokus == ang, zeit, protokoll, strafpunkt=True)
            continue
        if w < FOUL_PLATZVERWEIS + FOUL_ZEITSTRAFE:
            teams[vert].zeitstrafen += 1
            zeitstrafe_in_zone[vert] += 1
            nachspielzeit += random.randint(*UNTERBRECHUNG_SEK)
            protokoll.append(f"    [{zone}] {zeit_txt(zeit)} Zeitstrafe gegen {teams[vert].name}")
            if abstand <= 3:
                return treffer(zone, zonenart, teams[ang], "linie", fokus == ang, zeit, protokoll, strafpunkt=True)
            continue
        if w < FOUL_PLATZVERWEIS + FOUL_ZEITSTRAFE + FOUL_LEICHT:
            continue  # leichtes Foul: Angreifer behält die Kugel, Uhr läuft weiter
        if random.random() < VERLETZUNG:
            nachspielzeit += random.randint(*UNTERBRECHUNG_SEK)
            protokoll.append(f"    [{zone}] {zeit_txt(zeit)} Verletzungsunterbrechung")

        # --- Korbwurf? ---
        if abstand <= KORB_DISTANZ_MAX and random.random() < KORB_VERSUCH:
            if random.random() < KORB_QUOTE * (0.5 + vorteil):
                return treffer(zone, zonenart, teams[ang], "korb", fokus == ang, zeit, protokoll)
            if random.random() < FEHLWURF_ENDZONE:
                protokoll.append(f"    [{zone}] {zeit_txt(zeit)} {teams[ang].name} verfehlt den Korb, Kugel in der Endzone am Boden -> Zone beendet")
                return LAENGE / 2, "endzone", zeit
            besitz = vert  # Abpraller, Verteidiger sichert die Kugel
            continue

        # --- Ballverlust? ---
        if random.random() < BALLVERLUST * (1.5 - vorteil):
            besitz = vert
            continue

        # --- Raumgewinn ---
        meter = random.uniform(RAUMGEWINN_MIN, RAUMGEWINN_MAX) * (0.5 + vorteil)
        pos += meter * richtung[ang]
        pos = max(0.0, min(float(LAENGE), pos))
        if (richtung[ang] == 1 and pos >= LAENGE) or (richtung[ang] == -1 and pos <= 0):
            return treffer(zone, zonenart, teams[ang], "linie", fokus == ang, zeit, protokoll)

    if nachspielzeit:
        protokoll.append(f"    [{zone}] Zeit abgelaufen (Nachspielzeit {nachspielzeit} s), Kugel bleibt bei {pos:.0f} m liegen")
    else:
        protokoll.append(f"    [{zone}] Zeit abgelaufen, Kugel bleibt bei {pos:.0f} m liegen")
    return pos, "zeit", zeit


def treffer(zone, zonenart, team, art, fokus, zeit, protokoll, strafpunkt=False):
    punkte = PUNKTE[(zonenart, art)] * (2 if fokus else 1)
    team.punkte += punkte
    text = "Strafpunkt" if strafpunkt else ("KORB" if art == "korb" else "Treffer über die Linie")
    extra = " (FOKUS, doppelt)" if fokus else ""
    protokoll.append(f"    [{zone}] {zeit_txt(zeit)} {text} {team.name} +{punkte}{extra}")
    return LAENGE / 2, art, zeit


def zeit_txt(sek):
    return f"{sek // 60}:{sek % 60:02d}"


# ---------------------------------------------------------------------------
# Ein ganzes Spiel
# ---------------------------------------------------------------------------

def spiele_spiel(heim, gast, cup=False, ausgabe=True):
    protokoll = [f"{heim.name} (Stärke {heim.staerke}) gegen {gast.name} (Stärke {gast.staerke})", ""]
    kugeln = {z: LAENGE / 2 for z in ZONEN}
    statistik = {"linie": 0, "korb": 0, "endzone": 0, "zeit": 0, "rundenzeiten": []}

    for runde in range(1, RUNDEN + 1):
        heim_richtung = 1 if runde <= 4 else -1   # Seitenwechsel nach Runde 4
        auf_h, fokus_h = heim.aufstellung(runde)
        auf_g, fokus_g = gast.aufstellung(runde)
        # Zeitstrafen gelten genau für diese Runde, danach sind die Spieler wieder da
        heim.zeitstrafen = 0
        gast.zeitstrafen = 0

        protokoll.append(f"Runde {runde}" + (" (Seitenwechsel)" if runde == 5 else ""))
        protokoll.append(f"  Aufstellung {heim.name}: {auf_h['oben']}-{auf_h['mitte']}-{auf_h['unten']}"
                         f"   {gast.name}: {auf_g['oben']}-{auf_g['mitte']}-{auf_g['unten']}")

        laengste = 0
        for zone in ZONEN:
            spieler = {"heim": auf_h[zone], "gast": auf_g[zone]}
            fokus = "heim" if fokus_h == zone else ("gast" if fokus_g == zone else None)
            if fokus_h == zone and fokus_g == zone:
                fokus = None  # Vereinfachung Stufe 1: beide Joker in derselben Zone heben sich auf
            pos, ergebnis, zeit = spiele_zone(zone, heim, gast, spieler, kugeln[zone],
                                              heim_richtung, fokus, protokoll, RUNDENZEIT)
            kugeln[zone] = pos
            statistik[ergebnis] += 1
            laengste = max(laengste, zeit)
        statistik["rundenzeiten"].append(laengste)
        protokoll.append(f"  Stand nach Runde {runde}: {heim.name} {heim.punkte} : {gast.punkte} {gast.name}"
                         f"   (Runde dauerte {zeit_txt(laengste)})")
        protokoll.append("")

    sieger = None
    if cup and heim.punkte == gast.punkte:
        sieger = entscheidung(heim, gast, protokoll)

    protokoll.append(f"ENDSTAND: {heim.name} {heim.punkte} : {gast.punkte} {gast.name}")
    if sieger:
        protokoll.append(f"Sieger: {sieger.name}")
    if ausgabe:
        print("\n".join(protokoll))
    return statistik


def entscheidung(heim, gast, protokoll):
    """Kapitel 8: Sudden Death in der Mitte (3 gegen 3), danach Korbwerfen."""
    protokoll.append("SUDDEN DEATH (Mittelzone, 3 gegen 3, 3 Minuten)")
    vorher = (heim.punkte, gast.punkte)
    spieler = {"heim": 3, "gast": 3}
    pos, ergebnis, _ = spiele_zone("mitte", heim, gast, spieler, LAENGE / 2, -1, None,
                                   protokoll, SUDDEN_DEATH_ZEIT)
    if ergebnis in ("linie", "korb"):
        return heim if heim.punkte > vorher[0] else gast

    protokoll.append("KORBWERFEN (3 Werfer, 4 m)")
    quote = lambda t: 0.55 + (t.staerke - 50) / 400
    treffer_h = treffer_g = 0
    wurf = 0
    while True:
        wurf += 1
        th = random.random() < quote(heim)
        tg = random.random() < quote(gast)
        treffer_h += th
        treffer_g += tg
        protokoll.append(f"  Wurf {wurf}: {heim.name} {'Treffer' if th else 'daneben'}, "
                         f"{gast.name} {'Treffer' if tg else 'daneben'}  ({treffer_h}:{treffer_g})")
        if wurf >= 3 and treffer_h != treffer_g:
            return heim if treffer_h > treffer_g else gast
        # Vereinfachung Stufe 1: vorzeitiges Ende ("rechnerisch entschieden") wird nicht geprüft


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int)
    parser.add_argument("--cup", action="store_true")
    args = parser.parse_args()
    if args.seed is not None:
        random.seed(args.seed)
    spiele_spiel(Team("Heimteam", 60), Team("Gastteam", 55), cup=args.cup)
