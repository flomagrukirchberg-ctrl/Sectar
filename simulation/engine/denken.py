"""
Teil 2: Das Denken der Spieler.

Jeder Spieler entscheidet nach seiner Reaktionszeit neu (0,12 bis 0,5 s):
  1. Umschauen: Wen sieht er? (Spielübersicht = wie weit und wie breit er schaut,
     dazu gelegentlich ein Schulterblick nach hinten.)
  2. Möglichkeiten sammeln und jede bewerten.
  3. Wählen: nicht stur die beste, sondern zufällig gewichtet. Je besser seine
     Entscheidungsqualität, desto öfter nimmt er die beste. Kreativität macht
     ungewöhnliche Lösungen (Tricks, Steilpässe, Bogenpässe) attraktiver.

Träger:      laufen (geradeaus, ausweichen, abdrehen), warten/abschirmen,
             Tricks (Körpertäuschung, Übersteiger, Tempowechsel, Haken, Drehung),
             Pass, Steilpass, Bogenpass, Rollpass, Korbwurf.
Mitspieler:  freilaufen, in die Tiefe starten, hinterlaufen, sicher anbieten, Ball fordern.
Abwehr:      stellen (Abstand halten), zur Seite abdrängen, angreifen, Kugel herausschlagen,
             absichern (Staffelung), Mann- oder Raumdeckung, Passwege zustellen, zurückkommen.
"""

import math
import random

from feld import BREITE, LAENGE, KORB_ABSTAND, ziellinie, korb

TREFFER_WERT = 30.0     # so viel ist ein Treffer in der Bewertung "wert" (in Metern Raumgewinn)
VERLUST_WERT = 12.0     # so schlimm ist ein Ballverlust

TRICKS = {
    # art: (Dauer Finte, Dauer gesamt)
    "koerpertaeuschung": (0.30, 0.90),
    "uebersteiger": (0.45, 1.10),
    "tempowechsel": (0.50, 1.20),
    "haken": (0.00, 0.70),
    "drehung": (0.45, 1.00),
}
TRICK_NAMEN = {"koerpertaeuschung": "Körpertäuschung", "uebersteiger": "Übersteiger",
               "tempowechsel": "Tempowechsel", "haken": "Haken", "drehung": "Drehung"}


# ----------------------------------------------------------------------
# Hilfen
# ----------------------------------------------------------------------
def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def pos(s):
    return (s.x, s.y)


def abstand_punkt_strecke(p, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]
    l2 = ax * ax + ay * ay
    if l2 == 0:
        return dist(p, a), 0.0
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / l2))
    return dist(p, (a[0] + t * ax, a[1] + t * ay)), t


def sieht(s, o):
    """Sieht Spieler s den Spieler o gerade?"""
    d = dist(pos(s), pos(o))
    if d < 3.5:
        return True                      # nah genug, um ihn zu spüren/hören
    su = s.wert("spieluebersicht")
    sichtfeld = math.radians(110 + 110 * su)
    richtung = math.atan2(o.y - s.y, o.x - s.x)
    winkel = abs((richtung - s.blick + math.pi) % (2 * math.pi) - math.pi)
    if winkel <= sichtfeld / 2 and d <= 12 + 25 * su:
        return True
    return random.random() < 0.25 * su   # Schulterblick


def waehle(optionen, s):
    """optionen: Liste von (bewertung, name, ausführen). Gewichtet zufällig wählen."""
    if not optionen:
        return None
    temperatur = 0.3 + 2.5 * (1 - s.wert("entscheidung")) ** 2
    beste = max(o[0] for o in optionen)
    gewichte = [math.exp((o[0] - beste) / temperatur) for o in optionen]
    return random.choices(optionen, weights=gewichte)[0]


def im_feld(y, rand=0.0):
    return rand <= y <= BREITE - rand


def abfangpunkt(d, ziel):
    """Wo kann d den laufenden Gegner frühestens erreichen? (Verfolgungswinkel)"""
    v = d.max_tempo()
    for i in range(1, 41):
        zeit = i * 0.1
        px, py = ziel.x + ziel.vx * zeit, ziel.y + ziel.vy * zeit
        if math.hypot(px - d.x, py - d.y) / v + d.reaktion_sek() * 0.3 <= zeit:
            return px, py
    return ziel.x + ziel.vx * 4.0, ziel.y + ziel.vy * 4.0


def durchbruch(p, vmax, r, gegner, t_start=0.0, jetzt=0.0):
    """Wie sicher kommt ein Läufer von Punkt p bis über die Linie?
    Prüft mehrere Wege (gerade, schräg) und gibt den Vorsprung in Sekunden für den besten Weg zurück.
    Positiv = er ist überall vor den Gegnern dort, negativ = ein Gegner kommt vorher hin."""
    linie = ziellinie(r)
    beste = -9.0
    for dy in (0.0, -3.0, 3.0, -5.5, 5.5):
        zx = linie + r * 0.8
        zy = max(0.8, min(BREITE - 0.8, p[1] + dy))
        laenge = math.hypot(zx - p[0], zy - p[1])
        if laenge < 0.3:
            return 9.0
        knappste = 9.0
        for anteil in (0.25, 0.5, 0.75, 1.0):
            qx, qy = p[0] + (zx - p[0]) * anteil, p[1] + (zy - p[1]) * anteil
            ts = t_start + laenge * anteil / vmax
            for g in gegner:
                tg = math.hypot(g.x - qx, g.y - qy) / g.max_tempo() + g.reaktion_sek() * 0.6
                if jetzt < g.getaeuscht_bis:
                    tg += g.getaeuscht_bis - jetzt
                # Ein Verfolger von hinten muss ihn überholen, um ihn umwerfen zu dürfen
                if (g.x - p[0]) * r < -0.5:
                    tg += 0.5
                knappste = min(knappste, tg - ts)
        beste = max(beste, knappste)
    return beste


