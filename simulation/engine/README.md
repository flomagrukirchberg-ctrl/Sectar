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

## 6.1 – Spielerverhalten und Offensive (15.12.2026)

### 6.1.1 – Laufwege erkennen

Jeder Verteidiger merkt sich pro Gegner für die laufende Zone, zu welcher
Feldseite dieser mit der Kugel ausweicht. Er beobachtet bei seinen eigenen
Entscheidungen im Sichtfeld oder im Nahbereich. Ein seitlicher Lauf ab
2,5 m/s zählt einmal, bis der Träger unter 1 m/s Seitentempo abbremst,
die Richtung wechselt oder die Beobachtung länger als 0,6 s abreißt.

Lernfähigkeit bestimmt, wie stark eine Beobachtung die Einschätzung
ändert. Konzentration verlangsamt das Vergessen. Beim Stellen kann der
Verteidiger je nach Antizipation bis zu einen Meter zur vermuteten Seite
rücken. Taktikverständnis erhöht das Gewicht dieser Option. Der Gegner
kann in die andere Richtung ziehen. Die Schwellen sind erste Annahmen.

### 6.1.2 und 6.1.3 – Laufabsichten und Zurufe

Mitspieler ohne Kugel planen für 0,45 bis 1 Sekunde (Laufweg-Timing).
Bei einer erneuten Entscheidung begünstigt Disziplin das bisherige Ziel.
Ein erkennbarer Gegner auf dem Laufweg oder eine kollidierende Ansage
hebt diesen Vorteil auf. Bei einem Trägerwechsel oder freier Kugel
verfallen die Absprachen.

Kommunikation bestimmt die Reichweite eines Zurufs (5–18 m), die
Reaktionszeit des Zuhörers die Verzögerung. Mitspieler berücksichtigen
den angekündigten Laufweg für die nächste halbe Sekunde, gewichtet nach
Teamgeist. Ohne Zuruf schätzen sie die Bewegung sichtbarer Mitspieler
aus der Geschwindigkeit. Die 2D-Ansicht zeigt keine Zurufe an.

Der Träger bevorzugt auf den letzten 20 Metern bei Vorsprung den
Durchbruch. Aus dem Stand kann er auch früher beschleunigen. Träger
und Spieler auf dem Weg zur freien Kugel berücksichtigen den Bremsweg.

### 6.1.4 A – Laufpässe und Kombinationen

Beim Anstoß läuft der Abholer durch den Aufnahmepunkt. Für direkte Pässe
schätzt der Werfer die Flugzeit anhand seiner Wurfkraft. Er berücksichtigt
Tempo, einen gehörten Laufplan, erreichbare Richtungswechsel, Streuung
und die Bewegung der Gegner. Der Empfänger bremst vor dem Fangpunkt,
wenn er sonst über das Ziel hinauslaufen würde.

Bei einem erreichbaren Flugpass bietet sich der Werfer für die Rückgabe
an. Weitere Mitspieler weichen zur Seite aus. Kommt der Pass beim
vorgesehenen Spieler an, kann dieser innerhalb von 1,5 Sekunden zum Werfer
zurückspielen. Der Wert Direktpass begünstigt die schnelle Rückgabe nach
vorne. Pass-Timing beeinflusst, wie der Träger kurze Gelegenheiten nutzt.

Je nach Situation können Mitspieler nach außen laufen, um einen Verteidiger
mitzuziehen, hinter einem anderen Läufer kreuzen oder sich seitlich für
ein Zwei-gegen-eins anbieten. Bei einem sichtbaren Scheinlauf kann sich
der zweite Läufer kurz anbieten. Wird der Träger festgehalten, vergleicht
jeder Läufer seinen Abstand mit dem sichtbarer Mitspieler. Der nächste
kann sich seitlich hinter dem Träger lösen. Bei eingeschränkter Sicht
können zwei Spieler zum selben Schluss kommen.

### Tests und Vergleichswerte

Im Ordner `simulation/engine` ausführen.

```sh
python3 -B -m unittest -v
python3 -B pruefen.py 300
python3 -B pruefen.py 300 --start=20000
```

