# Übergabe an ChatGPT – Projekt „Sektorenkrieg“ (Repo: Sectar)

Stand: 14.12.2026. Diese Datei fasst alles zusammen, was bisher mit Claude entschieden und gebaut wurde.
Repo (öffentlich): https://github.com/flomagrukirchberg-ctrl/Sectar

## 1. Worum es geht
Florian baut eine eigene, komplett simulierte Sportliga – Vorbild ist **Fock Ball** (Reddit-Post „I invented a sports league that runs itself“: 7 gegen 7, 30 Teams, 38 Jahre Geschichte, echte Physik mit 20 Berechnungen pro Sekunde, Spiele animiert in 3D auf einer Website, KI-Reporter). Ziel: in allem besser werden als Fock Ball. Fock Ball hat 19 Spielerwerte, wir haben 80.

Die Sportart heißt **Sektorenkrieg**. Die Regeln stehen vollständig in `handbuch/` (Kapitel 1–9, das ist die Quelle der Wahrheit). Die Ligaordnung steht in `liga/ligaordnung.md`.

## 2. Feste Entscheidungen (nicht ändern ohne Florian)
- Feld: 55 m lang, 12 m breit, Endzone 7 m, Korb 5 m hinter der Linie, 1,5 m hoch.
- **9 Runden** (endgültig, 8 mag er nicht). Seitenwechsel nach Runde 5. Platzverweis = 9 Runden Sperre. Joker verfällt nach Runde 9.
- **Anstoß:** Heimteam in den Runden 1, 3, 5, 7, 9, Auswärtsteam in 2, 4, 6, 8, und zwar in allen 3 Zonen. Niemand hält die Kugel am Anfang. Beide Teams stehen in einer Reihe über die Breite wie bisher, **nur die Kugel liegt näher beim Anstoßteam** (3 m Richtung Anstoßteam). Nach „Kugel bleibt liegen“ geht es von dort weiter (Anstoßteam 2 m dahinter, Gegner mindestens 5 m weg). Sudden Death: Anstoß hat das Team mit dem letzten Punkt im normalen Spiel. Auf neutralem Platz entscheidet in Runde 1 ein Münzwurf. Details: `handbuch/04_spielablauf.md` 4.3.
- Wer umgeworfen wird, muss die Kugel sofort loslassen. Jeder darf sie jederzeit wieder aufheben, auch er selbst.
- Angriff von hinten: **Kugel herausschlagen** ist aus jeder Richtung erlaubt, aber nur die Kugel. Wer den Körper trifft, begeht ein Foul. Leichtes Festhalten oder Bremsen von hinten ist offiziell ein leichtes Foul, wird je nach Strenge des Schiedsrichters aber locker gehandhabt.
- Simulation mit 20 Schritten pro Sekunde, der Livestream wird später mit 60 FPS ausgegeben (Interpolation). Die „Fake-Animation“ von Fock Ball (deren Versuch 3) überspringen wir.
- Entscheidungen der Spieler sind nicht immer optimal, sondern hängen vom Können ab: Manchmal genial, manchmal schlecht.
- Wetter bleibt vorerst auf Standard.