def wert_position(p, vmax, r, gegner, t_start=0.0, jetzt=0.0):
    """Wie gut ist es, mit der Kugel an Punkt p zu stehen? (gleicher Maßstab für Laufen und Passen)"""
    vorsprung = durchbruch(p, vmax, r, gegner, t_start, jetzt)
    chance = max(0.0, min(1.0, 0.5 + vorsprung * 0.9))      # 0 s Vorsprung = 50:50
    bis = max(0.0, (ziellinie(r) - p[0]) * r)
    frei = min([math.hypot(g.x - p[0], g.y - p[1]) for g in gegner] or [9.0])
    # Ein Treffer jetzt ist mehr wert als einer später: jede Sekunde bis zur Linie kostet etwas.
    # Ohne das sind "sicher" und "noch sicherer" gleich viel wert, und der Spieler trödelt.
    zeit_bis_linie = t_start + bis / vmax
    return chance * (TREFFER_WERT - 1.5 * zeit_bis_linie) + (1 - chance) * (-bis * 0.4 + min(frei, 5.0) * 0.6)


def zeit_bis(s, p):
    return dist(pos(s), p) / s.max_tempo() + s.reaktion_sek() * 0.5


# ----------------------------------------------------------------------
# Haupteinstieg: jeden Schritt aufgerufen
# ----------------------------------------------------------------------
def alle_denken(zone):
    t = zone.t
    k = zone.kugel
    # laufende Tricks und Täuschungen weiterführen
    for s in zone.alle:
        if s.manoever is not None:
            _manoever_schritt(zone, s)
        elif t < s.getaeuscht_bis:
            pass   # Ziel wurde beim Hereinfallen gesetzt, er läuft der Finte hinterher

    if zone.ruhend_fuer is not None:
        _nach_aus(zone)
        return

    team_besitz = zone.besitz()
    if team_besitz is None:
        _freie_kugel(zone)
        return

    traeger = k.traeger
    angriff, abwehr = team_besitz, zone.gegner(team_besitz)
    rollen = _abwehr_rollen(zone, abwehr, angriff, traeger)

    for s in zone.alle:
        if s.manoever is not None or t < s.getaeuscht_bis or s.liegt(t) and s is not traeger:
            continue
        if t < s.naechste_entscheidung:
            continue
        s.naechste_entscheidung = t + s.reaktion_sek() * random.uniform(0.8, 1.2)
        if s is traeger:
            _traeger(zone, s)
        elif s.team is angriff:
            _mitspieler(zone, s, traeger)
        else:
            _verteidiger(zone, s, traeger, rollen.get(s, ("raum", None)))


# ----------------------------------------------------------------------
# Träger
# ----------------------------------------------------------------------
def _gefahr(zone, s, p, zeit_s, gegner):
    """Wie gefährlich ist Punkt p für den Träger? (0 = sicher, 1+ = Gegner ist vorher dort)"""
    g_sum = 0.0
    r = s.team.richtung
    for g in gegner:
        if g.liegt(zone.t):
            continue
        # Wer hinter dem Träger ist, darf ihn nicht umwerfen, nur nach der Kugel schlagen
        hinten = (g.x - s.x) * r < -0.5
        tg = dist(pos(g), p) / g.max_tempo() + g.reaktion_sek()
        if zone.t < g.getaeuscht_bis:
            tg += g.getaeuscht_bis - zone.t
        vorsprung = tg - zeit_s
        if vorsprung < 1.2:
            g_sum += math.exp(-max(vorsprung, -1.0) * 1.6) * 0.35 * (0.4 if hinten else 1.0)
    return g_sum


