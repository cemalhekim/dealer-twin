"""Optimistic, quasi-static squaring screen on measured Hibrit 03 card headings.
Run from the repo root with NumPy and Shapely. Dimensions in mm and angles in radians.
"""

import base64
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "h03"))
from plan import mesh, records

W, L = 63.0, 88.0
D = np.hypot(W, L)
A = np.arctan2(L, W)


def wrap(t):
    return (t + np.pi / 2) % np.pi - np.pi / 2


def up(x):
    return np.cross(x[4, 0] - x[3, 0], x[0, 1] - x[0, 0])[2] > 0


def edges(record):
    """First recorded leading edge over the lip; reject a missing or misordered crossing."""
    rows = []
    for c in record["cards"]:
        f = np.frombuffer(base64.b64decode(c["f"]), dtype="<u2") / record["fps"]
        q = (
            np.frombuffer(base64.b64decode(c["q"]), dtype="<i2")
            .astype(float)
            .reshape(-1, 13)
        )
        start = record["phases"][-2][0]
        for k in np.flatnonzero(f >= start):
            g = mesh(q[k])
            if np.min(g[:, :, 1]) <= 0:
                break
        else:
            raise ValueError("Missing card")
        assert mesh(q[k - 1])[:, :, 1].min() > 0
        v = g[0, 1] - g[0, 0]
        rows.append(
            [
                np.arctan2(-v[0], v[1]) % np.pi,
                up(g),
                up(mesh(q[-1])),
                f[k],
                g[:, :, 0].min(),
                g[:, :, 0].max(),
                g[:, :, 2].max(),
            ]
        )
    return np.array(rows).T


def close(t, axis, gap, mu):
    """Independent, centred layers sharing one rigid jaw opening; Coulomb screening."""
    a = np.deg2rad(axis)
    s = wrap(t - a)
    u = abs(s)
    span = D * np.cos(A - u)
    stuck = abs(A - u) <= np.arctan(mu)
    floor = np.where(stuck, span, np.where(u > A, L, W))
    actual = np.maximum(gap, floor.max(axis=-1, keepdims=True))
    b = np.arccos(np.clip(actual / D, 0.0, 1.0))
    updated = np.where(span > actual + 1e-8, A + np.where(u > A, b, -b), u)
    return wrap(a + np.sign(s) * updated), actual


def run(t, mu, offset=0):
    gaps = []
    for axis, g in [(45, 88.5), (135, 88.5), (90, 64.0)]:
        t, actual = close(t, axis + offset, g, mu)
        gaps.append(actual)
    a = abs(wrap(t - np.deg2rad(90 + offset)))
    ok = (W * np.cos(a) + L * np.sin(a) <= 67) & (L * np.cos(a) + W * np.sin(a) <= 91)
    return ok, np.concatenate(gaps, axis=-1)


def screen(record):
    t, up, after, when, x0, x1, z = edges(record)
    print(
        f"{len(t)} cards, lip x {x0.min():.1f}..{x1.max():.1f} mm, top centreline {z.max():.1f} mm, arrival window {np.ptp(when):.3f} s"
    )
    print(f"face up at lip / bottom: {int(sum(up))}/{int(sum(after))}")
    print(
        "ideal 90-degree single-axis attraction:",
        int(sum(abs(wrap(t - np.pi / 2)) < A)),
    )
    # ±2 degrees independent heading perturbations, deterministic, same across settings.
    sample = t + np.deg2rad(np.random.default_rng(42).uniform(-2, 2, (1000, len(t))))
    for mu in (0, 0.01, 0.03, 0.05, 0.1, 0.15, 0.2):
        ok, gaps = run(t, mu)
        pert, _ = run(sample, mu)

        def retry(u, mu=mu):
            for axis in (45, 135):
                u, _ = close(u, axis, 88.5, mu)
            return run(u, mu)[0]

        print(
            f"mu={mu:.2f} gaps {gaps.round(2)} fit {int(ok.sum())} / {len(t)} complete perturbed {int(pert.all(axis=1).sum())} / 1000 retry fit {int(retry(t).sum())} perturbed {int(retry(sample).all(axis=1).sum())} / 1000"
        )


if __name__ == "__main__":
    assert np.isclose(run(np.deg2rad([0.0, 90.0]), 0)[0].sum(), 2)
    assert not run(np.deg2rad([0.0, 90.0]), 0.2)[0].all()
    data = records()
    for name in ("round", "full"):
        screen(data[name])