## 3. Ziel der Automatisierung („wie der FIA-Chef“, ohne Spoiler)
- Am Wochenanfang ein Klick: Spielerwerte werden aktualisiert (Training, Alter), Spiele simuliert, Transfers berechnet, Reportertexte erzeugt, alles hochgeladen. Abgespielt wird automatisch zur geplanten Zeit. **Florian darf die Ergebnisse vorher nicht sehen.**
- Dateien dürfen lesbar auf seinem PC liegen, aber **kein Dateiname darf ein Ergebnis verraten**. **Keine echten Ergebnisse ins öffentliche Repo.**
- Datenbank/Backend: **Supabase** (dauerhaft). Die Daten werden erst zur Sendezeit freigegeben.
- Reportertexte kommen von seiner lokalen KI: LM Studio/„Bionic“ mit einem Qwen-Modell (14,7 GB, passt in den Grafikspeicher). Qualität geht vor Tempo. Ein Upgrade ist später möglich.
- Transfers nur in der Saisonpause (1–2 Wochen): zuerst Gerüchte, dann offiziell, dazu eine Push-Benachrichtigung.
- Website: Spiele (später in 3D), Tabellen, Archiv, Geschichte, Vereine, Transfers, öffentliche Infos wie Preise und Budgets. Später kommen eine zweite Website bzw. eine News-App für Google Play dazu.
- Spielerwerte verbessern sich durch Training (Trainerfokus, Trainingsqualität, Potenzial, Alter, Lernfähigkeit, Professionalität) und sinken mit dem Alter. Trainer und Spieler müssen zusammenpassen, sonst gibt es die Bank.

## 4. Was gebaut ist (Python, `simulation/engine/`)
- `feld.py` – Maße, Linien, Korb, DT = 1/20 s.
- `kugel.py` – Physik der Kugel (Parabelflug, Rollreibung 4 m/s², flacher Abprall 0,15), Träger.
- `spieler.py` – 80 Werte in 9 Gruppen (Tricks 8, Passen 10, Fangen 6, Abschluss 4, ohne Kugel 5, Abwehr 13, Athletik 12, Kopf 12, Persönlichkeit 10) plus versteckte Werte, Körpermaße und Spielertypen (Spielmacher, Sprinter, Techniker, Kraftpaket, Abwehrchef, Allrounder). Dazu Bewegung mit begrenzter Drehgeschwindigkeit und Tempoabzug beim Rückwärtslaufen.
- `denken.py` – Jeder Spieler entscheidet jeden Schritt: Er nimmt wahr (Sichtfeld, Schulterblick, Reaktionszeit), bewertet Optionen (Laufen in 12 Richtungen, Tricks, verschiedene Passarten, Korbwurf) und wählt per Softmax. Die Temperatur hängt vom Wert „Entscheidung“ ab. `wert_position` mit `durchbruch` bewertet, ob ein freier Weg zur Linie besteht, mit Zeitabzug: Ein früherer Treffer ist mehr wert. Die Abwehr hat die Rollen Druck, Absichern, Mann und Raum.
- `zone.py` – Ablauf einer Zone: Anstoß-Aufstellung, Pass und Fangen, Zweikampf (Ringen 0,3–0,6 s, dann umwerfen oder losreißen), Herausschlagen, Tricks mit Täuschung, Regeln (Treffer, Aus, Korb, Endzone).
- `start.py` – startet eine Zone und schreibt `ansicht.html` (2D-Ansicht von oben mit Protokoll, flüssig durch Interpolation). Beispiel: `python start.py --seed 21`.
- `pruefen.py` – automatische Plausibilitätstests über N Zonen. `python pruefen.py 300 --clips` speichert pro Fehlertyp ein Beispiel in `fehler_clips/`.
- `simulation/stufe1.py` – alte Würfel-Simulation (nur noch Archiv).

**Letzte Messung (300 Zonen):** Pass nach hinten trotz freiem Weg 0, Träger ins Aus 0, Ineinanderstehen über 1 s: 1, Pass direkt in einen Gegner: 5, sichere Chance vergeben: 8. Das Anstoßteam trifft in 44 % der Zonen, eine Zone dauert im Schnitt 8,9 s.

## 5. Vereinbarter Ablauf bei Fehlern
1. Florian meldet einen Screenshot mit der Sekunde und dem Seed.
2. Genau diese Zone nachspielen und die Optionswerte der Spieler ansehen, statt zu raten.
3. Die Ursache beheben, nicht das Symptom.
4. Jeder Fehlertyp bekommt eine Prüfung in `pruefen.py`.
5. Vor und nach jeder Änderung 300 Zonen durchlaufen lassen. Keine Prüfung darf schlechter werden.
6. Clips zufällig auswählen, nicht die schönsten heraussuchen.

