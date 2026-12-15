"""
Eine Zone mit zwei erfundenen Testteams spielen.

    python start.py                 (3 gegen 3, Außenzone)
    python start.py --a 2 --b 3     (2 gegen 3)
    python start.py --mitte         (Mittelzone, Punkte 1,5-fach)
    python start.py --seed 5        (immer dieselbe Zone)
    python start.py --viele 200     (200 Zonen, nur Statistik)

Ergebnis: Protokoll im Terminal + ansicht.html (im Browser öffnen).
"""

import argparse
import json
import os
import random

from angriff import NEUTRAL, STILE, mischen
from feld import BREITE, DT, ENDZONE, KORB_ABSTAND, LAENGE
from spieler import AKTIONEN, zufallsspieler
from zone import Team, Zone

ORDNER = os.path.dirname(os.path.abspath(__file__))


TYPEN_A = ["Spielmacher", "Sprinter", "Abwehrchef", "Techniker", "Allrounder"]
TYPEN_B = ["Techniker", "Kraftpaket", "Allrounder", "Sprinter", "Abwehrchef"]


def testteams(anzahl_a, anzahl_b, niveau_a=60, niveau_b=60, *, angriff_a=NEUTRAL, angriff_b=NEUTRAL):
    a = [zufallsspieler(f"Test A{i+1}", n, niveau_a, TYPEN_A[i]) for i, n in enumerate([4, 7, 10, 11, 14][:anzahl_a])]
    b = [zufallsspieler(f"Test B{i+1}", n, niveau_b, TYPEN_B[i]) for i, n in enumerate([3, 5, 8, 9, 12][:anzahl_b])]
    return Team("Blau", "#2f6fd6", 1, a, angriff_a), Team("Rot", "#d63a2f", -1, b, angriff_b)


def ansicht_speichern(zone, datei):
    daten = {
        "teams": [{"name": t.name, "farbe": t.farbe,
                   "spieler": [{"nummer": s.nummer, "name": s.name, "typ": s.typ} for s in t.spieler]}
                  for t in zone.teams],
        "schritte_pro_sekunde": round(1 / DT),
        "breite": BREITE,
        "laenge": LAENGE,
        "endzone": ENDZONE,
        "korb_abstand": KORB_ABSTAND,
        "aktionen": AKTIONEN,
        "protokoll": [[round(t, 2), text] for t, text in zone.protokoll],
        "punkte": zone.punkte,
        "frames": zone.frames,
    }
    with open(os.path.join(ORDNER, "ansicht_vorlage.html"), encoding="utf-8") as f:
        html = f.read()
    html = html.replace("/*DATEN*/null", json.dumps(daten, separators=(",", ":")))
    with open(datei, "w", encoding="utf-8") as f:
        f.write(html)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--a", type=int, default=3)
    p.add_argument("--b", type=int, default=3)
    p.add_argument("--mitte", action="store_true")
    p.add_argument("--seed", type=int)
    p.add_argument("--viele", type=int, default=0)
    p.add_argument("--startseed", type=int,
                   help="Bei --viele bekommt jede Zone einen eigenen, fortlaufenden Seed.")
    p.add_argument("--angriff-a", action="append", choices=STILE, default=[],
                   help="Angriffsstil für Blau. Mehrfach angeben, um Stile zu kombinieren.")
    p.add_argument("--angriff-b", action="append", choices=STILE, default=[],
                   help="Angriffsstil für Rot. Mehrfach angeben, um Stile zu kombinieren.")
    args = p.parse_args()
    if args.startseed is not None and (args.viele <= 0 or args.seed is not None):
        p.error("--startseed braucht --viele und darf nicht gemeinsam mit --seed verwendet werden.")
    if args.seed is not None:
        random.seed(args.seed)

    stile = {"angriff_a": mischen(*args.angriff_a), "angriff_b": mischen(*args.angriff_b)}
    if args.angriff_a or args.angriff_b:
        print(f"Blau: {', '.join(args.angriff_a) or 'neutral'}")
        print(f"Rot:  {', '.join(args.angriff_b) or 'neutral'}")

    if args.viele:
        summe = {}
        ergebnisse = {}
        dauer = 0
        for i in range(args.viele):
            if args.startseed is not None:
                random.seed(args.startseed + i)
            ta, tb = testteams(args.a, args.b, **stile)
            z = Zone(ta, tb, zonenart="mitte" if args.mitte else "aussen")
            erg = z.spielen()
            ergebnisse[erg] = ergebnisse.get(erg, 0) + 1
            dauer += z.ende_bei
            punkte = sum(z.punkte.values())
            for k, v in z.statistik.items():
                summe[k] = summe.get(k, 0) + v
        n = args.viele
        print(f"{n} Zonen ({args.a} gegen {args.b})")
        for k, v in sorted(ergebnisse.items()):
            print(f"  Ende durch {k:8s} {v / n * 100:5.1f} %")
        print(f"  Ø Dauer bis Ende   {dauer / n / 60:.1f} min")
        for k, v in summe.items():
            print(f"  Ø {k:12s} {v / n:5.1f} pro Zone")
    else:
        ta, tb = testteams(args.a, args.b, **stile)
        z = Zone(ta, tb, zonenart="mitte" if args.mitte else "aussen")
        z.spielen()
        for t, text in z.protokoll:
            print(f"{int(t // 60)}:{t % 60:04.1f}  {text}")
        print("\nPunkte:", z.punkte)
        ziel = os.path.join(ORDNER, "ansicht.html")
        ansicht_speichern(z, ziel)
        print("Ansicht gespeichert:", ziel)
