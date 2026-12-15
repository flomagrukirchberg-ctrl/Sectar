"""
Prüfprogramm: spielt viele Zonen und zählt automatisch unsinniges Verhalten.

    python pruefen.py          (300 Zonen, 3 gegen 3)
    python pruefen.py 500
    python pruefen.py 300 --clips   (speichert zu jeder Prüfung ein Beispiel-Video in fehler_clips/)

So müssen Fehler nicht einzeln in Clips gesucht werden. Jede Prüfung zählt,
wie oft etwas passiert, das ein echter Spieler (fast) nie machen würde.
"""

from collections import Counter
import math
import random
import sys

import denken
from start import testteams
from zone import Zone

zahlen = [a for a in sys.argv[1:] if a.isdigit()]
anzahl = int(zahlen[0]) if zahlen else 300
zaehler = {
    "Pass nach hinten, obwohl Weg nach vorne frei": 0,
    "Träger mit freiem Weg läuft nicht nach vorne": 0,
    "Träger läuft selbst ins Aus": 0,
    "Ineinanderstehen länger als 1 s": 0,
    "Pass direkt in einen Gegner (abgefangen < 2 m)": 0,
    "Sichere Chance vergeben (freier Weg, trotzdem kein Treffer)": 0,
}
entscheidungen = 0
beispiele = {}          # Prüfung -> Startzahl einer Zone, in der es passiert ist (für Fehler-Clips)
weg_schauen = [0, 0]   # [schaut weg, alle Momente] - stehende Spieler nahe einer freien Kugel
zonen_dauer = 0.0
offensive = Counter()
startseed = next((int(a.split("=")[1]) for a in sys.argv if a.startswith("--start=")), 10000)

for i in range(anzahl):
    random.seed(startseed + i)
    vorher = dict(zaehler)
    ta, tb = testteams(3, 3)
    z = Zone(ta, tb)
    original = denken.waehle
    zustand = {"still": 0, "frei_seit": None, "chance": None}

    def waehle(optionen, s, z=z):
        global entscheidungen
        wahl = original(optionen, s)
        if s is z.kugel.traeger and not s.liegt(z.t):
            entscheidungen += 1
            r = s.team.richtung
            gegner = [g for g in z.gegner(s.team).spieler if not g.liegt(z.t)]
            frei = denken.durchbruch((s.x, s.y), s.max_tempo(True), r, gegner, 0.0, z.t) > 0.3
            art = wahl[1].split(":")[0]
            if art in ("pass", "steilpass", "bogenpass", "rollpass"):
                nr = int(wahl[1].split(":")[1])
                m = [p for p in s.team.spieler if p.nummer == nr][0]
                if (m.x - s.x) * r < -1 and frei:
                    zaehler["Pass nach hinten, obwohl Weg nach vorne frei"] += 1
        return wahl

    denken.waehle = waehle
    orig_auf = z._aufzeichnen

    def aufzeichnen(z=z):
        orig_auf()
        if z.ende_bei is not None:
            return
        k = z.kugel
        if k.frei() and z.ruhend_fuer is None:
            for s in z.alle:
                if not s.liegt(z.t) and s.tempo() < 0.8 and math.hypot(k.x - s.x, k.y - s.y) < 12:
                    weg_schauen[1] += 1
                    w = abs((math.atan2(k.y - s.y, k.x - s.x) - s.blick + math.pi) % (2 * math.pi) - math.pi)
                    # nur zählen, wenn er schon länger als 0,5 s wegschaut (nicht beim Umdrehen)
                    s._weg = getattr(s, "_weg", 0) + 1 if w > math.radians(100) else 0
                    if s._weg > 10:
                        weg_schauen[0] += 1
        tr = z.kugel.traeger
        if tr and not tr.liegt(z.t):
            r = tr.team.richtung
            gegner = [g for g in z.gegner(tr.team).spieler if not g.liegt(z.t)]
            nah = any(math.hypot(g.x - tr.x, g.y - tr.y) < 0.8 for g in gegner)
            zustand["still"] = zustand["still"] + 1 if (nah and tr.tempo() < 1.0) else 0
            if zustand["still"] == 21:
                zaehler["Ineinanderstehen länger als 1 s"] += 1
            frei = denken.durchbruch((tr.x, tr.y), tr.max_tempo(True), r, gegner, 0.0, z.t) > 0.8
            # Sichere Chance merken: freier Weg mit klarem Vorsprung, höchstens 20 m vor der Linie
            if frei and zustand["chance"] is None and abs(tr.x - (55.0 if r == 1 else 0.0)) < 20:
                zustand["chance"] = (tr.team, z.t)
            if frei and tr.vx * r < 1.0 and tr.manoever is None:
                zustand["frei_seit"] = zustand["frei_seit"] or z.t
                if z.t - zustand["frei_seit"] > 1.0:
                    zaehler["Träger mit freiem Weg läuft nicht nach vorne"] += 1
                    zustand["frei_seit"] = None
            else:
                zustand["frei_seit"] = None
        else:
            zustand["still"] = 0

    z._aufzeichnen = aufzeichnen
    z.spielen()
    denken.waehle = original
    zonen_dauer += z.ende_bei
    offensive.update(z.statistik)
    offensive["anstoss"] += int(z.punkte[z.anstoss.name] > 0)
    if zustand["chance"] is not None:
        team, _ = zustand["chance"]
        if z.punkte[team.name] == 0:
            zaehler["Sichere Chance vergeben (freier Weg, trotzdem kein Treffer)"] += 1
    for t, text in z.protokoll:
        if "läuft mit der Kugel ins Aus" in text:
            zaehler["Träger läuft selbst ins Aus"] += 1
    # abgefangene Pässe auf sehr kurze Distanz direkt nach dem Wurf
    for (t1, a), (t2, b) in zip(z.protokoll, z.protokoll[1:]):
        if a.split(" ")[0] in ("Pass", "STEILPASS", "Bogenpass", "Rollpass") and b.startswith("ABGEFANGEN") and t2 - t1 < 0.2:
            zaehler["Pass direkt in einen Gegner (abgefangen < 2 m)"] += 1

    for name in zaehler:
        if zaehler[name] > vorher[name] and name not in beispiele:
            beispiele[name] = startseed + i

