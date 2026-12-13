"""
Spielt viele Spiele und zeigt Durchschnittswerte.
Damit prüfen wir die Ziele aus dem Handbuch:
- Ergebnisse um 14:10
- Korb nur 2-5 % aller Treffer
- Rundendauer eher 4 oder 5 Minuten

Starten: python auswertung.py          (1000 Spiele)
         python auswertung.py 5000
"""

import random
import sys
from stufe1 import Team, spiele_spiel, zeit_txt

anzahl = int(sys.argv[1]) if len(sys.argv) > 1 else 1000

summe = {"linie": 0, "korb": 0, "endzone": 0, "zeit": 0}
ergebnisse = []
rundenzeiten = []
unentschieden = 0

for _ in range(anzahl):
    # Zufällige Stärken, damit nicht immer gleich starke Teams spielen
    heim = Team("Heim", random.randint(40, 70))
    gast = Team("Gast", random.randint(40, 70))
    stat = spiele_spiel(heim, gast, ausgabe=False)
    for k in summe:
        summe[k] += stat[k]
    rundenzeiten += stat["rundenzeiten"]
    sieger, verlierer = max(heim.punkte, gast.punkte), min(heim.punkte, gast.punkte)
    ergebnisse.append((sieger, verlierer))
    unentschieden += heim.punkte == gast.punkte

treffer = summe["linie"] + summe["korb"]
zonen = anzahl * 21
print(f"{anzahl} Spiele\n")
print(f"Durchschnitt Sieger : Verlierer   {sum(e[0] for e in ergebnisse)/anzahl:.1f} : {sum(e[1] for e in ergebnisse)/anzahl:.1f}")
print(f"Punkte pro Spiel gesamt          {sum(e[0]+e[1] for e in ergebnisse)/anzahl:.1f}")
print(f"Unentschieden                    {unentschieden/anzahl*100:.1f} %")
print(f"Korbanteil an allen Treffern     {summe['korb']/treffer*100:.1f} %   (Ziel 2-5 %)")
print()
print("Wie enden die Zonen? (pro Zone und Runde)")
print(f"  Treffer über die Linie         {summe['linie']/zonen*100:.1f} %")
print(f"  Korb                           {summe['korb']/zonen*100:.1f} %")
print(f"  Endzone ohne Treffer           {summe['endzone']/zonen*100:.1f} %")
print(f"  Zeit abgelaufen                {summe['zeit']/zonen*100:.1f} %")
print()
dauer = sum(rundenzeiten) / len(rundenzeiten)
print(f"Durchschnittliche Rundendauer    {zeit_txt(int(dauer))}")
print(f"Spieldauer (7 Runden + Pausen)   ca. {int((dauer*7 + 6*22)/60)} min")
print()
haeufig = {}
for e in ergebnisse:
    haeufig[e] = haeufig.get(e, 0) + 1
print("Häufigste Ergebnisse:", ", ".join(f"{a}:{b}" for (a, b), _ in sorted(haeufig.items(), key=lambda x: -x[1])[:8]))
