"""Runs the MuJoCo gripper scenario at design speed and requires every physical check to pass.

Needs mujoco (use the project venv: .venv/bin/python -m unittest tests.test_physics).
"""
import unittest

try:
    import mujoco  # noqa: F401
except ImportError:  # pragma: no cover
    mujoco = None


@unittest.skipIf(mujoco is None, "mujoco not installed")
class PhysicsScenario(unittest.TestCase):
    def test_all_checks_pass_at_design_speed(self):
        from physics.run_scenario import run

        result = run(fps=30)
        failed = [f"{c['name']}: {c['detail']}" for c in result["checks"]
                  if not c["ok"]]
        self.assertEqual(len(result["checks"]), 13)
        self.assertEqual(failed, [])
        meta = result["meta"]
        m = meta["marks"]
        self.assertEqual(len(meta["release"]), 19)
        self.assertLess(meta["release"][15], m["decisions"][0]["t"])
        self.assertLess(m["decisions"][-1]["t"], m["turn"])
        self.assertLess(m["turn"], m["reveal"])
        self.assertLess(m["reveal"], meta["release"][-1])
        self.assertLess(meta["release"][-1], m["settle"])
        self.assertLess(m["settle"], m["cleanup_start"])
        # Observe the recorded motion, independent of actuator commands.
        def pose(body, t):
            frame = min(result["frames"], key=lambda f: abs(f["t"]-t))
            return frame["b"][meta["tracked"].index(body)]

        self.assertEqual(meta["shoe"]["capacity"], 416)
        self.assertNotIn("shuttle", meta["tracked"])
        self.assertNotIn("shoe", meta["timing"])
        fixed = meta["tracked"].index("magazine")
        for frame in result["frames"]:
            self.assertEqual(frame["b"][fixed], result["frames"][0]["b"][fixed])
        self.assertEqual(len(meta["flips"]), 19)
        for name, pick in zip(meta["cards"], m["picks"]):
            x, _, _, _, qx, qy, _ = pose(name, pick)
            self.assertLess(1 - 2*(qx*qx + qy*qy), -.99)
            self.assertAlmostEqual(x, meta["shoe"]["pos"][0], delta=.001)
            self.assertGreater(pose(name, pick+.15)[0]-x, .060)
        self.assertGreater(pose("follower", m["settle"])[2]-pose("follower", .5)[2], .005)
        # Relative hinge angle from the dot product of the two unit quaternions.
        def door_cos(t):
            return abs(sum(a*b for a, b in zip(pose("scoop", t)[3:], pose("trapdoor", t)[3:])))

        self.assertGreater(door_cos(m["gate_open"]-.04), .999)
        self.assertLess(door_cos(m["gate_open"]+.11), .75)
        self.assertGreater(door_cos(m["dump"]), .999)
        for name in meta["cards"]:
            self.assertGreater(pose(name, m["gate_open"])[2], meta["bin"]["top"])
            self.assertLess(pose(name, m["dump"])[2], meta["bin"]["top"])

        hole = meta["tracked"].index("c16")
        for frame in result["frames"]:
            if frame["t"] >= m["turn"]:
                break
            _, _, _, _, x, y, _ = frame["b"][hole]
            self.assertLess(1 - 2 * (x*x + y*y), 0)


if __name__ == "__main__":
    unittest.main()