def _traeger(zone, s):
    t = zone.t
    r = s.team.richtung
    linie = ziellinie(r)
    gegner_alle = [g for g in zone.gegner(s.team).spieler if not g.liegt(t)]
    gegner = [g for g in gegner_alle if sieht(s, g)]
    mitspieler = [m for m in s.team.spieler if m is not s and not m.liegt(t) and (sieht(s, m) or m.fordert_ball)]
    vmax = s.max_tempo(True)
    optionen = []
    risiko = 0.3 + 0.7 * s.wert("risikobereitschaft")
    kreativ = s.wert("kreativitaet")

    if s.liegt(t):
        # Am Boden: nur passen oder warten
        for o in _pass_optionen(zone, s, mitspieler, gegner_alle, risiko):
            optionen.append(o)
        optionen.append((0.0, "aufstehen", lambda: None))
        wahl = waehle(optionen, s)
        s.plan = wahl[1]
        wahl[2]()
        return

    hier_gefahr = _gefahr(zone, s, pos(s), 0.0, gegner)
    wert_hier = wert_position(pos(s), vmax, r, gegner, 0.0, t)
    # Tragezeit-Grenze: kurz vor Ablauf muss er abspielen
    import zone as zone_modul
    limit = zone_modul.TRAGE_LIMIT
    if limit is not None and t - getattr(s, "hat_kugel_seit", t) > limit - 0.8:
        pass_opt = _pass_optionen(zone, s, mitspieler, gegner_alle, risiko)
        if pass_opt:
            wahl = waehle(pass_opt, s)
            s.plan = wahl[1]
            wahl[2]()
            return
    vorne = [g for g in gegner if (g.x - s.x) * r > -0.5]
    naechster = min(vorne, key=lambda g: dist(pos(g), pos(s))) if vorne else None

    # --- Laufen in verschiedene Richtungen ---
    for winkel_grad in (-80, -55, -30, -12, 0, 12, 30, 55, 80, 135, 180, -135):
        w = math.radians(winkel_grad)
        richtung = (0.0 if r == 1 else math.pi) + w
        laenge = 4.0
        p = (s.x + math.cos(richtung) * laenge, s.y + math.sin(richtung) * laenge)
        zeit = laenge / vmax
        gefahr = _gefahr(zone, s, p, zeit, gegner)
        wert = wert_position(p, vmax, r, gegner, zeit, t) - gefahr * VERLUST_WERT * (1.1 - 0.5 * risiko)
        # Seitenlinie = Ballverlust
        if not im_feld(p[1], 0.6):
            wert -= 10.0
        elif not im_feld(p[1], 1.5):
            wert -= 2.0
        ziel = (s.x + math.cos(richtung) * 8, s.y + math.sin(richtung) * 8)
        name = "laufen" if abs(winkel_grad) <= 12 else ("ausweichen" if abs(winkel_grad) <= 80 else "abdrehen")
        optionen.append((wert, name, _lauf(s, ziel, 1.0)))

    # --- Warten / abschirmen (Zeit gewinnen, bis Mitspieler kommen) ---
    wert = wert_hier - hier_gefahr * VERLUST_WERT * 0.6 + (1.0 if mitspieler else 0) - 1.5
    optionen.append((wert, "abschirmen", _lauf(s, (s.x - r * 0.5, s.y), 0.4)))

    # --- Tricks gegen den nächsten Gegner vor ihm ---
    # nur wenn ein Gegner wirklich vor ihm steht/auf ihn zukommt, und nicht Trick auf Trick
    if naechster is not None and t - getattr(s, "letzter_trick", -9) > 2.5 and t > getattr(s, "einwurf_bis", -1):
        d = dist(pos(naechster), pos(s))
        for art in TRICKS:
            if art == "drehung" and d > 1.8:
                continue
            if art in ("uebersteiger", "koerpertaeuschung") and not (1.5 < d < 5.0):
                continue
            if art == "haken" and (d > 4.5 or s.tempo() < 3):
                continue
            if art == "tempowechsel" and not (2.5 < d < 7.0):
                continue
            p = _trick_chance(s, naechster, art)
            # Gelingt der Trick, ist dieser Gegner für einen Moment aus dem Spiel.
            # Ausbruch auf die Seite, auf der der Weg (mit allen anderen Gegnern) besser ist.
            ohne = [g for g in gegner if g is not naechster]
            seiten = []
            for seite in (1.0, -1.0):
                py = max(0.8, min(BREITE - 0.8, s.y + seite * 2.5))
                seiten.append((wert_position((s.x + r * 3.0, py), vmax, r, ohne, 0.6, t), seite))
            danach, ausbruch = max(seiten)
            wert = p * danach - (1 - p) * VERLUST_WERT * 0.6 + kreativ * 1.0 - 1.0
            optionen.append((wert, f"trick:{art}", _trick_start(zone, s, naechster, art, p, ausbruch)))

    # --- Pässe ---
    optionen += _pass_optionen(zone, s, mitspieler, gegner_alle, risiko)

    # --- Korbwurf ---
    kx, ky = korb(r)
    dk = math.hypot(kx - s.x, ky - s.y)
    bis_linie = (linie - s.x) * r
    if 4.5 < dk < 14 and bis_linie > 0.5:
        p = max(0.03, 0.12 + 0.55 * s.wert("korbwurf") - (dk - 5) * 0.035)
        if hier_gefahr > 0.3:
            p *= 0.6 + 0.4 * s.wert("korbwurf_druck")
        wert = p * TREFFER_WERT * 2.0 - (1 - p) * VERLUST_WERT * 1.6 - 4.0
        optionen.append((wert, "korbwurf", lambda: zone.korbwurf(s)))

    wahl = waehle(optionen, s)
    s.plan = wahl[1]
    wahl[2]()


def _lauf(s, ziel, tempo):
    def ausfuehren():
        s.ziel = ziel
        s.tempo_wunsch = tempo
        s.schaut_auf = None
    return ausfuehren


