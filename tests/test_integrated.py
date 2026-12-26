import unittest

import numpy as np

from physics import cassette_feed as cf
from physics.integrated import CLOCK, LAYOUTS, O, compose
from physics.joint_path import BASE_Y, CATALOGUE, LIMITS, NOMINAL, REACH, joints
from physics.round_plan import HOLE


class Cell:
    """Requirements shared by both feeder layouts."""

    layout = None

    @classmethod
    def setUpClass(cls):
        cls.data = compose(layout=cls.layout)
        cls.m = cls.data["meta"]
        cls.frames = cls.data["frames"]
        cls.idx = {k: i for i, k in enumerate(cls.m["tracked"])}
        cls.poses = np.array([f["b"] for f in cls.frames])

    def ticks(self, key):
        v = self.m["release"] if key == "release" else self.m["marks"][key]
        return [round(100 * t) for t in v]

    def test_targets(self):
        tm = self.m["timing"]
        self.assertEqual(len(tm["deal_cycles"]), 19)
        self.assertLess(max(tm["deal_cycles"]), 0.60)
        self.assertLess(sum(tm["deal_cycles"][:16]) + tm["prep"], 8.0)
        self.assertLess(tm["cleanup_total"], 5.0)
        self.assertTrue(all(c["ok"] for c in self.data["checks"]), self.data["checks"])
        self.assertEqual(tm["loads"]["bin_count"], 19)
        # Intervals are recomputed from vacuum release in the recording itself.
        vac = np.array([f["c"]["vacuum"] for f in self.frames])
        for t in self.ticks("release"):
            self.assertEqual((vac[t - 2], vac[t - 1]), (1, 0))
        r = self.m["marks"]
        begin = [r["deal_start"], *self.m["release"][:15], *r["requests"]]
        for t0, t1, v in zip(begin, self.m["release"], tm["deal_cycles"]):
            self.assertAlmostEqual(t1 - t0, v)

    def test_joint_limits(self):
        motion = self.m["timing"]["motion"]
        self.assertTrue(np.all(np.array(motion["deal_speed"]) <= LIMITS * 1.001))
        self.assertTrue(np.all(np.array(motion["full_speed"]) <= CATALOGUE))
        self.assertLessEqual(motion["tcp_accel"], NOMINAL[0])
        self.assertLess(motion["radius"][1], REACH)
        self.assertLess(motion["j4_span_deg"], 1000)
        self.assertLess(motion["z_span"], 0.4)

    def test_transfers_follow_one_joint_phase(self):
        tool = self.poses[:, self.idx["tool"]]
        for start, end, _, _ in self.m["marks"]["legs"]:
            q = np.array([joints(p) for p in tool[start - 1 : end]])
            delta = q[-1] - q[0]
            phase = (q - q[0]) @ delta / (delta @ delta)
            self.assertTrue(np.all(np.diff(phase) > 0))
            np.testing.assert_allclose(q, q[0] + np.outer(phase, delta), atol=2e-6)

    def test_card_is_at_rest_under_the_cup_and_clears_the_pocket(self):
        contact, picks, release = map(self.ticks, ("contact", "picks", "release"))
        for i, name in enumerate(self.m["cards"]):
            card, pad = self.poses[:, self.idx[name]], self.poses[:, self.idx["pad"]]
            a, p, r = contact[i], picks[i], release[i]
            self.assertGreater(a, round(100 * self.m["marks"]["ready"][i]))
            self.assertEqual(p - a, 2)
            self.assertLess(np.linalg.norm(card[a - 1, :2] - O[:2]), 0.001)
            np.testing.assert_allclose(card[a - 1 : p], card[[a - 1]].repeat(p - a + 1, 0), atol=1e-6)
            np.testing.assert_allclose(pad[a - 1 : p, :2], O[:2].reshape(1, 2).repeat(p - a + 1, 0), atol=1e-6)
            # Cup stays fixed on the card until release.
            gap = np.linalg.norm(pad[p - 1 : r - 1, :3] - card[p - 1 : r - 1, :3], axis=1)
            self.assertLess(np.ptp(gap), 2e-5)
            # Card is above every pocket rim (2.5 mm) before it shifts 0.5 mm.
            moved = np.linalg.norm(card[p - 1 : r, :2] - card[p - 1, :2], axis=1)
            near = (moved > 0.0005) & (moved < 0.110)
            self.assertGreater(card[p - 1 : r, 2][near].min(), 0.004)
            # The landing cup is over the pocket by the time it is below 5 mm.
            low = pad[a - 8 : a, 2] < 0.009
            self.assertLess(np.abs(pad[a - 8 : a, :2][low] - O[:2]).max(initial=0), 0.010)

    def test_hole_card(self):
        n = np.array([f["c"]["normal"] for f in self.frames])
        picks, release = self.ticks("picks"), self.ticks("release")
        self.assertTrue(np.all(n[self.ticks("contact")[HOLE] - 1 : release[HOLE]] < -0.99))
        self.assertGreater(n[round(100 * self.m["marks"]["reveal"]) - 1], 0.99)
        self.assertLess(picks[HOLE - 1], picks[HOLE])

    def test_no_card_is_separated_from_the_order(self):
        s = self.m["marks"]["stage"]
        self.assertEqual(s, sorted(s))
        self.assertEqual(s[16:], self.m["marks"]["requests"])

    def test_loop_is_closed(self):
        for k in ("tool", "pad", "scoop", "slider", "trapdoor"):
            a, b = self.poses[0, self.idx[k]], self.poses[-1, self.idx[k]]
            np.testing.assert_allclose(a[:3], b[:3], atol=5e-5)
            self.assertAlmostEqual(abs(a[3:] @ b[3:]), 1, places=4)
        jump = np.linalg.norm(np.diff(self.poses[:, self.idx["tool"], :3], axis=0), axis=1)
        self.assertLess(jump.max(), 0.08)

    def test_margin(self):
        slow = compose(layout=self.layout, acc=0.6 * np.array(NOMINAL))
        self.assertLess(max(slow["meta"]["timing"]["deal_cycles"]), 0.65)
        late = compose(layout=self.layout, seal_ticks=5, release_ticks=3)
        self.assertLess(max(late["meta"]["timing"]["deal_cycles"]), 0.65)
        bad = compose(layout=self.layout, acc=0.4 * np.array(NOMINAL))
        self.assertFalse(next(c for c in bad["checks"] if "650" in c["name"])["ok"])


