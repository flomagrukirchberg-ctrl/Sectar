# Simulation – neue Engine (Teil 1)

Ersetzt das Würfelmodell (`../stufe1.py`, bleibt als Archiv).
Jeder Spieler und die Kugel haben echte Positionen, 20 Schritte pro Sekunde.
Alle Positionen werden gespeichert, damit später die 3D-Ansicht das Spiel 1:1 abspielen kann.

## Starten

```
cd simulation/engine
python start_teil1.py                 # eine Zone, 3 gegen 3, Protokoll + ansicht_teil1.html
python start_teil1.py --a 2 --b 3     # 2 gegen 3
python start_teil1.py --mitte         # Mittelzone
python start_teil1.py --seed 45       # immer dieselbe Zone
python start_teil1.py --viele 200     # 200 Zonen, nur Statistik
```

`ansicht_teil1.html` im Browser öffnen: 2D-Ansicht von oben (Punkte), Abspielen/Zeitlupe/Vorspulen, Protokoll zum Anklicken.

## Dateien

| Datei | Inhalt |
|---|---|
| `feld.py` | Maße der Zone, Koordinaten, Zeitschritt |
| `kugel.py` | Kugel-Physik: Flug mit Schwerkraft, kaum Abprall, Rollen auf Rasen |
| `spieler.py` | Spieler mit allen Werten (0–99), Beschleunigen/Bremsen, Testspieler-Generator |
| `zone.py` | Eine Zone spielen: Verhalten, Fangen, Zweikampf, Regeln, Aufzeichnung |
| `start_teil1.py` | Startprogramm mit Testteams |
| `ansicht_vorlage.html` | 2D-Ansicht (die Daten werden beim Start eingefügt) |

## Stand Teil 1 (13.12.2026)

Drin: Wettlauf zur Kugel, Laufen mit Beschleunigung, Körper blockieren sich, Pässe (geworfen/gerollt, mit Ungenauigkeit), Fangen/Fallenlassen/Abfangen, Zweikampf nur von vorne/seitlich (umwerfen, festhalten, ausweichen), Fumble, Seitenaus mit Einwurf, hinter der Endzone, Treffer über die Linie, Korbwurf mit Korbrand, Kugel in der Endzone am Boden.

Noch Faustregeln statt Denken: Die Abwehr ist zu schwach, Zonen enden meist nach unter einer Minute mit Treffer. Das wird mit Teil 2 (echtes Denken: umschauen, Optionen bewerten, Absicherung, Spielzüge) ersetzt und danach kalibriert.

Als Nächstes: Teil 2 Entscheidungen → Teil 3 Trainer/Aufstellung/Runden → Teil 4 Ermüdung/Wechsel/Kapitän.
