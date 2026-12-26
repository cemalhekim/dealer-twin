import unittest

import numpy as np

from physics.joint_path import BASE_Y, FIRST, NOMINAL, SECOND, cycle_acceleration
from physics.scara_screen import MODELS, screen


class RobotSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {name: screen(name) for name in MODELS}

    def test_selected_robot_matches_the_cell(self):
        spec, row = MODELS["Stäubli TS2-80"], self.rows["Stäubli TS2-80"]
        self.assertEqual((spec[0], spec[1]), (1000 * FIRST, 1000 * SECOND))
        self.assertAlmostEqual(row["base_y_mm"], 1000 * BASE_Y)
        self.assertEqual(NOMINAL[0], round(cycle_acceleration(spec[7])))

    def test_fastest_opening_among_complete_continuous_data(self):
        full = {
            n: r for n, r in self.rows.items()
            if r["reach"] and r["joint_speeds"] and MODELS[n][7] and "kısa" not in n
        }
        self.assertEqual(min(full, key=lambda n: full[n]["sixteen_ms"]), "Stäubli TS2-80")
        self.assertEqual(min(full, key=lambda n: full[n]["worst_ms"]), "Stäubli TS2-80")

    def test_short_robot_is_rejected_and_slower_cycle_costs_time(self):
        self.assertFalse(self.rows["IAI IXA-4NSN60"]["reach"])
        a, b = (screen("Stäubli TS2-80", c)["sixteen_ms"] for c in (0.30, 0.40))
        self.assertLess(a, b)
        self.assertTrue(np.isfinite(b))


if __name__ == "__main__":
    unittest.main()
