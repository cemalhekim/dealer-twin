"""Reversible rear console. All coordinates in the local rear-edge frame.
Run in fresh processes so the historic H01 simulation stays untouched.
"""

import functools
from pathlib import Path
import os
import runpy
import sys
import numpy as np
from . import cell as h, path as hp

ROOT = Path(__file__).resolve().parents[3]
RESULTS = ROOT / "out/h02"
SLOT = (0.220, 0.920, -0.450, 0.0)
REVEAL_WAIT = 0.55
MASS = 2.9
SCALE = 0.72


def external():
    boxes = [
        ("felt", (0.0, 0.6, -0.015), (1.2, 0.60, 0.015)),
        ("binfloor", (0.570, -0.225, -0.215), (0.370, 0.245, 0.005)),
        ("binx0", (0.210, -0.225, -0.105), (0.010, 0.225, 0.105)),
        ("binx1", (0.930, -0.225, -0.105), (0.010, 0.225, 0.105)),
        ("biny0", (0.570, -0.460, -0.105), (0.370, 0.010, 0.105)),
        ("biny1", (0.570, 0.010, -0.1445), (0.370, 0.010, 0.0655)),
        ("apron", (0.0, 0.040, -0.0545), (1.05, 0.04, 0.0245)),
    ]
    fmt = lambda v: " ".join(f"{a:.5f}" for a in v)
    return "".join(
        f'<geom name="{name}" class="felt" type="box" size="{fmt(sz)}" pos="{fmt(pos)}"/>'
        for name, pos, sz in boxes
    )


def configure(robot="TS2-80", base=-0.13, mass=MASS, scale=SCALE):
    hp.ROB.update(
        {
            "TS2-80": dict(cyc=0.30, L1=0.38, L2=0.42),
            "TS2-100": dict(cyc=0.35, L1=0.58, L2=0.42),
        }
    )
    # hp.rp subtracts 1 kg for the shaft. Its mtool input needs the combined mass.
    if robot.startswith("TS2-"):
        hp.ROB[robot].update(
            q1d=np.deg2rad(550) * 0.88 / 0.90, q2d=np.deg2rad(700) * 0.88 / 0.90
        )
    hp.CFG.update(
        robot=robot, base=(0.0, base), mtool=mass + hp.TP.P().m_quill, scale=scale
    )
    h.felt = external
    h.SLOT = SLOT
    h.rnd.plan = functools.partial(h.plan, reveal_wait=REVEAL_WAIT)
    hp.STAT.clear()


if __name__ == "__main__":
    if sys.argv[1:] not in (["round"], ["full"], ["split"], ["shoe"]):
        raise SystemExit("python -m hibrit.h02 round|full|split|shoe")
    configure()
    RESULTS.mkdir(parents=True, exist_ok=True)
    os.chdir(RESULTS)
    Path("out").mkdir(exist_ok=True)
    runpy.run_module("hibrit.export", run_name="__main__")
    (RESULTS / "out" / f"rec_{sys.argv[1]}.json").replace(
        RESULTS / f"rec_{sys.argv[1]}.json"
    )