## Aktueller Stand vom 15.12.2026

Die Reihenfolge wurde mit Florian geändert. Zuerst die Offensive fertig entwickeln, danach die Abwehr auf dieses Niveau bringen. Die festen Regeln und der Ablauf bei Fehlern gelten weiter.

- Umgesetzt sind 6.1.1 Laufgedächtnis, 6.1.2 Laufabsichten, 6.1.3 Zurufe und die ersten Teile von 6.1.4 A mit Laufpässen, Doppelpässen und Kombinationsspiel.
- Erste Version der Einzelaktionen umgesetzt. Blickfinte bei einer Körpertäuschung, situativer Folge-Haken, früherer Antritt, Abschirmen und Bewertung individueller Schwächen. Die Abwehrentscheidungen sind unverändert.
- Die Offensive berücksichtigt weitere sichtbare Verteidiger vor und während einer Finte. Der Träger kann beim Ausbruch die Seite wechseln oder neu entscheiden. Die Stichproben zeigen weniger Kontaktverluste kurz nach Finten bei zugleich weniger begonnenen Finten. Die Treffer des Anstoßteams entwickelten sich je nach Seed-Block unterschiedlich.
- 13 kombinierbare Angriffsstile sind in `simulation/engine/angriff.py` hinterlegt. In `start.py` lassen sie sich pro Team mehrmals mit `--angriff-a` oder `--angriff-b` wählen. Vorgaben verändern die Lauf- und Passentscheidungen abhängig von Fähigkeiten und Situation.
- Das Konterfenster läuft 2,5 Sekunden und startet beim Besitzwechsel im laufenden Spiel. Taktikwahl durch Trainer ist ein späterer Schritt.
- 43 Einzeltests und die Messwerte sind in `simulation/engine/README.md` dokumentiert.
- Nach größeren Änderungen eine zufällige HTML-Wiedergabe mit Seed bereitstellen. Gezielte Beispiele gesondert kennzeichnen. Den getesteten Stand auf GitHub sichern und den übertragenen Commit prüfen.

## 6. Ursprüngliche nächste Schritte (von Florian mit 👍 bestätigt)
1. **Abwehr als Team:** gestaffelte Linie in zwei Reihen und ein letzter Mann, Verschieben mit der Kugel, nach Ballverlust zurücklaufen (der Nächste am Ball presst), ein bis zwei Spieler des angreifenden Teams sichern hinten ab, höchstens zwei Spieler pro Team bei einer freien Kugel (kein Knäuel). Dazu neue Prüfungen: „letzter Mann fehlt“, „Lücke zu groß“, „mehr als 2 Spieler am Ball“.
2. **Zielwerte mit Florian festlegen:** Zonendauer (aktuell nur ca. 9 s, das ist zu kurz), Passquote, Zweikämpfe.
3. Dann Feinheiten. Danach folgen: Trainer, Aufstellung und Runden, Ermüdung, Wechsel und Kapitän, Fouls, Liga-Welt, Trainingssystem, Automatisierung, Supabase-Website, 3D-Ansicht und Reportertexte.

**Offene Regelfrage:** Darf ein Spieler seinen eigenen Pass in der Luft wieder fangen? Aktuell ist das verboten, bis ein anderer die Kugel berührt hat oder sie am Boden liegt.

## 7. Wie Florian arbeiten will
- Antworten auf Hochdeutsch, direkt und ehrlich. Sag es offen, wenn etwas schlecht ist.
- Vor größeren Umbauten kurz den Plan erklären.
- Halte dich an seine Wortwahl und sein Thema, keine ungefragten Extras. Erklär ihm keine offensichtlichen Dinge.
- Er kann Python auf Anfänger- bis Mittelniveau und schaut sich die Clips sehr genau an.
