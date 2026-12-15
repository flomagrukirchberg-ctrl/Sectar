import random
import unittest

import denken
from start import Zone, testteams


class TestOffensive(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(23)
        team, b = testteams(3, 3)
        self.z = Zone(team, b)
        self.s, self.m, self.a = team.spieler
        self.s.x, self.s.y = 10, 4
        self.m.x, self.m.y = 15, 7
        self.z.ruhend_fuer = None
        self.z.kugel.traeger = self.s

    def pass_spielen(self):
        denken._pass_ausfuehren(self.z, self.s, self.m, (15, 7), "pass", 0.6)()

    def test_anschluss(self):
        self.pass_spielen()
        denken._freie_kugel(self.z)
        self.assertEqual(self.s.plan, "doppelpass")
        self.assertGreater(self.s.ziel[0], self.s.x)
        self.assertEqual(self.m.plan, "zur_kugel")
        self.assertEqual(self.a.plan, "breite")

    def test_doppelpass_nur_nach_zweitem_fang(self):
        self.pass_spielen()
        self.z._kugel_nehmen(self.m)
        self.assertIs(self.z.rueckpass_an, self.s)
        denken._pass_ausfuehren(self.z, self.m, self.s, (16, 4), "pass", 0.6)()
        self.assertEqual(self.z.statistik["doppelpaesse"], 0)
        self.z._kugel_nehmen(self.s)
        self.assertEqual(self.z.statistik["doppelpaesse"], 1)

    def test_abgefangen(self):
        self.pass_spielen()
        self.z._kugel_nehmen(self.z.teams[1].spieler[0])
        self.assertIsNone(self.z.rueckpass_an)

    def test_laufpass(self):
        self.m.vx = 3
        ziel, flug = denken._laufpass(self.s, self.m, None)
        self.assertGreater(ziel[0], self.m.x)
        self.assertGreater(flug, 0)

    def test_selbst_aufgehoben_ist_kein_zielpass(self):
        self.pass_spielen()
        self.z._kugel_nehmen(self.s)
        self.assertEqual(self.z.statistik["gezielt"], 0)
        self.assertIsNone(self.z.rueckpass_an)

    def test_verspaetete_rueckgabe(self):
        self.pass_spielen()
        self.z._kugel_nehmen(self.m)
        self.z.t += 2
        denken._pass_ausfuehren(self.z, self.m, self.s, (16, 4), "pass", 0.6)()
        self.z._kugel_nehmen(self.s)
        self.assertEqual(self.z.statistik["doppelpaesse"], 0)

    def test_keine_anschlusslaeufe_bei_freier_kugel(self):
        self.pass_spielen()
        self.z.kugel.wurf = None
        denken._freie_kugel(self.z)
        self.assertNotIn(self.s.plan, ("breite", "doppelpass"))

    def test_fruehes_bremsen(self):
        self.pass_spielen()
        k = self.z.kugel
        k.x, k.y, k.z = 10, 7, 1.2
        k.vx, k.vy, k.vz = 9, 0, 4.905
        self.m.vx, self.m.vy = 7, 0
        denken._freie_kugel(self.z)
        self.assertEqual(self.m.plan, "ball_annehmen")
        self.assertLess(self.m.tempo_wunsch, 1)

    def test_anschlusslauf_gespiegelt(self):
        s = self.z.teams[1].spieler[0]
        s.x, s.y = 25, 4
        x, y = denken._anschlusslauf(s, (19, 5), [])
        self.assertLess(x, s.x)
        self.assertTrue(0 < y < denken.BREITE)
