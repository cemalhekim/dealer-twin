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
        self.assertTrue(self.data["checks"][1]["ok"])
        self.assertTrue(at(r["turn"])["c"]["vacuum"])
        self.assertTrue(any(f["c"]["gate"] > 1 for f in self.data["frames"]))

    def test_overhead_pickup(self):
        meta = self.data["meta"]
        frames = self.data["frames"]
        index = meta["tracked"].index("pad")
        for i, t in enumerate(meta["marks"]["picks"]):
            end = round(t * 100)
            descent = [f["b"][index] for f in frames[end - 9 : end]]
            self.assertTrue(all(p[:2] == descent[-1][:2] for p in descent))
            self.assertAlmostEqual(descent[0][2] - descent[-1][2], 0.030)
            self.assertFalse(frames[end - 3]["c"]["vacuum"])
            self.assertTrue(all(f["c"]["vacuum"] for f in frames[end - 2 : end]))
            lift = frames[end : end + 6]
            card = meta["tracked"].index(meta["cards"][i])
            self.assertAlmostEqual(lift[-1]["b"][card][2], 0.03015)
            self.assertTrue(all(f["b"][index][:2] == descent[-1][:2] for f in lift))
            for f in frames[end - 2 : round(meta["release"][i] * 100)]:
                import numpy as np

                gap = np.array(f["b"][index][:3]) - f["b"][card][:3]
                np.testing.assert_allclose(gap, [0, 0, 0.00415], atol=2e-6)

    def test_direct_joint_transfers(self):
        import numpy as np

        from physics.integrated import HOME
        from physics.joint_path import joints

        m = self.data["meta"]
        frames = self.data["frames"]
        tool = m["tracked"].index("tool")
        for i, (pick, release) in enumerate(zip(m["marks"]["picks"], m["release"])):
            start = round(pick * 100) + 6
            end = round(release * 100)
            card = m["tracked"].index(m["cards"][i])
            home = next(
                j
                for j in range(end, end + 50)
                if np.linalg.norm(frames[j]["b"][tool][:2] - HOME[:2]) < 1e-6
            )
            for poses in (frames[start - 1 : end], frames[end - 1 : home + 1]):
                q = np.array([joints(f["b"][tool]) for f in poses])
                moving = np.linalg.norm(np.diff(q, axis=0), axis=1) > 1e-6
                steps = np.flatnonzero(moving)
                self.assertGreater(len(steps), 20)
                self.assertTrue(np.all(np.diff(steps) == 1))
                path = q[steps[0] : steps[-1] + 2]
                delta = path[-1] - path[0]
                phase = (path - path[0]) @ delta / (delta @ delta)
                self.assertTrue(np.all(np.diff(phase) > 0), (i, phase))
                np.testing.assert_allclose(
                    path, path[0] + np.outer(phase, delta), atol=2e-6
                )
            # 55 mm encloses a horizontal 88 x 63 mm card at every yaw.
            for f in frames[start - 1 : end]:
                x, y, z = np.array(f["b"][card][:3]) - m["origin"]
                if abs(x) <= 0.101 and abs(y) <= 0.089:
                    self.assertGreater(z, 0.029)

    def test_motion_envelope_and_pipeline(self):
        import numpy as np

        from physics.joint_path import NOMINAL

        m = self.data["meta"]
        tm = m["timing"]
        self.assertTrue(tm["motion"]["speed_ok"])
        self.assertTrue(np.all(np.array(tm["motion"]["accel"][:3]) <= NOMINAL))
        self.assertTrue(all(check["ok"] for check in self.data["checks"]))
        self.assertLess(sum(tm["deal_cycles"][:16]), 10.4)
        self.assertLess(max(tm["deal_cycles"]), 0.65)
        r = m["marks"]
        self.assertEqual(len(tm["deal_cycles"]), 19)
        self.assertEqual(
            r["requests"][:2], [e["t"] for e in r["decisions"] if e["draw"] is not None]
        )
        self.assertEqual(r["requests"][-1], r["reveal"])
        for i, t in enumerate([r["deal_start"]] + m["release"][:15] + r["requests"]):
            self.assertAlmostEqual(tm["deal_cycles"][i], m["release"][i] - t)
            if i == 0 or i >= 16:
                self.assertEqual(r["stage"][i], t)
                self.assertAlmostEqual(r["feed"][i]["ready"] / 100 - t, 0.25)
        self.assertEqual(tm["loads"]["bin_count"], 19)
        self.assertLess(np.ptp([f["c"]["pad"] for f in self.data["frames"]]), 0.0508)

    def test_cage_and_lift_interlocks(self):
        import numpy as np

        m = self.data["meta"]
        r = m["marks"]
        frames = self.data["frames"]
        self.assertEqual([i for i, j in enumerate(r["feed"]) if j["flip"]], [HOLE])
        for i, job in enumerate(r["feed"]):
            idx = m["tracked"].index(m["cards"][i])
            stop = round(100 * r["picks"][i])
            if 0 < i < 16:
                self.assertGreaterEqual(job["start"], r["feed"][i - 1]["lift"])
                self.assertGreaterEqual(
                    job["depart"], round(100 * r["picks"][i - 1]) + 12
                )
                self.assertLess(job["start"] / 100, m["release"][i - 1])
            for t in range(job["start"], stop + 1):
                f = frames[t - 1]
                pos = np.array(f["b"][idx][:3]) - m["origin"]
                if t >= job["lift"]:
                    np.testing.assert_allclose(
                        pos, [0, 0, f["b"][-1][2] + 0.00015], atol=1e-6
                    )
                if i == HOLE and job["center"] <= t <= job["depart"]:
                    np.testing.assert_allclose(pos, [-0.1, 0, -0.08185], atol=1e-6)
            self.assertGreaterEqual(stop - job["ready"], 8)
            self.assertAlmostEqual(frames[stop - 1]["c"]["slide"], 0.082)
        job = r["feed"][HOLE]
        self.assertGreater(frames[job["center"] - 1]["c"]["normal"], 0.99)
        self.assertLess(frames[job["depart"] - 1]["c"]["normal"], -0.99)
        self.assertAlmostEqual(frames[job["center"] + 9]["c"]["normal"], 0)

    def test_timing_matches_vacuum_and_frame_clock(self):
        data = self.data
        m = data["meta"]
        frames = data["frames"]
        for i, f in enumerate(frames, 1):
            self.assertAlmostEqual(f["t"], i / m["fps"])
        for t in m["release"]:
            i = round(t * m["fps"]) - 1
            self.assertEqual(frames[i - 1]["c"]["vacuum"], 1)
            self.assertEqual(frames[i]["c"]["vacuum"], 0)

    def test_sensitivity_and_deadline_failure(self):
        import numpy as np

        from physics.joint_path import NOMINAL

        slow = compose(acc=0.5 * np.array(NOMINAL))
        self.assertGreater(max(slow["meta"]["timing"]["deal_cycles"]), 0.65)
        delayed = compose(seal_ticks=4)
        self.assertAlmostEqual(delayed["meta"]["timing"]["deal_cycles"][0], 0.65)
        self.assertFalse(next(c for c in delayed["checks"] if "650" in c["name"])["ok"])

    def test_card_clears_cage_and_table(self):
        import mujoco as mj
        import numpy as np

        from physics.slider import CORNERS

        m = self.data["meta"]
        r = m["marks"]
        frames = self.data["frames"]
        for i, job in enumerate(r["feed"]):
            idx = m["tracked"].index(m["cards"][i])
            for t in range(job["start"], job["ready"] + 1):
                p = np.array(frames[t - 1]["b"][idx])
                rot = np.empty(9)
                mj.mju_quat2Mat(rot, p[3:])
                corners = (
                    CORNERS[:, [1, 0, 2]] @ rot.reshape(3, 3).T / 1000
                    + p[:3]
                    - m["origin"]
                )
                if t <= job["lift"]:
                    self.assertLess(corners[:, 2].max(), -0.030)
                else:
                    self.assertLess(abs(corners[:, 0]).max(), 0.046)
                    self.assertLess(abs(corners[:, 1]).max(), 0.034)
            # No extra cards fed ahead of an unscheduled request.
            if i >= 16:
                self.assertEqual(job["start"], round(100 * r["requests"][i - 16]))
                self.assertAlmostEqual(frames[job["start"] - 1]["c"]["slide"], 0)

    def test_cleanup_and_standby(self):
        import numpy as np

        m = self.data["meta"]
        frames = self.data["frames"]
        for name in ("tool", "pad", "scoop", "slider", "trapdoor"):
            idx = m["tracked"].index(name)
            first, last = (np.array(f["b"][idx]) for f in (frames[0], frames[-1]))
            np.testing.assert_allclose(first[:3], last[:3], atol=0.00005)
            self.assertAlmostEqual(abs(first[3:] @ last[3:]), 1, places=4)
        for f in frames[
            round(m["marks"]["cleanup_start"] * 100) : round(m["marks"]["dump"] * 100)
        ]:
            self.assertAlmostEqual(f["c"]["slide"], 0.082)