| Seeds | Pässe | Ziel erreicht | Anstoßteam trifft | Doppelpässe |
|---|---:|---:|---:|---:|
| 10000–10299 | 268 | 206 | 106 | 4 |
| 20000–20299 | 264 | 185 | 94 | 2 |

- `gezielt` zählt Fänge des vorgesehenen Empfängers. `angekommen` enthält auch andere Fänge durch das eigene Team.
- `doppelpaesse` zählt abgeschlossene Folgen A → B → A.
- `laufweg_gelesen` zählt angepasste Optionen, auch wenn der Verteidiger anders entscheidet.
- `lauf_fortgesetzt` zählt Entscheidungen für das bisherige Ziel.
- `zurufe` zählt gestartete Rufe unabhängig davon, wer sie hört.
- `abgestimmt` zählt konfliktfreie neue Ziele bei mindestens einer kollidierenden Alternative.
- Scheinläufe, Kreuzungen und Überzahlangebote zählen begonnene Laufpläne. Ob sie gelingen, muss getrennt geprüft werden.

### Einzelaktionen im Angriff

Bei einem isolierten Gegner unter fünf Metern beeinflusst die Antizipation
des Trägers, wie er Vorteile bei Antritt, Wendigkeit und Täuschung gewichtet.
Die Einschätzung nutzt derzeit die Spielerwerte direkt. Ein über mehrere
Begegnungen gelerntes Gegnerprofil gibt es dafür noch nicht.

Bei einer Körpertäuschung kann der Träger zur anderen Seite auf einen
erreichbaren Passpartner schauen. Das Protokoll markiert die Blickfinte.
Die Reaktion auf die Körpertäuschung wird wie bisher einmal ausgewürfelt.
Der Blick hat keine eigene Erfolgsprobe. Gegen einen heranlaufenden
Verteidiger können vorausschauende Spieler früher beschleunigen.

Nach einer durchschauten Körpertäuschung, einem Übersteiger oder einem
Tempowechsel kann einmal ein Haken folgen. Der Träger prüft Nähe,
Annäherungsgeschwindigkeit und seitlichen Platz. Der Haken ändert den
Laufweg ohne zusätzliche Täuschungsprobe. Beim Abschirmen löst sich der
Träger seitlich vom nächsten Gegner und berücksichtigt die Seitenlinie.

Die Tabelle oben dokumentiert den Stand vor diesen Einzelaktionen.
Aktuelle Vergleichswerte aus den beiden Testreihen:

| Seeds | Pässe | Ziel erreicht | Anstoßteam trifft | Doppelpässe | Blickfinten | Folge-Haken |
|---|---:|---:|---:|---:|---:|---:|
| 10000–10299 | 268 | 208 | 103 | 5 | 44 | 5 |
| 20000–20299 | 262 | 184 | 97 | 2 | 42 | 6 |

Die letzten beiden Spalten zählen begonnene Aktionen unabhängig vom Ausgang.

### Finten gegen mehrere Verteidiger

Der Träger schätzt anhand der sichtbaren Gegner und ihres Tempos ab,
wie offen der Laufweg während der Täuschung und beim Ausbruch bleibt.
Eine zugestellte Spur senkt die Bewertung des Tricks. Das Gewicht der
Vorschau hängt von der Antizipation ab.

Während des Ausbruchs prüft der Träger in Abständen seiner Reaktionszeit
erneut, ob noch Platz bleibt. Er kann einmal die Seite wechseln, wenn
dort auch der erste Verteidiger den Weg nicht blockiert und sein Schwung
die Richtungsänderung erlaubt. Andernfalls kann er abbrechen und neu
zwischen Laufen, Abschirmen und Abspielen entscheiden. Wechsel und
Abbrüche beim Ausbruch erscheinen im Protokoll und im Prüfprogramm.

