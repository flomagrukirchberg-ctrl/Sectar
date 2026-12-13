"""
Das Feld einer Zone (Maße aus Handbuch Kapitel 1).

Koordinaten in Metern, von oben gesehen:
- x: entlang der Zone. Linke Ziellinie bei x = 0, rechte Ziellinie bei x = 50.
     Die Endzonen gehen von -6 bis 0 und von 50 bis 56.
- y: quer über die Zone, von 0 bis 20.
- z: Höhe über dem Rasen.

Team mit richtung = +1 greift nach rechts an (Ziellinie x = 50),
Team mit richtung = -1 greift nach links an (Ziellinie x = 0).
"""

LAENGE = 50.0          # Spielfläche
BREITE = 12.0          # 13.12.2026: zum Test von 20 auf 12 m verschmälert
ENDZONE = 6.0
KORB_ABSTAND = 4.0     # Korb steht 4 m hinter der Ziellinie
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