def _pass_optionen(zone, s, mitspieler, gegner, risiko):
    """Für jeden gesehenen Mitspieler mehrere Passarten bewerten."""
    r = s.team.richtung
    linie = ziellinie(r)
    optionen = []
    max_weite = 8.0 + 7.0 * s.wert("wurfkraft")
    for m in mitspieler:
        if m.liegt(zone.t) or dist(pos(s), pos(m)) < 2.0:
            continue
        kandidaten = []
        # direkter Pass (vorhalten auf seinen Laufweg)
        d = dist(pos(s), pos(m))
        tf = 0.35 + d / 13.0
        kandidaten.append(("pass", (m.x + m.vx * tf, m.y + m.vy * tf), tf))
        if d < 7:
            kandidaten.append(("rollpass", (m.x + m.vx * d / 6, m.y + m.vy * d / 6), d / 6.0 + 0.2))
        # Steilpass: in den Raum vor ihn, Richtung gegnerische Linie
        for vor in (4.0, 7.0):
            zx = m.x + r * vor + m.vx * 0.3
            zy = m.y + m.vy * 0.5
            zx = min(zx, linie + 4.0) if r == 1 else max(zx, linie - 4.0)
            if (zx - s.x) * r < 2.0:
                continue                # ein Steilpass geht immer nach vorne
            dz = math.hypot(zx - s.x, zy - s.y)
            kandidaten.append(("steilpass", (zx, zy), 0.45 + dz / 13.0))
        # Bogenpass: hoch über einen Gegner (langsamer, aber über den Passweg drüber)
        kandidaten.append(("bogenpass", (m.x + m.vx * (0.8 + d / 9), m.y + m.vy * (0.8 + d / 9)), 0.8 + d / 9.0))

        for art, ziel, flug in kandidaten:
            dz = dist(pos(s), ziel)
            if dz < 2.5 or dz > max_weite or not im_feld(ziel[1], 0.3):
                continue
            p = _pass_erfolg(zone, s, m, ziel, flug, art, gegner)
            if p < 0.05:
                continue
            if (ziel[0] - linie) * r > 0.3:
                nachher = TREFFER_WERT                    # Fang hinter der Linie = Treffer
            else:
                nachher = wert_position(ziel, m.max_tempo(True), r, gegner, flug + 0.3, zone.t)
            wert = p * nachher - (1 - p) * VERLUST_WERT * (1.2 - 0.6 * risiko)
            if art in ("steilpass", "bogenpass"):
                wert += s.wert("kreativitaet") * 0.5
            if m.fordert_ball:
                wert += 1.0
            optionen.append((wert, f"{art}:{m.nummer}", _pass_ausfuehren(zone, s, m, ziel, art, flug)))
    return optionen


def _pass_erfolg(zone, s, m, ziel, flug, art, gegner):
    """Wahrscheinlichkeit, dass der Pass ankommt (Empfänger erreicht den Punkt, keiner fängt ab)."""
    # Erreicht der Empfänger den Punkt rechtzeitig?
    t_m = dist(pos(m), ziel) / m.max_tempo() + m.reaktion_sek() * (0.3 if m.fordert_ball else 0.7)
    if art == "steilpass":
        t_m -= 0.2 * m.wert("laufweg_timing")
    erreichen = 1.0 if t_m <= flug + 0.2 else max(0.0, 1.0 - (t_m - flug - 0.2) * 1.2)
    # Kann ein Gegner den Ball unterwegs abfangen?
    abfang = 0.0
    richtung = math.atan2(ziel[1] - s.y, ziel[0] - s.x)
    for g in gegner:
        if g.liegt(zone.t):
            continue
        # Steht ein Gegner direkt am Werfer in Passrichtung, blockt er den Ball sofort
        dg = dist(pos(g), pos(s))
        if dg < 2.5:
            w = abs((math.atan2(g.y - s.y, g.x - s.x) - richtung + math.pi) % (2 * math.pi) - math.pi)
            # Abstand des Gegners zur Flugbahn auf den ersten Metern
            seitlich = dg * math.sin(min(w, math.pi / 2))
            if dg < 1.2 and w < math.radians(50):
                abfang = max(abfang, 0.95)          # direkt in den Gegner hinein
            elif w < math.radians(90) and seitlich < 1.0 + 0.3 * g.spannweite:
                abfang = max(abfang, 0.6 + 0.3 * g.wert("abfangen"))
        for anteil in (0.35, 0.6, 0.85, 1.0):
            px = s.x + (ziel[0] - s.x) * anteil
            py = s.y + (ziel[1] - s.y) * anteil
            if art == "bogenpass" and anteil < 0.85:
                continue                 # in der Mitte ist ein Bogenpass zu hoch
            if art == "rollpass" or True:
                pass
            tb = flug * anteil
            tg = dist(pos(g), (px, py)) / g.max_tempo() + g.reaktion_sek()
            if tg < tb + 0.15:
                abfang = max(abfang, 0.35 + 0.4 * g.wert("abfangen") if anteil < 1.0 else 0.4)
    genau = {"pass": "pass_kurz", "steilpass": "steilpass", "bogenpass": "bogenpass", "rollpass": "rollpass"}[art]
    fang = 0.55 + 0.4 * (m.wert("fangen_lauf") if m.tempo() > 3 else m.wert("fangen_stand"))
    return erreichen * (1 - abfang) * fang * (0.75 + 0.25 * s.wert(genau))


