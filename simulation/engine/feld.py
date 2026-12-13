"""
Das Feld einer Zone (Maße aus Handbuch Kapitel 1).

Koordinaten in Metern, von oben gesehen:
- x: entlang der Zone. Linke Ziellinie bei x = 0, rechte Ziellinie bei x = 55.
     Die Endzonen gehen von -7 bis 0 und von 55 bis 62.
- y: quer über die Zone, von 0 bis 12.
- z: Höhe über dem Rasen.

Team mit richtung = +1 greift nach rechts an (Ziellinie x = 55),
Team mit richtung = -1 greift nach links an (Ziellinie x = 0).
"""

LAENGE = 55.0          # Spielfläche (13.12.2026: 50 -> 55 m)
BREITE = 12.0          # 13.12.2026: zum Test von 20 auf 12 m verschmälert
ENDZONE = 7.0          # 13.12.2026: 6 -> 7 m
KORB_ABSTAND = 5.0     # Korb steht 5 m hinter der Ziellinie (13.12.2026: 4 -> 5 m)
KORB_HOEHE = 1.5
KORB_RADIUS = 0.25     # Innendurchmesser 50 cm
KUGEL_RADIUS = 0.125   # Durchmesser 25 cm

SCHRITTE_PRO_SEKUNDE = 20
DT = 1.0 / SCHRITTE_PRO_SEKUNDE
SCHWERKRAFT = 9.81


def ziellinie(richtung):
    """x-Wert der Linie, die ein Team mit dieser Angriffsrichtung überqueren muss."""
    return LAENGE if richtung == 1 else 0.0


def korb(richtung):
    """(x, y) des Korbs, auf den ein Team mit dieser Angriffsrichtung wirft."""
    if richtung == 1:
        return LAENGE + KORB_ABSTAND, BREITE / 2
    return -KORB_ABSTAND, BREITE / 2


def abstand_zur_linie(x, richtung):
    """Wie weit ist es von x bis zur gegnerischen Ziellinie? (negativ = schon dahinter)"""
    return (LAENGE - x) if richtung == 1 else x
