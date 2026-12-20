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
