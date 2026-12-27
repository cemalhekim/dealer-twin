"""Regression checks on the actual H02 HTML, against the independently exported runs."""

from pathlib import Path
import csv
import json
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "alternatives/hibrit"))
from hibrit import h02


class H02(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        html = (ROOT / "out/exports/Hibrit-02.html").read_text()
        cls.data = json.loads(
            re.search(
                r'<script type="application/json" id="data">(.*?)</script>', html, re.S
            )[1]
        )
        cls.rec = cls.data["rec"]

    def test_records(self):
        for scene in ("round", "split", "shoe", "full"):
            self.assertEqual(
                self.rec[scene],
                json.loads((h02.RESULTS / f"rec_{scene}.json").read_text()),
            )

    def test_opening(self):
        r = self.rec["round"]
        self.assertEqual([x["seat"] for x in r["lays"][:16]], list(range(8)) * 2)
        self.assertEqual([x["i"] for x in r["lays"] if not x["up"]], [15])
        self.assertLess(r["metrics"]["deal16"], 6)
        self.assertEqual(r["metrics"]["hole_seen"], 0)
        self.assertGreater(r["metrics"]["hole_seen_bare"], 0)
        self.assertFalse(r["metrics"]["touched"])
        self.assertLess(max(r["metrics"]["err"]), 10)
        self.assertAlmostEqual(r["lays"][-1]["req"] - r["t_reveal"], h02.REVEAL_WAIT)
        prev = r["t_start"]
        for card in r["lays"]:
            start = prev if card["kind"] == "initial" else card["req"]
            self.assertLess(card["rest"] - start, 0.650)
            prev = card["rest"]

    def test_service(self):
        for scene in ["round", "full"]:
            m = self.rec[scene]["metrics"]
            self.assertEqual(m["left"], 0)
            self.assertLess(m.get("clear", m.get("time")), 5)
        self.assertLess(self.rec["shoe"]["metrics"]["first_card"], 30)
        self.assertLessEqual(h02.SLOT[-1], 0)

    def test_sweep(self):
        with (ROOT / "engineering/review/occupancy.csv").open() as f:
            rows = [r for r in csv.DictReader(f) if r["case"] == "H02"]
        self.assertEqual(len(set(r["seats"] for r in rows)), 127)
        self.assertEqual(sum(int(r["over_or_at_650"]) for r in rows), 0)
        self.assertEqual(
            max(float(r["max_ms"]) for r in rows), self.data["results"]["slow"]
        )


if __name__ == "__main__":
    if sys.argv[1:] == ["--extract"]:
        H02.setUpClass()
        h02.RESULTS.mkdir(parents=True, exist_ok=True)
        for scene in ("round", "split", "shoe", "full"):
            path = h02.RESULTS / f"rec_{scene}.json"
            if not path.exists():
                with path.open("x") as out:
                    json.dump(H02.rec[scene], out)
                print(path)
    else:
        unittest.main()
