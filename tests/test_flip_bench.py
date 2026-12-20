"""Regression tests for the bench-only controls."""

import unittest

from physics.flip_bench import DT, schedule


class TestBench(unittest.TestCase):
    def test_cam_and_timing(self):
        for case in ("safe20", "sync_trial"):
            s, m, _ = schedule(case)
            self.assertEqual(len(m["flips"]), 19)
            for start, end in m["flips"]:
                self.assertAlmostEqual(end - start, 0.232)
                self.assertAlmostEqual(s.ctrl_at("feed", start + 0.030), 0.012)
                self.assertAlmostEqual(s.ctrl_at("feed", start + 0.231), 0)
                self.assertAlmostEqual(s.ctrl_at("cam", start + 0.237), 0)
                self.assertAlmostEqual(s.ctrl_at("cam", start + 0.229), 0.0025)

    def test_seal_needs_contiguous_contact(self):
        _, _, bench = schedule("safe20")
        for i in range(16):
            self.assertFalse(bench.sealed("a", i * DT))
        self.assertFalse(bench.sealed("b", 16 * DT))
        self.assertTrue(bench.sealed("a", 16 * DT))
        self.assertFalse(bench.sealed("a", 18 * DT))
        bench.broken = True
        self.assertTrue(bench.release(True))
        self.assertFalse(bench.release(False))
        self.assertFalse(bench.release(True))

    def test_drives_and_first_card(self):
        from physics.run_scenario import run

        s, m, bench = schedule("safe20")
        t = m["flips"][0][0]
        run(fps=10, script=(s, m), drive=bench, probe=bench.probe, t_stop=t + 0.24)
        row = lambda ms: bench.log[round((t + ms / 1000) / DT)]
        self.assertEqual(row(39)[16], 1)
        self.assertGreater(min(row(50)[12:14]), 1.0)
        self.assertAlmostEqual(row(172)[6], 3.14159, places=3)
        self.assertEqual(row(195)[16], 1)
        self.assertFalse(bench.overloads)

    def test_passive_tangent_and_flat(self):
        from physics.passive import LEAD, profile

        self.assertAlmostEqual(profile(0), 1.1)
        self.assertAlmostEqual(profile(LEAD), 0)
        self.assertLess(profile(LEAD - 1e-4) / 1e-4, 1e-4)
        self.assertEqual(profile(16), 0)

    def test_passive_entry_and_release(self):
        from physics.run_scenario import run

        s, marks, b = schedule("p35")
        t = marks["flips"][0][0]
        self.assertNotIn("cam", s.ctrl)
        res = run(fps=10, script=(s, marks), drive=b, probe=b.probe, t_stop=t + 0.24)
        self.assertNotIn(
            "cam", [res["model"].actuator(i).name for i in range(res["model"].nu)]
        )

        def row(ms):
            return b.log[round((t + ms / 1000) / DT)]

        for col in (15, 30):
            self.assertLess(abs(row(0)[col]), 0.00001)
            self.assertTrue(0.00010 < row(40)[col] < 0.0002)
            self.assertLess(abs(row(232)[col]), 0.00003)
        self.assertGreater(min(row(50)[12:14]), 0.75)
        self.assertEqual(row(195)[16], 1)
        self.assertLess(row(0)[42], -0.995)
        self.assertGreater(row(195)[42], 0.995)
        self.assertFalse(b.overloads)