def _pass_ausfuehren(zone, s, m, ziel, art, flug):
    def ausfuehren():
        zone.passen(s, m, ziel, art, flug)
        m.plan = "ball_annehmen"
        m.ziel = ziel
        m.tempo_wunsch = 1.0
        m.fordert_ball = False
        # Ein verdeckter Pass: die Abwehr reagiert später
        if random.random() < 0.4 * s.wert("verdeckter_pass"):
            for g in zone.gegner(s.team).spieler:
                g.naechste_entscheidung = max(g.naechste_entscheidung, zone.t + 0.25)
    return ausfuehren


# ----------------------------------------------------------------------
# Tricks
# ----------------------------------------------------------------------
def _trick_chance(s, g, art):
    angriff = 0.7 * s.wert(art) + 0.3 * s.wert("wendigkeit")
    abwehr = 0.5 * g.wert("tricks_erkennen") + 0.3 * g.wert("reaktionszeit") + 0.2 * g.wert("gleichgewicht")
    return max(0.08, min(0.85, 0.42 + 0.75 * (angriff - abwehr)))


def _trick_start(zone, s, g, art, p, ausbruch):
    def ausfuehren():
        t = zone.t
        r = s.team.richtung
        fake, gesamt = TRICKS[art]
        # Finte zur einen Seite, echter Ausbruch zur Seite mit dem freieren Weg
        seite = -ausbruch
        geglueckt = random.random() < p
        s.letzter_trick = t
        s.manoever = {"art": art, "gegner": g, "start": t, "wechsel": t + fake, "ende": t + gesamt,
                      "seite": seite, "geglueckt": geglueckt}
        zone.statistik["finten"] += 1
        if geglueckt:
            zone.statistik["finten_geglueckt"] += 1
            # Der Verteidiger fällt herein: er läuft in die falsche Richtung
            dauer = fake + 0.35 + 0.45 * (1 - g.wert("reaktionszeit"))
            g.getaeuscht_bis = t + dauer
            g.ziel = (g.x - r * 0.5, g.y + seite * 3.0)
            g.tempo_wunsch = 1.0
            if art in ("uebersteiger", "drehung"):
                g.stolpert_bis = t + fake + 0.3 * (1 - g.wert("gleichgewicht"))
            g.manoever = None
            zone.log(f"{TRICK_NAMEN[art]} von {zone.name(s)} - {zone.name(g)} fällt darauf herein")
        else:
            zone.log(f"{TRICK_NAMEN[art]} von {zone.name(s)} - {zone.name(g)} lässt sich nicht täuschen")
    return ausfuehren


def _manoever_schritt(zone, s):
    m = s.manoever
    t = zone.t
    if zone.kugel.traeger is not s or s.liegt(t) or t >= m["ende"]:
        s.manoever = None
        s.naechste_entscheidung = t
        return
    r = s.team.richtung
    art, seite = m["art"], m["seite"]
    # Taucht ein anderer Gegner direkt vor ihm auf, bricht er den Trick ab und denkt neu
    for g in zone.gegner(s.team).spieler:
        if g is not m["gegner"] and not g.liegt(t) and dist(pos(g), pos(s)) < 2.5 and (g.x - s.x) * r > 0:
            s.manoever = None
            s.naechste_entscheidung = t
            return
    if t < m["wechsel"]:
        # Finte: in die falsche Richtung antäuschen
        if art == "tempowechsel":
            s.ziel, s.tempo_wunsch = (s.x + r * 2, s.y), 0.25
        elif art == "drehung":
            g = m["gegner"]
            s.ziel, s.tempo_wunsch = (g.x + r * 0.8, g.y - seite * 1.2), 0.6
        else:
            s.ziel = (s.x + r * 1.0, s.y + seite * 2.0)
            s.tempo_wunsch = 0.55 if art == "uebersteiger" else 0.75
    else:
        # Antritt auf die andere Seite bzw. nach vorne
        if art == "tempowechsel":
            s.ziel = (s.x + r * 8, s.y)
        elif art == "haken":
            s.ziel = (s.x + r * 3.0, s.y - seite * 4.0)
        else:
            s.ziel = (s.x + r * 6.0, s.y - seite * 2.5)
        s.tempo_wunsch = 1.0
    s.ziel = (s.ziel[0], max(0.5, min(BREITE - 0.5, s.ziel[1])))


