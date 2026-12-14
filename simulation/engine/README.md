# Simulation – neue Engine

Ersetzt das Würfelmodell (`../stufe1.py`, bleibt als Archiv).
Jeder Spieler und die Kugel haben echte Positionen, 20 Schritte pro Sekunde.
Alle Positionen werden gespeichert, damit später die 3D-Ansicht das Spiel 1:1 abspielen kann.

## Starten

```
cd simulation/engine
python start.py                 # eine Zone, 3 gegen 3, Protokoll + ansicht.html
python start.py --a 2 --b 3     # 2 gegen 3
python start.py --mitte         # Mittelzone
python start.py --seed 45       # immer dieselbe Zone
python start.py --viele 200     # 200 Zonen, nur Statistik
```

`ansicht.html` im Browser öffnen: 2D-Ansicht von oben (Punkte), Abspielen/Zeitlupe/Vorspulen, Protokoll zum Anklicken.

## Dateien

| Datei | Inhalt |
|---|---|
| `feld.py` | Maße der Zone, Koordinaten, Zeitschritt |
| `kugel.py` | Kugel-Physik: Flug mit Schwerkraft, kaum Abprall, Rollen auf Rasen |
| `spieler.py` | Spieler mit allen Werten (0–99), Beschleunigen/Bremsen, Testspieler-Generator |
| `zone.py` | Eine Zone spielen: Verhalten, Fangen, Zweikampf, Regeln, Aufzeichnung |
| `start.py` | Startprogramm mit Testteams |
| `pruefen.py` | Prüfprogramm: spielt viele Zonen und zählt unsinniges Verhalten (`python pruefen.py 300`) |
| `ansicht_vorlage.html` | 2D-Ansicht (die Daten werden beim Start eingefügt) |

## Stand (13.12.2026)

**Teil 1** (fertig): Feld, Kugel-Physik, Bewegung, Pässe, Fangen, Zweikampf, Regeln, 2D-Ansicht.

**Teil 2** (erste Version, noch nicht kalibriert): `denken.py`
- Spieler entscheiden nach ihrer Reaktionszeit neu, sehen nur, was ihre Spielübersicht erlaubt (Sichtfeld, Schulterblick).
- Auswahl gewichtet zufällig: gute Entscheider nehmen meist die beste Option, schwache öfter eine schlechtere; Kreativität macht Tricks/Steilpässe attraktiver.
- Träger: laufen, ausweichen, abdrehen, abschirmen, Tricks (Körpertäuschung, Übersteiger, Tempowechsel, Haken, Drehung), Pass/Steilpass/Bogenpass/Rollpass, Korbwurf.
- Mitspieler: freilaufen, Tiefe, hinterlaufen, hinten anbieten, Ball fordern.
- Abwehr: stellen, abdrängen, angreifen (mit Verfolgungswinkel), Kugel herausschlagen (auch von hinten), absichern, Mann-/Raumdeckung, Passwege zustellen, zurückkommen, Reflex bei Körperkontakt.
- Rückwärts/seitwärts laufen ist langsamer, Körper drehen braucht Zeit.
- Zone 55 × 12 m, Endzone 7 m, Korb 5 m hinter der Linie (13.12.2026).
- Regel: Wer umgeworfen wird, muss die Kugel loslassen; jeder darf sie aufheben.
- Positionswert: Jede Position wird danach bewertet, ob der Weg bis zur Linie frei ist (gleicher Maßstab für Laufen, Passen, Tricks).
- Festhalten hält den Träger wirklich fest, bis er umgeworfen wird oder sich losreißt.
- Alle ca. 80 Werte angelegt (`spieler.py`), Spielertypen für Testspieler.
- Ansicht: Zwischenbilder (läuft mit Bildschirm-FPS, z. B. 60), Markierungen für Tricks/Täuschung/Herausschlagen.

**Bekannte Probleme:** Zonen enden nach ca. 10 s, ca. 90 % mit Treffer; bei freier Kugel Knäuelbildung; viele Pässe kommen nicht an.
Regel-Test in `zone.py`: `TRAGE_LIMIT` (Standard None = unbegrenzt).

Messung (gestellt, gleich starke Allrounder): 1v1 Angriff trifft 77 %; 3v3 Angriff 46 %, Abwehr erobert und trifft 44 %, kein Treffer 10 %. Zonen dauern aber nur ca. 10 s.

## So gehen wir mit Fehlern um (vereinbart 14.12.2026)

1. **Melden:** Florian schickt Screenshot + Sekunde (oder beschreibt die Szene).
2. **Nachprüfen:** Claude spielt dieselbe Zone (gleiche Startzahl) nach und schaut sich die Bewertungen der Spieler genau an.
3. **Ursache benennen** (nicht nur das Symptom), beheben.
4. **Prüfung ergänzen:** Jeder gefundene Fehlertyp bekommt eine Zeile in `pruefen.py`. So kommt er nicht unbemerkt zurück.
5. **Vorher/Nachher:** Jede Änderung wird mit `python pruefen.py 300` geprüft. Keine Prüfung darf schlechter werden.
6. **Fehler-Clips:** `python pruefen.py 300 --clips` speichert zu jeder Prüfung ein Beispiel-Video in `fehler_clips/`.
7. Clips für Florian werden **zufällig** gewählt, nicht ausgesucht.
