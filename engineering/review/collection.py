"""Fresh subprocess per experiment. Run from repo root with --jobs 3."""

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "alternatives/hibrit"))
SLOTS = {
    # Bounds are millimetres, relative to the original hybrid frame.
    "baseline": (330, 710, -150, 0),
    "narrow": (350, 690, -120, 0),
    "edge": (220, 920, -450, 0),
    "external": (220, 920, -450, 0),
    "h02": (220, 920, -450, 0),
    "h02-fine": (220, 920, -450, 0),
    "tray": (220, 860, -300, 0),
    "small": (300, 840, -180, 0),
    "tiny": (330, 710, -150, 0),
}


def measure(job):
    import mujoco
    import numpy as np
    from hibrit import cell

    mode, count, seed = job
    cell.SLOT = tuple(v / 1000 for v in SLOTS[mode])
    if mode in ("external", "h02", "h02-fine"):
        from hibrit import h02

        assert h02.SLOT == cell.SLOT, (
            "Update the independent bounds after changing the tray"
        )
        cell.felt = h02.external
        if mode.startswith("h02"):
            h02.configure()
    shallow = mode in ("tray", "small", "tiny")
    if shallow:
        original = cell.felt

        def raised():
            xml = original()
            top, bottom = xml.split('<geom name="binfloor"')
            return (
                top.replace(' 0.01000" pos=', ' 0.00500" pos=').replace(
                    ' -0.01000"/>', ' -0.00500"/>'
                )
                + '<geom name="binfloor"'
                + bottom.replace(' 0.00500" pos=', ' 0.00200" pos=')
                .replace(' -0.21500"/>', ' -0.02600"/>')
                .replace(' 0.09400" pos=', ' 0.00700" pos=')
                .replace(' -0.11500"/>', ' -0.01700"/>')
            )

        cell.felt = raised
    c, m = cell.table(
        per_hand=count // 7,
        dealer=count % 7,
        seed=seed,
        kw={"dt": 0.0001} if mode == "h02-fine" else None,
    )
    seg = c.d.xpos[c.cb]
    x0, x1, y0, y1 = cell.SLOT
    inside = (
        (seg[:, :, 0] >= x0)
        & (seg[:, :, 0] <= x1)
        & (seg[:, :, 1] >= y0)
        & (seg[:, :, 1] <= y1)
        & (seg[:, :, 2] < -0.005)
        & (seg[:, :, 2] >= (-0.026 if shallow else -0.215))
    ).all(axis=1)
    # Each flexible card consists of seven oriented box segments.
    r = np.abs(c.d.xmat[c.cb].reshape(count, -1, 3, 3))
    param = cell.P()
    half = r @ np.array([param.card_w / param.n_seg, param.card_l, param.card_t]) * 0.5
    bottom = -0.024 if shallow else -0.210
    tol = 0.0005  # numerical allowance at contact planes (not a mechanical tolerance)
    offset = 0 if mode in ("external", "h02", "h02-fine") else 0.002
    lo = np.array([x0 - offset, y0 - offset, bottom]) - tol
    hi = np.array([x1 + offset, y1 + offset, -0.005]) + [tol, tol, 0.0]
    fits = ((seg - half >= lo) & (seg + half <= hi)).all(axis=(1, 2))
    clearance = float((-(seg + half)[:, :, 2]).min() * 1000)
    return dict(
        violation_direction_mm=[
            (np.maximum(0, (lo - (seg - half)).max(axis=(0, 1))) * 1000)
            .round(3)
            .tolist(),
            (np.maximum(0, ((seg + half) - hi).max(axis=(0, 1))) * 1000)
            .round(3)
            .tolist(),
        ],
        violation_mm=(
            np.maximum(0, np.maximum(lo - (seg - half), (seg + half) - hi)).max(
                axis=(0, 1)
            )
            * 1000
        )
        .round(3)
        .tolist(),
        contained=int(fits.sum()),
        clearance_mm=round(clearance, 2),
        job=job,
        mujoco=mujoco.__version__,
        numpy=np.__version__,
        **m,
        inside=int(inside.sum()),
        missed=[
            [int(i), *(seg[i].mean(0) * 1000).round(1).tolist()]
            for i in np.flatnonzero(~inside)
        ],
    )


def run(job):
    process = subprocess.run(
        [sys.executable, __file__, "--job", *map(str, job)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(process.stdout)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", nargs=3)
    parser.add_argument("--jobs", default=3, type=int, choices=(1, 2, 3))
    parser.add_argument("--cases", nargs="+", default=list(SLOTS), choices=list(SLOTS))
    parser.add_argument("--count", type=int, default=33, choices=(19, 33))
    parser.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    args = parser.parse_args()
    if args.job:
        mode, n, s = args.job
        print(json.dumps(measure((mode, int(n), int(s)))))
    else:
        tasks = [(mode, args.count, s) for s in args.seeds for mode in args.cases]
        with ThreadPoolExecutor(args.jobs) as pool:
            for result in pool.map(run, tasks):
                print(json.dumps(result), flush=True)