# ----------------------------------------------------------------------
# Mitspieler ohne Kugel
# ----------------------------------------------------------------------
def _mitspieler(zone, m, traeger):
    t = zone.t
    k = zone.kugel
    if m.plan == "ball_annehmen" and k.frei() and k.wurf and k.wurf.get("empfaenger") is m:
        m.ziel = k.landepunkt()
        m.tempo_wunsch = 1.0
        m.schaut_auf = None
        return
    m.schaut_auf = None
    r = m.team.richtung
    linie = ziellinie(r)
    gegner = [g for g in zone.gegner(m.team).spieler if not g.liegt(t)]
    andere = [o for o in m.team.spieler if o is not m and o is not traeger]
    optionen = []
    for vor in (-4.0, 3.0, 7.0, 12.0, 18.0):
        for y in (1.5, 4.0, 6.0, 8.0, 10.5):
            px = traeger.x + r * vor
            px = min(px, linie + 3.5) if r == 1 else max(px, linie - 3.5)
            p = (px, y)
            t_m = dist(pos(m), p) / m.max_tempo()
            t_g = min([dist(pos(g), p) / g.max_tempo() for g in gegner] or [9])
            frei = max(-2.0, min(3.0, t_g - t_m))
            weg, _ = min([abstand_punkt_strecke(pos(g), pos(traeger), p) for g in gegner] or [(9, 0)])
            gewinn = max(-5.0, min(20.0, (px - traeger.x) * r))
            wert = (frei * 1.5 * (0.5 + m.wert("freilaufen"))
                    + wert_position(p, m.max_tempo(True), r, gegner, t_m, t) * 0.35 * (0.5 + m.wert("luecken_erkennen")))
            if weg < 1.5:
                wert -= 3.0
            for o in andere:
                if dist(o.ziel, p) < 3.5:
                    wert -= 3.0
            if dist(pos(traeger), p) < 3.0:
                wert -= 4.0
            name = "anbieten_hinten" if vor < 0 else ("tiefe" if vor >= 12 else "freilaufen")
            optionen.append((wert, name, p))
    # Hinterlaufen: hinter dem Träger vorbei auf die andere Seite
    if dist(pos(m), pos(traeger)) < 9:
        andere_seite = BREITE - traeger.y
        p = (traeger.x + r * 5.0, max(1.5, min(BREITE - 1.5, andere_seite)))
        wert = 2.0 + 5.0 * m.wert("hinterlaufen") - (2.0 if (m.x - traeger.x) * r > 2 else 0)
        optionen.append((wert, "hinterlaufen", p))
    wahl = waehle([(o[0], o[1], o) for o in optionen], m)
    _, name, p = wahl[2]
    m.plan = name
    m.ziel = p
    # Timing: wer gut timt, startet in die Tiefe erst, wenn der Träger Zeit zum Passen hat
    m.tempo_wunsch = 1.0 if name in ("tiefe", "hinterlaufen") else 0.75
    m.fordert_ball = random.random() < 0.5 * m.wert("ball_fordern") and name != "anbieten_hinten"


# ----------------------------------------------------------------------
# Abwehr
# ----------------------------------------------------------------------
def _abwehr_rollen(zone, abwehr, angriff, traeger):
    """Wer macht Druck auf den Träger, wer sichert ab, wer deckt wen?"""
    t = zone.t
    ra = angriff.richtung
    frei = [d for d in abwehr.spieler if not d.liegt(t)]
    rollen = {}
    if not frei:
        return rollen

    def vor_ihm(d):
        return (d.x - traeger.x) * ra

    def druck_zeit(d):
        ziel = (traeger.x + ra * 1.5, traeger.y)
        strafe = 0 if vor_ihm(d) > -0.5 else 1.5
        if t < d.getaeuscht_bis:
            strafe += 1.0
        return zeit_bis(d, ziel) + strafe

    erster = min(frei, key=druck_zeit)
    rollen[erster] = ("druck", traeger)
    rest = [d for d in frei if d is not erster]
    gegenspieler = [a for a in angriff.spieler if a is not traeger and not a.liegt(t)]
    # Absichern: wenn mehr Verteidiger als freie Angreifer, oder der Beste im Absichern
    if rest and (len(rest) > len(gegenspieler) or traeger.tempo() > 4.0):
        zweiter = max(rest, key=lambda d: d.wert("absichern") - zeit_bis(d, pos(traeger)) * 0.15)
        if len(rest) > len(gegenspieler) or random.random() < 0.3 * zweiter.wert("absichern"):
            rollen[zweiter] = ("absichern", traeger)
            rest.remove(zweiter)
    # Deckung: gefährlichste Angreifer zuerst (nah an der Linie)
    gegenspieler.sort(key=lambda a: (ziellinie(ra) - a.x) * ra)
    for a in gegenspieler:
        if not rest:
            break
        d = min(rest, key=lambda d: dist(pos(d), pos(a)))
        rest.remove(d)
        rollen[d] = ("mann", a)
    for d in rest:
        rollen[d] = ("raum", None)
    return rollen


