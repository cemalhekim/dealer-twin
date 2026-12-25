import unittest
from physics.integrated import compose
from physics.round_plan import HOLE


class IntegratedTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = compose()

    def test_only_new_gripper_and_slider(self):
        names = self.data["meta"]["tracked"]
        self.assertTrue({"tool", "pad", "scoop", "slider", "trapdoor"}.issubset(names))
        self.assertFalse(
            {
                "rotor",
                "feed",
                "finger_up",
                "finger_down",
                "magazine",
                "follower",
            }.intersection(names)
        )
        self.assertTrue(
            all(
                not {"flip", "clamp", "feed"}.intersection(f["c"])
                for f in self.data["frames"]
            )
        )

    def test_deal_and_reveal(self):
        m = self.data["meta"]
        r = m["marks"]
        self.assertEqual(len(m["release"]), 19)
        self.assertEqual(len(r["stage"]), 19)
        self.assertTrue(
            all(
                start < pick < end
                for start, pick, end in zip(r["stage"], r["picks"], m["release"])
            )
        )
        self.assertLess(r["picks"][14], r["picks"][15])
        self.assertLess(m["release"][17], r["turn"])
        self.assertLess(r["turn"], m["release"][18])

        def at(t):
            return self.data["frames"][round(t * 100) - 1]

        self.assertLess(at(r["picks"][HOLE])["c"]["normal"], -0.99)
        self.assertLess(at(m["release"][HOLE])["c"]["normal"], -0.99)
        self.assertGreater(at(r["reveal"])["c"]["normal"], 0.99)
        self.assertFalse(self.data["checks"][1]["ok"])
        self.assertTrue(at(r["turn"])["c"]["vacuum"])
        self.assertTrue(any(f["c"]["gate"] > 1 for f in self.data["frames"]))

    def test_overhead_pickup(self):
        meta = self.data["meta"]
        frames = self.data["frames"]
        index = meta["tracked"].index("pad")
        for i, t in enumerate(meta["marks"]["picks"]):
            end = round(t * 100)
            descent = [f["b"][index] for f in frames[end - (25 if i == HOLE - 1 else 12):end]]
            self.assertTrue(all(p[:2] == descent[-1][:2] for p in descent))
            self.assertGreater(descent[0][2] - meta["origin"][2], 0.095)
            lift = frames[end:end + (46 if i == HOLE - 1 else 12)]
            card = meta["tracked"].index(meta["cards"][i])
            self.assertGreater(lift[-1]["b"][card][2] - meta["origin"][2], 0.109)
            if i != HOLE - 1:
                self.assertTrue(all(f["b"][index][:2] == descent[-1][:2] for f in lift))

    def test_direct_joint_transfers(self):
        from physics.integrated import HOME
        from physics.joint_path import joints
        import numpy as np

        m = self.data["meta"]
        frames = self.data["frames"]
        tool = m["tracked"].index("tool")
        for i, (pick, release) in enumerate(zip(m["marks"]["picks"], m["release"])):
            start = round(pick * 100) + (46 if i == HOLE - 1 else 12)
            end = round(release * 100)
            card = m["tracked"].index(m["cards"][i])
            home = next(j for j in range(end, end + 50)
                        if np.linalg.norm(frames[j]["b"][tool][:2] - HOME[:2]) < 1e-6)
            for poses in (frames[start-1:end], frames[end-1:home+1]):
                q = np.array([joints(f["b"][tool]) for f in poses])
                moving = np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-6
                steps = np.flatnonzero(moving)
                self.assertGreater(len(steps), 20)
                self.assertTrue(np.all(np.diff(steps) == 1))
                path = q[steps[0]:steps[-1]+2]
                delta = path[-1] - path[0]
                phase = (path - path[0]) @ delta / (delta @ delta)
                self.assertTrue(np.all(np.diff(phase) > 0), (i, phase))
                np.testing.assert_allclose(path, path[0] + np.outer(phase, delta), atol=2e-6)
            # 55 mm encloses a horizontal 88 x 63 mm card at every yaw.
            for f in frames[start-1:end]:
                x, y, z = np.array(f["b"][card][:3]) - m["origin"]
                if -0.246 <= x <= 0.176 and abs(y) <= 0.090:
                    self.assertGreater(z, 0.096)

    def test_motion_envelope_and_pipeline(self):
        import numpy as np
        from physics.joint_path import NOMINAL
        m = self.data["meta"]
        tm = m["timing"]
        self.assertTrue(tm["motion"]["speed_ok"])
        self.assertTrue(np.all(np.array(tm["motion"]["accel"][:3]) <= NOMINAL))
        self.assertLess(sum(tm["deal_cycles"][:16]) + tm["prep"], 18.88)
        for i in range(1, HOLE):
            self.assertGreaterEqual(m["marks"]["stage"][i] - .13 + 1e-6,
                                    m["marks"]["picks"][i-1] + .03)
            self.assertLess(m["marks"]["stage"][i], m["release"][i-1])
