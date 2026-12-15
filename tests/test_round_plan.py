import unittest

from physics.round_plan import HOLE, INITIAL, N_CARDS, round_plan, total


class RoundPlan(unittest.TestCase):
    def test_decisions_precede_dealer_draw(self):
        seats, actions, dealer, results = round_plan()
        self.assertEqual(seats[:INITIAL], list(range(8)) * 2)
        self.assertEqual(seats[INITIAL:], [1, 2, 7])
        self.assertEqual([a for a in actions if a[2] is not None],
                         [(1, "hit", 16), (2, "double", 17)])
        self.assertEqual(dealer, [7, HOLE, N_CARDS-1])
        self.assertEqual((total(dealer[:2]), total(dealer)), (16, 19))
        self.assertEqual([r["net"] for r in results], [-1, -1, 2, 1.5, -1, 0, 1])
