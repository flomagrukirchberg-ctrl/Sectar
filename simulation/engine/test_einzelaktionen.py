import random
import unittest

import denken
from start import Zone, testteams


class Einzelaktionen(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(41)
        a, b = testteams(2, 1)
        self.z = Zone(a, b)
        self.s, self.m = a.spieler
        self.g = b.spieler[0]
        self.s.x, self.s.y = 25, 6
        self.m.x, self.m.y = 29, 3
        self.g.x, self.g.y = 28, 6
        self.z.kugel.traeger = self.s
        self.z.ruhend_fuer = None
        self.s.w.update(haken=90, kreativitaet=90)

    def start(self, art="koerpertaeuschung", blick=None):
        denken._trick_start(self.z, self.s, self.g, art, 0, 1, blick)()

    def test_blick_auf_passstation(self):
        self.assertIs(denken._passfinte(self.s, [self.m], 1), self.m)
        self.assertIsNone(denken._passfinte(self.s, [self.m], -1))
        self.start(blick=denken.pos(self.m))
        denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.s.schaut_auf, (29, 3))
        self.z.kugel.traeger = None
        denken._manoever_schritt(self.z, self.s)
        self.assertIsNone(self.s.schaut_auf)
        self.assertIsNone(self.s.manoever)

    def test_haken_nur_einmal(self):
        self.start()
        self.z.t = 0.4
        for _ in range(2):
            denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.z.statistik["trickfolgen"], 1)
        self.assertEqual(self.s.manoever["art"], "haken")
        self.assertGreater(self.s.ziel[1], self.s.y)

    def test_freie_spur(self):
        self.start()
        self.z.t = 0.4
        self.g.y = 3
        denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.z.statistik["trickfolgen"], 0)

    def test_frueher_beschleunigen(self):
        self.g.vx = -6
        self.start("tempowechsel")
        self.assertAlmostEqual(self.s.manoever["wechsel"], 0.25)

    def test_abschirmen(self):
        self.g.x, self.g.y = 26, 5
        denken._abschirmen(self.s, [self.g])()
        self.assertGreater(self.s.ziel[1], self.s.y)
        self.s.y, self.g.y = 11, 10
        denken._abschirmen(self.s, [self.g])()
        self.assertLess(self.s.ziel[1], self.s.y)

    def test_reaktionsschwaeche(self):
        self.s.w.update(antritt=85, antizipation=80)
        self.g.w["reaktionszeit"] = 20
        self.assertGreater(denken._schwaeche(self.s, self.g, "tempowechsel"), 0)
        self.g.w["reaktionszeit"] = 90
        self.assertEqual(denken._schwaeche(self.s, self.g, "tempowechsel"), 0)

    def test_kein_zu_spaeter_haken(self):
        self.start()
        self.g.vx = -9
        self.z.t = 0.4
        denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.z.statistik["trickfolgen"], 0)

    def test_seitenlinie_verhindert_folgeaktion(self):
        self.s.y = self.g.y = 11
        self.start()
        self.z.t = 0.4
        denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.z.statistik["trickfolgen"], 0)

    def test_erfolgreiche_finte_ohne_extra_haken(self):
        denken._trick_start(self.z, self.s, self.g, "uebersteiger", 1, 1)()
        self.z.t = 0.5
        denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.z.statistik["trickfolgen"], 0)

    def zweiten_verteidiger(self, x, y):
        _, team = testteams(1, 1)
        g = team.spieler[0]
        self.z.teams[1].spieler.append(g)
        g.x, g.y = x, y
        return g

    def test_deckung_auf_einer_ausbruchseite(self):
        g = self.zweiten_verteidiger(28, 8)
        rechts = denken._ausbruchsziel(self.s, "koerpertaeuschung", 1)
        links = denken._ausbruchsziel(self.s, "koerpertaeuschung", -1)
        deckung = denken._deckung_am_ausbruch
        self.assertGreater(deckung(self.s, rechts, [g], 0, 0.6),
                           deckung(self.s, links, [g], 0, 0.6))
        g.getaeuscht_bis = 1
        self.assertEqual(deckung(self.s, rechts, [g], 0, 0.6), 0)

    def test_ausbruch_unter_druck_wechselt_die_seite(self):
        self.zweiten_verteidiger(27.1, 6.875)
        self.g.y = 10
        self.start()
        self.z.t = 0.4
        denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.z.statistik["finte_ausweichen"], 1)
        self.assertLess(self.s.ziel[1], self.s.y)

    def test_tempowechsel_abbrechen_wenn_spur_blockiert(self):
        self.zweiten_verteidiger(27.1, 6)
        self.g.y = 10
        self.start("tempowechsel")
        self.z.t = 0.55
        denken._manoever_schritt(self.z, self.s)
        self.assertEqual(self.z.statistik["finte_abbruch"], 1)
        self.assertIsNone(self.s.manoever)
        self.assertEqual(self.s.naechste_entscheidung, self.z.t)

    def test_laufrichtung_des_zweiten_verteidigers(self):
        g = self.zweiten_verteidiger(27.5, 6)
        self.s.w["antizipation"] = 99
        ziel = denken._ausbruchsziel(self.s, "koerpertaeuschung", 1)
        g.vy = 3
        zur_luecke = denken._deckung_am_ausbruch(self.s, ziel, [g], 0, 0.6)
        g.vy = -3
        aus_der_luecke = denken._deckung_am_ausbruch(self.s, ziel, [g], 0, 0.6)
        self.assertGreater(zur_luecke, aus_der_luecke)
