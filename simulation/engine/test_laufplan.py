import random
import unittest
from unittest.mock import patch

import denken
from start import Zone, testteams


class TestLaufplan(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(23)
        team, b = testteams(3, 3)
        self.z = Zone(team, b)
        self.tr, self.m, self.o = team.spieler
        self.m.x, self.m.y = 10, 6
        self.o.x, self.o.y = 15, 2
        self.z.t = 0.55
        self.plan = denken.Laufplan("tiefe", (20, 6), 0, 0.8, True)
        self.z.laufplaene[self.m] = self.plan

    def wahl(self, gegner=()):
        with patch.object(denken, "waehle", side_effect=lambda opts, m: max(opts, key=lambda o: o[0])):
            return denken._abstimmen(self.z, self.m, self.tr, gegner,
                                     [(4, "tiefe", (21, 6)), (4.5, "freilaufen", (10, 10))])

    def test_absicht_bleibt_bis_zum_ablauf(self):
        self.assertIs(self.wahl(), self.plan)
        self.z.t = 0.8
        self.assertEqual(self.wahl().art, "freilaufen")

    def test_gegner_im_laufweg(self):
        g = self.z.teams[1].spieler[0]
        self.m.blick = 0
        g.x, g.y = 14, 6
        self.assertEqual(self.wahl([g]).art, "freilaufen")

    def test_ruf_verzoegert_und_begrenzt(self):
        self.assertFalse(denken._hoert(self.o, self.m, self.plan, 0))
        self.m.w["kommunikation"] = 0
        self.assertFalse(denken._hoert(self.o, self.m, self.plan, 0.6))
        self.m.w["kommunikation"] = 99
        self.assertTrue(denken._hoert(self.o, self.m, self.plan, 0.6))
        self.assertFalse(denken._hoert(self.o, self.m, self.plan, 0.9))

    def test_laufweg_freigeben(self):
        self.o.w["kommunikation"] = 99
        self.z.laufplaene[self.o] = denken.Laufplan("tiefe", (14, 6), 0, 1, True)
        self.assertEqual(self.wahl().art, "freilaufen")
        self.assertEqual(self.z.statistik["abgestimmt"], 1)

    def test_freie_kugel_beendet_absprache(self):
        self.z.plan_traeger = self.tr
        self.m.fordert_ball = True
        denken.alle_denken(self.z)
        self.assertFalse(self.z.laufplaene)
        self.assertFalse(self.m.fordert_ball)

    def test_bremsen_vor_beiden_seitenlinien(self):
        for y, vy in [(1, -3), (11, 3)]:
            self.m.y, self.m.vy = y, vy
            self.m.ziel = (15, y)
            denken._seitenlinie(self.m)
            self.assertLess((self.m.ziel[1] - y) * vy, 0)

    def test_querlaufender_verteidiger(self):
        g = self.z.teams[1].spieler[0]
        self.tr.x, self.tr.y = 5, 6
        g.x, g.y = 6.5, 7.6

        def chance(vy):
            g.vy = vy
            return denken._pass_erfolg(self.z, self.tr, self.m, (10, 6), 0.6, "pass", [g])
        self.assertLess(chance(-6), chance(6))