print(f"{anzahl} Zonen (3 gegen 3), Ø Dauer {zonen_dauer / anzahl:.1f} s, {entscheidungen} Entscheidungen von Kugelträgern\n")
print(f"Anstoßteam trifft in {offensive['anstoss']} von {anzahl} Zonen")
print(f"{offensive['paesse']} Pässe, {offensive['gezielt']} beim vorgesehenen Empfänger, "
      f"{offensive['abgefangen']} abgefangen, {offensive['doppelpaesse']} Doppelpässe")
print(f"Gestartete Laufpläne: {offensive['scheinlauf']} Scheinläufe, "
      f"{offensive['kreuzen']} Kreuzungen, {offensive['ueberzahl']} Überzahlangebote")
print(f"Einzelaktionen: {offensive['passfinten']} Passfinten, "
      f"{offensive['trickfolgen']} angeschlossene Haken")
print(f"Reaktion auf weitere Verteidiger: {offensive['finte_ausweichen']} Seitenwechsel, "
      f"{offensive['finte_abbruch']} Finte vor der Deckung abgebrochen")
for name, n in zaehler.items():
    print(f"  {n:5d}  ({n / anzahl:5.2f} pro Zone)  {name}")
print(f"  {weg_schauen[0] / max(weg_schauen[1], 1) * 100:5.1f} %  der Momente: Spieler steht nahe einer freien Kugel und schaut länger als 0,5 s von ihr weg")

# Fehler-Clips: zu jeder Prüfung ein Beispiel als Ansicht speichern (Ordner fehler_clips/)
if "--clips" in sys.argv:
    import os
    from start import ansicht_speichern
    os.makedirs("fehler_clips", exist_ok=True)
    print("\nFehler-Clips:")
    for name, seed in beispiele.items():
        random.seed(seed)
        ta, tb = testteams(3, 3)
        z = Zone(ta, tb)
        z.spielen()
        datei = os.path.join("fehler_clips", f"{seed}.html")
        ansicht_speichern(z, datei)
        print(f"  {datei}  <- {name}")
