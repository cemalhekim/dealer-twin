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


if __name__ == "__main__":
    unittest.main()
