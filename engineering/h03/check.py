"""Recompute the H03 plan from the embedded physics replay and check failure cases."""

from plan import plan, geometry, records
import numpy as np
import json


def reject(r):
    try:
        plan(r)
    except ValueError:
        return
    raise AssertionError("unsafe plan accepted")


def run():
    data = records()
    output = {}
    for s, n in [("round", 19), ("full", 33)]:
        r = data[s]
        actual = plan(r)
        assert [x["i"] for x in actual] == [x["i"] for x in r["plan"]]
        assert sorted(x["i"] for x in actual) == list(range(n))
        assert not r["metrics"]["left"]
        assert all(
            abs(q[k] - v[k]) < 1e-7
            for q, v in zip(actual, r["plan"])
            for k in ("x", "y", "z", "yaw", "flip")
        )
        g = np.array([geometry(c) for c in r["cards"]])
        worst = np.min(
            np.minimum(g[:, :, :, :2] - [220, -456], [780, 0] - g[:, :, :, :2])
        )
        assert worst > 0
        # Swept XY support of a rotating 63 x 88 mm rectangle below the rim.
        u = np.linspace(0, 1, 1001)
        gaps = []
        for q in actual:
            a = q["yaw"] * (1 - u)
            x = q["x"] * (1 - u) + 842 * u
            y = q["y"] * (1 - u) - 228 * u
            dx = 31.5 * abs(np.cos(a)) + 44 * abs(np.sin(a))
            dy = 44 * abs(np.cos(a)) + 31.5 * abs(np.sin(a))
            gaps.append(np.min([x - dx - 220, 920 - x - dx, y - dy + 456, -y - dy]))
        assert min(gaps) > 0, min(gaps)
        output[s] = dict(
            travel_margin_mm=round(float(min(gaps)), 3),
            cards=n,
            flip_count=sum(x["flip"] for x in actual),
            edge_margin_mm=round(float(worst), 3),
        )
        reject(dict(cards=r["cards"] * 3))
    # Worst corner excursion at controlled translation and yaw errors.
    for d, angle in [(0.5, 0.5), (1, 1), (1.5, 2)]:
        a = np.deg2rad(angle)
        mx = 33.5 - (d + 31.5 * np.cos(a) + 44 * np.sin(a))
        my = 45.5 - (d + 44 * np.cos(a) + 31.5 * np.sin(a))
        output[str((d, angle))] = dict(
            x_mm=round(float(mx), 3),
            y_mm=round(float(my), 3),
            fits=bool(min(mx, my) > 0),
        )
    assert output["(0.5, 0.5)"]["fits"] and not output["(1, 1)"]["fits"]
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    run()
