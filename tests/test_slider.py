import unittest
from physics.slider import run, special
from physics.round_plan import HOLE


class TestSlider(unittest.TestCase):
    def test_half_feed_is_only_for_dealer_second_card(self):
        for seats in range(1, 8):
            self.assertEqual(
                [k for k in range(1, 20) if special(k, seats)], [2 * seats + 2]
            )
        self.assertTrue(special(HOLE + 1, 7))

    def test_card_turns_before_second_push(self):
        r, frames = run(record=True)
        self.assertTrue(r["ok"], r)
        self.assertAlmostEqual(r["edge"], 44, delta=0.1)
        self.assertGreater(r["peak"], 95)
        self.assertFalse(r["blocked"])
        self.assertAlmostEqual(frames[312][19], 137.3, delta=0.1)
        self.assertLess(frames[319][10] ** 2 + frames[319][13] ** 2, 0.01)
        self.assertLess(r["normal"], -0.999)

    def test_do_not_lift_bad_half_feed(self):
        r, _ = run(half=48)
        self.assertFalse(r["grip"])
        self.assertFalse(r["ok"])