Im Vergleich mit dem vorherigen Stand über 600 identische Seeds stiegen
die Treffer des Anstoßteams von 200 auf 216. Kontaktverluste innerhalb
einer Sekunde nach Beginn der Finte sanken von 250 auf 231. Davon gingen
98 beziehungsweise 93 auf einen anderen Verteidiger als den ursprünglich
mit der Finte anvisierten zurück. Das sind absolute Zahlen. Es wurden weniger Finten
gewählt (503 → 478). In weiteren 300 Seeds sanken solche Kontaktverluste
von 132 auf 127, darunter die Verluste durch weitere Verteidiger von 36
auf 32. Das Anstoßteam traf dort 102 statt 106 Mal.

### Angriffsstile auswählen und kombinieren

```sh
python3 -B start.py --seed 10042 --angriff-a tiki-taka --angriff-a fluegel --angriff-b konter --angriff-b laufpaesse
```

Team Blau und Team Rot können jeweils mehrere Vorgaben erhalten. Die
Vorgaben wirken auf die Bewertung von Passzielen, Läufen mit und ohne
Kugel, Tricks und Korbwürfen. Disziplin und Taktikverständnis bestimmen,
wie stark sie bei einem Spieler ins Gewicht fallen. Der Spieler bewertet
weiterhin Deckung, Passrisiko, freie Wege und seine eigene Technik.

| Vorgabe | Was sie begünstigt |
|---|---|
| `tiki-taka` | Kurze Anspielstationen, direkte Pässe und Rückgaben |
| `blitz` | Raumgewinn und schnelle Läufe nach vorne |
| `konter` | Vorwärtsoptionen in den ersten 2,5 Sekunden nach Ballgewinn |
| `fluegel` | Breite Laufwege und Anspiele nach außen |
| `zentrum` | Zentrale Laufwege und kurze Anspiele |
| `laufpaesse` | Tiefenläufe und Pässe in den Raum davor |
| `ballkontrolle` | Erreichbare kurze Pässe und eine Anspielstation im Rückraum |
| `seitenwechsel` | Anspiele auf die gegenüberliegende Seite |
| `doppelpass` | Funktionierende Rückgaben und den anschließenden Lauf |
| `ueberzahl` | Laufoptionen für ein Zwei-gegen-eins |
| `einzelaktionen` | Dribblings, Finten und Platz für den Träger |
| `bogenpaesse` | Hohe Anspiele über die erste Deckung |
| `korbfokus` | Positionen für gute Schützen und Würfe bei ausreichend Platz |

Ohne Vorgabe wird neutral gespielt. Ein Ballgewinn startet das
Konterfenster nur bei einem Besitzwechsel im laufenden Spiel. Ein Pass
innerhalb des eigenen Teams verlängert das Fenster nicht. Bei einer
Spielfortsetzung beginnt der Angriff wieder ohne Konterfenster.

Die Trainerlogik kann die Einstellungen später über `Team.angriff` setzen.
`start.py --viele 100` zeigt unter anderem kurze Pässe, Flügelpässe,
Seitenwechsel, Ballgewinne sowie Pässe und Treffer im Konterfenster.

Mit `--viele 100 --startseed 10000` lassen sich verschiedene Vorgaben
mit den gleichen Startbedingungen vergleichen. In der Stichprobe mit
identischer Vorgabe für beide Teams zeigte sich unter anderem:

| Variante | Messwert in 100 Zonen | Neutral | Mit Vorgabe |
|---|---|---:|---:|
| Tiki-Taka | Kurze Pässe unter 6 m | 83 | 119 |
| Flügelspiel | Zuspiele in den äußeren Korridor | 0 | 5 |
| Laufpässe | Steilpässe | 1 | 11 |
| Blitzangriff | Mittlere Zonendauer in Sekunden | 7,3 | 6,6 |
| Doppelpass | Vollendete Doppelpässe | 1 | 5 |
| Korbfokus | Korbwürfe | 0 | 4 |
| Bogenpässe | Hohe Zuspiele | 0 | 10 |

Beim Konter und langen Seitenwechsel sind die Ereignisse
in dieser Stichprobe selten. Die Werte zeigen Verhaltensunterschiede.
Sie sind keine Rangliste der Spielstärken.
