import math
import random
import unittest
from unittest.mock import patch

import denken
from start import Zone, testteams


class TestLaufmuster(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(21)
        a, b = testteams(3, 3)
        self.zone = Zone(a, b)
        self.tr, self.d = a.spieler[0], b.spieler[0]
        self.tr.x, self.tr.y = 20, 6
        self.d.x, self.d.y, self.d.blick = 25, 6, math.pi
        self.m = denken.Laufmuster()

    def schritt(self, vy, t):
        self.tr.vy = vy
        return self.m.beobachten(self.d, self.tr, t)

    def test_sprint_zaehlt_einmal_und_richtungswechsel_korrigiert(self):
        self.assertEqual(self.schritt(4, 0), 0)
        vorher = self.m.tendenz
        self.schritt(4, 0.2)
        self.assertLess(self.m.tendenz, vorher)
        self.assertGreater(self.schritt(0, 0.4), 0)
        self.schritt(-4, 0.6)
        self.assertLess(self.schritt(0, 0.8), 0)

    def test_lernen_und_vergessen(self):
        def prognose(lernen, konzentration):
            self.m = denken.Laufmuster()
            self.d.w.update(lernfaehigkeit=lernen, konzentration=konzentration)
            self.schritt(3, 0)
            return self.schritt(0, 5)
        self.assertGreater(prognose(99, 50), prognose(0, 50))
        self.assertGreater(prognose(50, 99), prognose(50, 0))

    def test_blickfeld_und_stellen(self):
        def stellen():
            denken._verteidiger(self.zone, self.d, self.tr, ("druck", None))
            return self.d.ziel[1]

        with patch.object(denken, "waehle", side_effect=lambda opts, d: opts[0]):
            self.d.blick = 0
            self.tr.vy = 4
            stellen()
            self.assertFalse(self.zone.laufmuster)
            self.d.blick = math.pi
            self.tr.vy = 0
            normal = stellen()
            self.tr.vy = 4
            stellen()
            self.zone.t = 0.3
            self.tr.vy = 0
            self.assertGreater(stellen(), normal)
            self.assertEqual(self.zone.statistik["laufweg_gelesen"], 1)
