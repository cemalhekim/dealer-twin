"""Measure the last replay frame of the real sweep before any illustrative motions."""

from pathlib import Path
import json, sys, numpy as np

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "engineering/h03"))
from plan import geometry


def analyse(r):
    gs = np.array([geometry(c) for c in r["cards"]])
    x = gs[:, 4, 0] - gs[:, 3, 0]
    y = gs[:, 0, 1] - gs[:, 0, 0]
    center = gs[:, 3:5].mean(axis=(1, 2))
    theta = np.arctan2(-y[:, 0], y[:, 1])
    normal = np.cross(x, y)[:, 2] / (9 * 88)
    return dict(
        cleared=r["metrics"]["left"] == 0,
        sec=r["metrics"]["time"],
        down=int(sum(normal < 0)),
        tilted=int(sum(abs(normal) < 0.98)),
        min_mm=gs.min(axis=(0, 1, 2)).round(2).tolist(),
        max_mm=gs.max(axis=(0, 1, 2)).round(2).tolist(),
        poses=np.c_[center, theta, normal].round(6).tolist(),
    )


if __name__ == "__main__":
    for p in (root / "out/h04").glob("*/rec_full.json"):
        a = analyse(json.loads(p.read_text()))
        print(p.parent.name, {k: v for k, v in a.items() if k != "poses"})
        (p.parent / "depth.json").write_text(json.dumps(a))
