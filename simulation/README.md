# Simulation

## Stufe 1 (aktuell)

Würfelt ein ganzes Spiel nach dem Regelhandbuch aus. Noch ohne echte Spieler: Jedes Team hat nur eine Gesamtstärke (1–100).

| Datei | Zweck |
|---|---|
| `stufe1.py` | Die Simulation. Ein Spiel mit Protokoll: `python stufe1.py` (Cup-Spiel: `--cup`, festes Spiel: `--seed 42`) |
| `auswertung.py` | Spielt viele Spiele und zeigt Durchschnittswerte: `python auswertung.py 3000` |

### So funktioniert es

Jede Zone wird in Spielzügen zu je 5 Sekunden gespielt. Bei jedem Spielzug wird gewürfelt: Foul, Korbwurf, Ballverlust oder Raumgewinn. Mehr Spieler und mehr Stärke in einer Zone verbessern die Chancen.

Umgesetzt: 7 Runden, 3 Zonen, geheime Aufstellung (Zufallstaktik, mind. 1 pro Zone), Wettlauf zur Kugel, Punktwerte, Fokus-Joker, Kugel bleibt liegen, Endzone ohne Treffer, Seitenwechsel nach Runde 4, Zeitstrafe (Rest der Runde + nächste Runde), Platzverweis, Strafpunkt, Nachspielzeit, Sudden Death und Korbwerfen.

Noch nicht umgesetzt (vereinfacht): Wechsel, Kapitänswechsel, Abbruch unter 4 Spielern, Sperren über das Spiel hinaus, Seitenaus, Wetter, Ermüdung, Schiedsrichter-Werte, einzelne Spieler.

### Kalibrierung (13.12.2026, 3000 Spiele, Stärken 40–70)

| Wert | Ergebnis | Ziel |
|---|---|---|
| Ø Sieger : Verlierer | 14,5 : 7,6 | um 14:10 |
| Punkte pro Spiel | 22,1 | – |
| Unentschieden | 5 % | – |
| Korbanteil | 3,8 % | 2–5 % |
| Zonen ohne Treffer (Zeit abgelaufen) | 59 % | – |
| Ø Rundendauer | 5:07 | 4–5 min |
| Spieldauer | ca. 38 min | ≥ 45 min |