def _verteidiger(zone, d, traeger, rolle):
    t = zone.t
    k = zone.kugel
    ra = traeger.team.richtung              # Angriffsrichtung des Gegners
    art, ziel_spieler = rolle
    # Fliegt ein Pass? Wer kann, geht zur Kugel.
    if k.frei() and k.wurf and k.wurf.get("art") in ("pass", "steilpass", "bogenpass", "rollpass"):
        lp = k.landepunkt()
        if zeit_bis(d, lp) < 1.2 + d.wert("antizipation") * 0.6:
            d.ziel, d.tempo_wunsch, d.plan = lp, 1.0, "abfangen"
            return

    d.schaut_auf = (traeger.x, traeger.y)
    if art == "druck":
        _druck_machen(zone, d, traeger, ra)
    elif art == "absichern":
        # Schräg hinter dem ersten Verteidiger, zwischen Träger und Linie
        abstand = 4.0 + 2.0 * (1 - d.wert("absichern"))
        mitte = BREITE / 2
        y = traeger.y + (mitte - traeger.y) * 0.3
        d.ziel = (traeger.x + ra * abstand + traeger.vx * 0.4, y)
        d.tempo_wunsch, d.plan = 0.9, "absichern"
    elif art == "mann":
        a = ziel_spieler
        vorsprung = 1.0 + 2.0 * (1 - d.wert("manndeckung"))
        # Passweg zustellen: etwas Richtung Träger rücken
        anteil = 0.25 * d.wert("passwege_lesen")
        zx = a.x + ra * vorsprung + (traeger.x - a.x) * anteil + a.vx * 0.3 * d.wert("antizipation")
        zy = a.y + (traeger.y - a.y) * anteil + a.vy * 0.3 * d.wert("antizipation")
        d.ziel, d.tempo_wunsch, d.plan = (zx, zy), 1.0, "manndeckung"
    else:
        # Raumdeckung: den gefährlichsten Raum zwischen Träger und Linie schließen
        tiefe = 8.0 - 3.0 * d.wert("raumdeckung")
        d.ziel = (traeger.x + ra * tiefe, BREITE / 2 + (traeger.y - BREITE / 2) * 0.4)
        d.tempo_wunsch, d.plan = 0.85, "raumdeckung"
    d.ziel = (d.ziel[0], max(-0.5, min(BREITE + 0.5, d.ziel[1])))


def _druck_machen(zone, d, tr, ra):
    """Der Verteidiger am Träger: stellen, abdrängen, angreifen oder herausschlagen."""
    t = zone.t
    abstand = dist(pos(d), pos(tr))
    vor_ihm = (d.x - tr.x) * ra
    # Liegt der Träger am Boden, ist er wehrlos: davor stellen und warten, bis er aufsteht
    if tr.liegt(t):
        d.ziel = (tr.x + ra * 1.8, tr.y)
        d.tempo_wunsch, d.plan, d.schaut_auf = 0.8, "warten", (tr.x, tr.y)
        return
    # Wer den Träger festhält, bleibt dran und versucht ihn umzuwerfen
    if t < getattr(tr, "festgehalten_bis", 0) and getattr(tr, "festhalter", None) is d:
        d.ziel, d.tempo_wunsch, d.plan, d.schaut_auf = (tr.x, tr.y), 1.0, "angreifen", (tr.x, tr.y)
        d.plan_bis = t + 0.5
        return
    # Festlegung: Wer sich zum Zupacken entschieden hat, zieht das kurz durch
    if d.plan in ("angreifen", "herausschlagen") and t < getattr(d, "plan_bis", 0) and abstand < 3.5:
        d.ziel = abfangpunkt(d, tr)
        d.tempo_wunsch = 1.0
        d.schaut_auf = (tr.x, tr.y)
        return
    optionen = []
    mitte = BREITE / 2
    # Abdrängen: innen stehen, damit der Träger nach außen zur Seitenlinie muss
    innen = 1.0 if tr.y > mitte else -1.0
    versatz = -innen * 0.9 * d.wert("abdraengen")

    if vor_ihm > -0.5:
        # Stellen: Abstand halten, mitgehen, auf den Moment warten
        luecke = 1.2 + 1.3 * d.wert("geduld")
        ziel = (tr.x + ra * luecke + tr.vx * 0.35, tr.y + tr.vy * 0.35 + versatz)
        wert = 2.0 + 3.0 * d.wert("geduld") + 2.0 * d.wert("stellungsspiel")
        optionen.append((wert, "stellen", ziel, 1.0))
        # Angreifen: lohnt sich, wenn der Träger langsam ist, an der Seite klebt, nah an der Linie
        # ist oder ein Kollege absichert
        gelegenheit = 0.0
        if tr.tempo() < 2.5:
            gelegenheit += 3.0
        if not im_feld(tr.y, 2.0):
            gelegenheit += 2.5
        if (ziellinie(ra) - tr.x) * ra < 8:
            gelegenheit += 4.0
        if tr.manoever is not None:
            gelegenheit += 1.5
        if abstand < 2.2:
            gelegenheit += 3.0
        # Kommt der Träger schneller auf ihn zu, als er rückwärts laufen kann? Dann jetzt zupacken.
        annaeherung = -(tr.vx * (d.x - tr.x) + tr.vy * (d.y - tr.y)) / max(abstand, 0.1) * -1
        if annaeherung > d.max_tempo() * 0.45:
            gelegenheit += 3.0
        wert = gelegenheit + 2.0 * d.wert("umwerfen") - 3.0 * d.wert("geduld") + 1.0
        optionen.append((wert, "angreifen", abfangpunkt(d, tr), 1.0))
    else:
        # Neben oder hinter dem Träger:
        # a) Verfolgungswinkel: dorthin laufen, wo er ihn seitlich erwischt (von der Seite ist erlaubt)
        px, py = abfangpunkt(d, tr)
        seitlich = vor_ihm > -2.5 and abs(d.y - tr.y) < 4.0
        # Direkt hinter ihm darf er nicht angreifen (nur Kugel herausschlagen)
        direkt_hinter = abstand < 1.8 and not zone._von_vorne(d, tr)
        if seitlich:
            wert = 5.0 + 3.0 * d.wert("zurueckkommen") + 2.0 * d.wert("umwerfen") - (5.0 if direkt_hinter else 0.0)
            optionen.append((wert, "angreifen", (px, py), 1.0))
        # b) zurückkommen: wieder vor ihn, Richtung eigene Linie
        zx, zy = tr.x + tr.vx * 0.8 + ra * 4.0, tr.y + tr.vy * 0.8
        wert = 3.0 + 3.0 * d.wert("zurueckkommen")
        optionen.append((wert, "zurueckkommen", (zx, zy), 1.0))
    if abstand < 3.0 and vor_ihm < 0.5:
        # Herausschlagen vor allem von der Seite oder von hinten (von vorne packt man zu)
        wert = 1.5 + 4.0 * d.wert("herausschlagen") + (2.5 if vor_ihm <= -0.5 else 0)
        optionen.append((wert, "herausschlagen", (tr.x + tr.vx * 0.2, tr.y + tr.vy * 0.2), 1.0))

    wahl = waehle([(o[0], o[1], o) for o in optionen], d)
    _, name, ziel, tempo = wahl[2]
    d.plan = name
    d.ziel = ziel
    d.tempo_wunsch = tempo
    d.schaut_auf = None if name == "zurueckkommen" else (tr.x, tr.y)
    if name in ("angreifen", "herausschlagen"):
        d.plan_bis = t + 0.5 + 0.4 * d.wert("disziplin")