class Slide(Cell, unittest.TestCase):
    layout = "slide"

    def test_shuttle_and_cassette_interlocks(self):
        r = self.m["marks"]
        picks, contact = self.ticks("picks"), self.ticks("contact")
        cycle = cf.PUSH + cf.RETRACT
        strokes = [r["load"][0], *r["push"]]
        self.assertTrue(np.all(np.diff(strokes) >= cycle))
        for i, start in enumerate(r["push"]):
            self.assertGreaterEqual(contact[i], start + cf.PUSH + cf.SETTLE)
            if i:
                self.assertGreaterEqual(start, picks[i - 1] + cf.CLEAR)
        # Pawls are home before the cassette turns and wait until it stops.
        turn = round(100 * r["half_start"])
        self.assertGreaterEqual(turn, r["load"][HOLE] + cycle)
        self.assertGreaterEqual(r["push"][HOLE], turn + cf.TURN)
        shuttle = np.array([f["c"]["slide"] for f in self.frames])
        self.assertLess(np.abs(shuttle[turn : turn + cf.TURN]).max(), 1e-9)


class Lift(Cell, unittest.TestCase):
    layout = "lift"

    def test_cage_and_lift_interlocks(self):
        feed = self.m["marks"]["feed"]
        picks = self.ticks("picks")
        self.assertEqual([i for i, j in enumerate(feed) if j["flip"]], [HOLE])
        for i in range(1, 16):
            self.assertGreaterEqual(feed[i]["start"], feed[i - 1]["lift"])
            self.assertGreaterEqual(feed[i]["depart"], picks[i - 1] + 12)


class Layout(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(set(LAYOUTS), {"slide", "lift"})
        self.assertAlmostEqual(CLOCK, -np.pi / 2)
        # Feeder hood starts in front of the 200 mm robot base plate.
        self.assertGreater(O[1] - 0.232, BASE_Y + 0.100)


if __name__ == "__main__":
    unittest.main()
