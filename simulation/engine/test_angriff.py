import random
import unittest

from angriff import NEUTRAL, STILE, lauf_bonus, mischen, pass_bonus
from start import Zone, testteams


class Angriffsstile(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(250)
        self.a, self.b = testteams(3, 3)
        self.tr, self.m, _ = self.a.spieler
        self.tr.x, self.tr.y = 25, 6

    def test_mix_kombiniert_und_begrenzt(self):
        stil = mischen("tiki-taka", "fluegel", "doppelpass")
        self.assertEqual(stil.kurz, 1)
        self.assertEqual(stil.doppelpass, 1)
        self.assertEqual(stil.breite, 1)
        self.assertEqual(mischen("tiki-taka", "tiki-taka"), STILE["tiki-taka"])
        self.assertEqual(mischen(), NEUTRAL)

    def test_fluegel_und_zentrum_bevorzugen_unterschiedliche_laufwege(self):
        mitte, aussen = (30, 6), (30, 1.5)
        for stil, besser, schlechter in (("fluegel", aussen, mitte), ("zentrum", mitte, aussen)):
            profil = STILE[stil]
            self.assertGreater(lauf_bonus(profil, self.m, self.tr, besser, False),
                               lauf_bonus(profil, self.m, self.tr, schlechter, False))

    def test_pass_gewichte(self):
        tiki = STILE["tiki-taka"]
        lauf = STILE["laufpaesse"]
        kurz, tief = (29.5, 6), (35, 6)
        self.assertGreater(pass_bonus(tiki, self.tr, kurz, "pass", 0.6, False, False),
                           pass_bonus(tiki, self.tr, tief, "steilpass", 0.6, False, False))
        self.assertGreater(pass_bonus(lauf, self.tr, tief, "steilpass", 0.6, False, False),
                           pass_bonus(lauf, self.tr, kurz, "pass", 0.6, False, False))
        self.assertGreater(pass_bonus(lauf, self.tr, tief, "steilpass", 0.7, False, False),
                           pass_bonus(lauf, self.tr, tief, "steilpass", 0.4, False, False))

    def test_konter_beginnt_erst_beim_besitzwechsel(self):
        zone = Zone(self.a, self.b)
        rot = self.b.spieler[0]
        zone._kugel_nehmen(self.tr)
        self.assertEqual(zone.konter_bis, 0)
        zone.t = 1
        zone._kugel_nehmen(self.m)
        self.assertEqual(zone.konter_bis, 0)
        zone.t = 2
        zone._kugel_nehmen(rot)
        self.assertEqual(zone.konter_bis, 4.5)
        zone.t = 3
        zone._kugel_nehmen(self.b.spieler[1])
        self.assertEqual(zone.konter_bis, 4.5)
        self.assertEqual(zone.statistik["ballgewinne"], 1)
        zone.ruhend_fuer = self.a
        zone._kugel_nehmen(self.tr)
        self.assertEqual(zone.konter_bis, 0)
        self.assertEqual(zone.statistik["ballgewinne"], 1)

    def test_konter_bonus_nach_ballgewinn(self):
        ziel = (34, 6)
        stil = STILE["konter"]
        self.assertEqual(pass_bonus(stil, self.tr, ziel, "pass", 0.7, False, False), 0)
        self.assertGreater(pass_bonus(stil, self.tr, ziel, "pass", 0.7, False, True), 0)
