import unittest

import numpy as np

from physics.integrated import compose
from physics.scara_screen import MODELS, screen


class RobotSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = compose()
        m = data["meta"]
        i = m["tracked"].index("tool")
        p = np.array([f["b"][i] for f in data["frames"]])
        cls.rows = list(screen(p, m["marks"], m["fps"]))

    def test_geometry(self):
        self.assertEqual({r["model"] for r in self.rows}, set(MODELS))
        rejected = {r["model"] for r in self.rows if r["radial_margin_mm"] < 0}
        self.assertTrue({"OMRON i4-850H", "Staubli TS2-80"} <= rejected)
        for r in self.rows:
            if r["model"] in rejected or not MODELS[r["model"]][6]:
                self.assertNotIn("cap90_worst_ms", r)
            else:
                self.assertLessEqual(r["endpoint_16_ms"], r["trace_16_ms"] + 1e-6)
                self.assertGreaterEqual(r["cap90_16_ms"], 9780)

    def test_timing(self):
        rows = {r["model"]: r for r in self.rows if r.get("elbow_sign") == 1}
        s = rows["Staubli TS2-100"]
        self.assertLess(s["deal_speed_ratio"], 0.9)
        self.assertGreater(s["entry_scale"], 1.9)
        self.assertLess(s["remaining_speed_ratio"], 0.9)
        self.assertEqual(s["cap90_worst_ms"], 630)
        self.assertEqual(s["cap90_16_ms"], 9780)
        self.assertGreater(rows["MELFA RH-12FRH8535"]["cap90_worst_ms"], 650)
