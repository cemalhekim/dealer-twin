import unittest
from itertools import product

import numpy as np

from physics import cassette_feed as cf


class CassetteFeed(unittest.TestCase):
    def test_nominal_and_timestep(self):
        for dt in (1e-4, 5e-5):
            r, _ = cf.run(dt=dt)
            self.assertTrue(r["ok"], r)
            self.assertLess(r["peak"], cf.HOOD_TOP - 2)

    def test_friction_and_leaf_force(self):
        for mu, p in product((0.20, 0.30, 0.40), (0.15, 0.30)):
            r, _ = cf.run(mu=mu, preload=p)
            self.assertTrue(r["ok"], r)

    def test_cards_stay_face_up_without_the_turn(self):
        r, _ = cf.run(flip=False)
        self.assertTrue(r["ok"], r)
        self.assertGreater(r["b"][4], 0.999)

    def test_sightline_test_rejects_an_exposed_card(self):
        origin = np.array([0, 0.28, 0])
        inside = cf.PRINT + [-91.2, 0, -0.15]
        self.assertTrue(cf.hidden([inside], [0], origin))
        self.assertFalse(cf.hidden([inside + [30, 0, 0]], [0], origin))


if __name__ == "__main__":
    unittest.main()
