"""Choose the SCARA for this cell: every model gets its own best base and pickup.

A leg is limited by catalogue joint speeds (90 %) and by the TCP acceleration
that the catalogue 25-300-25 mm cycle implies. No torque or controller model.
Sources in engineering/scara.md.
"""

import csv
import json
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from .joint_path import cycle_acceleration, s_curve
from .run_scenario import deal_plan

ROOT = Path(__file__).resolve().parents[1]
USE = 0.90
OVERHEAD = 0.06  # landing 10, vacuum 20, lift before travel 20, vent 10 ms
MIN_GAP = 0.345  # pickup to base axis: feeder hood clear of the base plate
UNKNOWN_CYCLE = 0.30  # optimistic stand-in when no catalogue cycle was found
# L1, L2 mm, +/-J2 deg, J1, J2, J4 deg/s, combined XY m/s, cycle s. None: not published.
MODELS = {
    "Stäubli TS2-80": (380, 420, 155, 550, 700, 2500, None, 0.30),
    "Stäubli TS2-100": (580, 420, 160, 550, 700, 2500, None, 0.35),
    "Mitsubishi RH-20FRH85": (525, 325, 153, 280, 450, 1700, None, 0.30),
    "Mitsubishi RH-20FRH100": (525, 475, 153, 280, 450, 1700, None, 0.36),
    "ABB IRB 930-12/0.85": (360, 490, 145, 410, 534, 1702, None, 0.38),
    "ABB IRB 930-12/1.05": (560, 490, 145, 402, 524, 1702, None, 0.39),
    "OMRON i4-850H (sürekli)": (475, 375, 140, 450, 720, 2400, None, 0.50),
    "OMRON i4-850H (kısa süreli)": (475, 375, 140, 450, 720, 2400, None, 0.31),
    "FANUC SR-12iA": (450, 450, 145, 440, 510, 2500, None, None),
    "FANUC SR-20iA": (550, 550, 145, 440, 500, 1700, None, None),
    "Shibaura THE1000": (550, 450, 152, 300, 540, 1100, None, None),
    "Epson GX10-C854S": (450, 400, 152.5, None, None, 2400, 11.0, 0.37),
    "DENSO HM-4085": (350, 500, 147, None, None, 2220, 11.45, 0.31),
    "DENSO HM-40A0": (500, 500, 147, None, None, 2220, 11.39, 0.31),
    "IAI IXA-4NSN60": (350, 250, 140, 300, 750, 2000, None, 0.26),
}
GRID = np.linspace(0, 1, 101)
SHAPES = [s_curve(GRID, r / 100) for r in range(20, 51, 5)]


def recorded():
    """Seat targets and the sweep trace that every robot must reach."""
    d = json.loads((ROOT / "out/cad/replay.json").read_text())
    m = d["meta"]
    tracked = m["tracked"]
    a = round(m["marks"]["cleanup_start"] * 100) + 24
    b = round(m["marks"]["dump"] * 100)
    settled = d["frames"][a - 25]["b"]
    plan = deal_plan()[:16]
    goals = np.array([settled[tracked.index(p[0])][:2] for p in plan])
    sweep = np.array([f["b"][tracked.index("tool")][:2] for f in d["frames"][a:b]])
    return goals, np.array([p[3] for p in plan]), sweep


def legs(spec, base, pick, sign, goals, yaws, use=USE, cycle=None):
    a, b, _, s1, s2, s4, xy, listed = spec
    a, b = a / 1000, b / 1000
    acc = cycle_acceleration(cycle or listed or UNKNOWN_CYCLE)
    p = np.vstack([[0, pick], goals])
    x, y = p[:, 0], p[:, 1] - base
    e = sign * np.arccos((x * x + y * y - a * a - b * b) / (2 * a * b))
    q = np.arctan2(y, x) - np.angle(a + b * np.exp(1j * e))
    q = np.pi / 2 + np.remainder(q - np.pi / 2 + np.pi, 2 * np.pi) - np.pi
    d1, d2 = (q[1:] - q[0])[:, None], (e[1:] - e[0])[:, None]
    df = d1 + d2
    d4 = np.abs(yaws[:, None] - df)
    best = np.full(len(goals), np.inf)
    for u, v, dv in SHAPES:
        link = b * np.exp(1j * (e[0] + d2 * u))
        tangent, curvature = a * d1 + link * df, a * d1**2 + link * df**2
        t = [d4[:, 0] * v.max() / math.radians(s4 * use)]
        for d, s in ((d1, s1), (d2, s2)):
            if s:
                t.append(np.abs(d[:, 0]) * v.max() / math.radians(s * use))
        if xy:
            t.append(np.abs(tangent * v).max(axis=1) / (xy * use))
        t.append(np.sqrt(np.abs(1j * tangent * dv - curvature * v**2).max(axis=1) / acc))
        best = np.minimum(best, np.max(t, axis=0))
    return best


def screen(name, cycle=None):
    spec = MODELS[name]
    a, b, j2 = spec[0] / 1000, spec[1] / 1000, spec[2]
    goals, yaws, sweep = recorded()
    inner = abs(a + b * np.exp(1j * math.radians(j2)))
    row = {"model": name, "cycle_s": cycle or spec[7], "joint_speeds": bool(spec[3])}
    best = None
    for base in np.arange(-0.34, -0.015, 0.02):
        r = np.hypot(sweep[:, 0], sweep[:, 1] - base)
        if r.max() > a + b - 0.005 or r.min() < inner + 0.005:
            continue
        for pick in (0.20, 0.24, 0.28):
            if pick - base < max(MIN_GAP, inner + 0.02):
                continue
            for sign in (1, -1):
                t = legs(spec, base, pick, sign, goals, yaws, cycle=cycle)
                gaps = OVERHEAD + t[:-1] + t[1:]
                key = (gaps.max(), gaps.sum() + t[0], base, pick, sign)
                best = min(best or key, key)
    if best is None:
        return row | {"reach": False}
    return row | {
        "reach": True, "tcp_acc": cycle_acceleration(cycle or spec[7] or UNKNOWN_CYCLE),
        "worst_ms": 1000 * best[0], "sixteen_ms": 1000 * best[1],
        "base_y_mm": 1000 * best[2], "pick_y_mm": 1000 * best[3], "elbow": best[4],
    }


def main():
    with ProcessPoolExecutor() as pool:
        rows = list(pool.map(screen, MODELS))
    rows.sort(key=lambda r: r.get("worst_ms", 1e9))
    keys = max(rows, key=len).keys()
    with (ROOT / "engineering/scara.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: round(v, 1) if isinstance(v, float) and k != "cycle_s" else v for k, v in r.items()})
            print({k: round(v, 2) if isinstance(v, float) else v for k, v in r.items()})


if __name__ == "__main__":
    main()
