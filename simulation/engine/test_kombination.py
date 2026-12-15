import random
import unittest

import denken
from start import testteams


class TestKombination(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(83)
        a, b = testteams(3, 3)
        self.tr, self.m, self.partner = a.spieler
        self.g, self.zweiter, _ = b.spieler
        self.tr.x, self.tr.y = 25, 6
        self.m.x, self.m.y = 25, 9
        self.partner.x, self.partner.y = 27, 7
        self.g.x, self.g.y = 27, 7
        self.zweiter.x, self.zweiter.y = 28, 8

    def optionen(self, *gegner):
        return {art: ziel for _, art, ziel in denken._kombination(self.m, self.tr, gegner, 0)}

    def test_scheinlauf_macht_mitte_frei(self):
        ziel = self.optionen(self.g)["scheinlauf"]
        self.assertGreater(ziel[1], self.m.y)
        self.partner.liegt_bis = 1
        self.assertNotIn("scheinlauf", self.optionen(self.g))

    def test_versetzt_kreuzen(self):
        self.assertNotIn("kreuzen", self.optionen(self.g))
        self.partner.vy = 2
        ziel = self.optionen(self.g)["kreuzen"]
        self.assertLess(ziel[1], self.partner.y)
        self.partner.vy = -2
        self.assertNotIn("kreuzen", self.optionen(self.g))

    def test_ueberzahl(self):
        self.assertIn("ueberzahl", self.optionen(self.g))
        self.assertNotIn("ueberzahl", self.optionen(self.g, self.zweiter))
        self.assertEqual(self.optionen(), {})

    def test_keine_wege_hinter_die_endzone(self):
        self.tr.x = self.m.x = 53
        self.g.x = 54
        self.assertEqual(self.optionen(self.g), {})

    def test_sichtbarer_scheinlauf_laesst_kurze_option(self):
        self.partner.plan = "scheinlauf"
        self.assertIn("freilaufen", self.optionen(self.g))
        self.assertNotIn("scheinlauf", self.optionen(self.g))

    def test_entlastung_beim_festhalten(self):
        self.tr.festgehalten_bis = 0.4
        self.partner.x = 29
        ziel = self.optionen(self.g)["anbieten_hinten"]
        self.assertLess(ziel[0], self.tr.x)
        self.assertGreater(abs(ziel[1] - self.tr.y), 2)