# ----------------------------------------------------------------------
# Freie Kugel und nach Aus
# ----------------------------------------------------------------------
def _freie_kugel(zone):
    """Freie oder fliegende Kugel: Wer sie (fast) rechtzeitig erreicht, geht hin.
    Die anderen sichern torseitig ab - mit Blick zur Kugel, damit sie reagieren können."""
    k = zone.kugel
    t = zone.t
    ziel = k.landepunkt()
    empfaenger = k.wurf.get("empfaenger") if k.wurf else None
    # Wie lange fliegt die Kugel noch?
    if k.am_boden():
        restflug = 0.0
    else:
        restflug = (k.vz + math.sqrt(max(0.0, k.vz * k.vz + 2 * 9.81 * max(k.z - 1.2, 0)))) / 9.81
    for team in zone.teams:
        frei = [s for s in team.spieler if not s.liegt(t) and t >= s.getaeuscht_bis]
        frei.sort(key=lambda s: zeit_bis(s, ziel))
        eigene = ziellinie(-team.richtung)
        for i, s in enumerate(frei):
            erreichbar = zeit_bis(s, ziel) < restflug + 0.4 + 0.3 * s.wert("antizipation")
            if s is empfaenger or i < 2 or erreichbar:
                s.ziel, s.tempo_wunsch, s.plan = ziel, 1.0, "zur_kugel"
                s.schaut_auf = None
                continue
            # Absichern: 4-6 m torseitig der Kugel, nicht irgendwo weit hinten
            tiefe = 4.0 + 2.0 * s.wert("stellungsspiel")
            richtung_eigene = 1.0 if eigene > ziel[0] else -1.0
            zx = ziel[0] + richtung_eigene * tiefe
            zy = ziel[1] + (s.y - ziel[1]) * 0.5
            s.ziel = (zx, max(0.8, min(BREITE - 0.8, zy)))
            s.tempo_wunsch, s.plan = 0.9, "absichern"
            # Weit weg: umdrehen und sprinten. Nah dran: Blick zur Kugel (rückwärts/seitwärts)
            s.schaut_auf = None if dist(pos(s), s.ziel) > 6.0 else (k.x, k.y)


def _nach_aus(zone):
    k = zone.kugel
    team = zone.ruhend_fuer
    t = zone.t
    stehend = [s for s in team.spieler if not s.liegt(t)]
    if not stehend:
        return   # alle liegen gerade, kurz warten
    holer = min(stehend, key=lambda s: dist(pos(s), (k.x, k.y)))
    holer.ziel, holer.tempo_wunsch = (k.x, k.y), 1.0
    for s in team.spieler:
        if s is not holer:
            s.ziel = (k.x + team.richtung * 6, BREITE / 2 + (s.y - BREITE / 2) * 0.8)
            s.tempo_wunsch = 0.6
    abstand = zone.ruhend_abstand
    for g in zone.gegner(team).spieler:
        d = dist(pos(g), (k.x, k.y))
        if d < abstand + 0.5:
            g.ziel = (k.x + (g.x - k.x) / (d or 0.1) * (abstand + 1.0), k.y + (g.y - k.y) / (d or 0.1) * (abstand + 1.0))
        else:
            g.ziel = (k.x + team.richtung * (abstand + 1.0), g.y)
        g.schaut_auf = (k.x, k.y)
        g.tempo_wunsch = 0.6
