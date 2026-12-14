import unittest
from pathlib import Path

from twin.model import (Table, basic_strategy, hand_total, load_params, move_ms, set_dotted)
from twin.run import campaign
from twin.sim import Twin

BASE = Path(__file__).resolve().parent.parent / "params" / "baseline.json"


def params(**dotted):
    p = load_params(BASE)
    for k, v in dotted.items():
        set_dotted(p, k.replace("__", "."), v)
    return p


class ModelTests(unittest.TestCase):
    def test_move_time_monotonic(self):
        prof = {"a": 30, "v": 4.5, "j": 1.15}
        times = [move_ms(d / 100, prof) for d in range(0, 120)]
        self.assertEqual(times[0], 0.0)
        self.assertTrue(all(b >= a for a, b in zip(times, times[1:])))

    def test_reach_ok_for_baseline(self):
        self.assertTrue(Table(params()["geometry"]).reach_report()["ok"])

    def test_hand_totals(self):
        self.assertEqual(hand_total(["As", "Kd"]), (21, True))
        self.assertEqual(hand_total(["As", "Ad", "9c"]), (21, True))
        self.assertEqual(hand_total(["Ts", "6d", "Kc"]), (26, False))

    def test_strategy_samples(self):
        self.assertEqual(basic_strategy(["8s", "8d"], "Th", True, True), "split")
        self.assertEqual(basic_strategy(["6s", "5d"], "6h", False, True), "double")
        self.assertEqual(basic_strategy(["Ts", "6d"], "6h", False, True), "stand")
        self.assertEqual(basic_strategy(["Ts", "6d"], "Th", False, True), "hit")

    def test_unknown_override_rejected(self):
        with self.assertRaises(KeyError):
            set_dotted(params(), "eoat.no_such_key", 1)


class SimTests(unittest.TestCase):
    def test_ledger_holds_over_many_shoes(self):
        twin = Twin(params(), seed=3)
        for _ in range(1500):
            twin.play_round()  # check_ledger() raises on any break
        self.assertTrue(twin.ledger_ok)
        self.assertGreater(twin.shoe_count, 50)

    def test_seed_is_reproducible(self):
        a, _ = campaign(params(), 300, seed=11)
        b, _ = campaign(params(), 300, seed=11)
        a.pop("wall_s")
        b.pop("wall_s")
        self.assertEqual(a, b)

    def test_all_variants_run(self):
        for p in (params(game__rule="enhc"), params(scoop__mode="radial"), params(eoat__n_pads=1),
                  params(motion__profile="boost"), params(eoat__topup="empty")):
            summary, _ = campaign(p, 200, seed=5)
            self.assertTrue(summary["ledger_ok"])
            self.assertGreater(summary["metrics"]["DT2 initial deal / card"]["n"], 0)

    def test_hole_card_is_face_down_until_reveal(self):
        twin = Twin(params(), seed=2, log_rounds=20)
        for _ in range(20):
            twin.play_round()
        places = [e for e in twin.events if e["kind"] == "place"]
        face_down = [e for e in places if not e["face_up"]]
        reveals = [e for e in twin.events if e["kind"] == "reveal"]
        self.assertEqual(len(face_down), 20)
        self.assertEqual(len(reveals), 20)

    def test_metrics_are_positive_and_ordered(self):
        s, _ = campaign(params(), 500, seed=9)
        for name, v in s["metrics"].items():
            if v["n"]:
                self.assertGreater(v["p50"], 0, name)
                self.assertLessEqual(v["p50"], v["p99"], name)


if __name__ == "__main__":
    unittest.main()
