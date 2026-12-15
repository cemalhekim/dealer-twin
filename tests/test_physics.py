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
        hole = meta["tracked"].index("c16")
        for frame in result["frames"]:
            if frame["t"] >= m["turn"]:
                break
            _, _, _, _, x, y, _ = frame["b"][hole]
            self.assertLess(1 - 2 * (x*x + y*y), 0)


if __name__ == "__main__":
    unittest.main()
