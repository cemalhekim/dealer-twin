"""Plan a deterministic gantry path on the last deformed H03 card meshes (mm)."""

from pathlib import Path
import base64, json, math, re
import numpy as np
from shapely.geometry import Polygon, Point

ROOT = Path(__file__).resolve().parents[2]


def records():
    html = (ROOT / "out/exports/Hibrit-03.html").read_text()
    return json.loads(
        re.search(
            r'<script type="application/json" id="data">(.*?)</script>', html, re.S
        )[1]
    )["rec"]


def mesh(q):
    w, x, y, z = q[3:7] / np.linalg.norm(q[3:7])
    X = np.array([1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)])
    Y = np.array([2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)])
    Z = np.cross(X, Y)
    angles = np.cumsum([0, *q[7:] / 10000])
    path = np.vstack(
        [
            np.zeros(3),
            np.cumsum(
                9 * (np.outer(np.cos(angles), X) - np.outer(np.sin(angles), Z)), axis=0
            ),
        ]
    )
    return (q[:3] / 20 - 4.5 * X + path)[:, None, :] + np.array([-44, 44])[
        None, :, None
    ] * Y


def geometry(c):
    return mesh(
        np.frombuffer(base64.b64decode(c["q"]), dtype="<i2")[-13:].astype(float)
    )


def height(g, x, y):
    # Piecewise linear elevation on seven rectangular facets.
    p = np.array([x, y]) - g[0, 0, :2]
    u = g[0, 1, :2] - g[0, 0, :2]
    a = np.array([-u[1], u[0]])
    t = (g[:, 0, :2] - g[0, 0, :2]) @ a
    j = int(np.clip(np.searchsorted(t / t[-1], p @ a / t[-1]) - 1, 0, 6))
    v = g[j + 1, 0] - g[j, 0]
    b, d = np.linalg.solve(np.stack([v[:2], u], axis=1), [x, y] - g[j, 0, :2])
    return g[j, 0, 2] + b * v[2] + d * (g[0, 1, 2] - g[0, 0, 2])


def order(gs):
    polys = [Polygon(g[[0, 0, 7, 7], [0, 1, 1, 0], :2]) for g in gs]
    above = [set() for _ in gs]
    for i, p in enumerate(polys):
        for j in range(i):
            a = p.intersection(polys[j])
            if a.area < 0.01:
                continue
            xy = a.centroid.coords[0]
            dz = height(gs[i], *xy) - height(gs[j], *xy)
            above[j if dz > 0 else i].add(i if dz > 0 else j)
    remaining = set(range(len(gs)))
    while remaining:
        top = [i for i in remaining if not above[i] & remaining]
        if not top:
            raise ValueError(("interlocked", remaining, above))
        i = max(top, key=lambda i: gs[i][:, :, 2].mean())
        remaining.remove(i)
        yield i


def plan(r):
    gs = [geometry(c) for c in r["cards"]]
    if len(gs) > 48:
        raise ValueError("cassette full")
    if np.min(gs, axis=(0, 1, 2)).tolist()[2] < -210.5:
        raise ValueError("floor")
    if np.any(np.min(gs, axis=(0, 1, 2))[:2] < [219.5, -456.5]) or np.any(
        np.max(gs, axis=(0, 1, 2))[:2] > [780.5, 0.5]
    ):
        raise ValueError("outside")
    todo = list(order(gs))
    if len(set(todo)) != len(gs):
        raise ValueError("missing card")
    steps = []
    for k, i in enumerate(todo):
        g = gs[i]
        x, y, z = g[3:5].mean(axis=(0, 1))
        v = g[4, 0] - g[3, 0]
        u = g[0, 1] - g[0, 0]
        normal = np.cross(v, u)[2] / (9 * 88)
        if abs(normal) < 0.98:
            raise ValueError("tilted")
        yaw = math.atan2(-u[0], u[1])
        flip = bool(normal < 0)
        # Reject any obstruction above the two 8 mm cups, including 1 mm margin.
        for j in todo[k + 1 :]:
            b = gs[j]
            poly = Polygon(b[[0, 0, 7, 7], [0, 1, 1, 0], :2])
            for sign in (-1, 1):
                for a in np.linspace(0, 2 * math.pi, 16, endpoint=False):
                    xy = (
                        np.array([x, y])
                        + sign * 12 * u[:2] / 88
                        + 5 * np.array([math.cos(a), math.sin(a)])
                    )
                    if poly.covers(Point(*xy)) and height(b, *xy) > height(g, *xy):
                        raise ValueError(("blocked", i, j))
        steps.append(dict(i=i, x=x, y=y, z=z, yaw=yaw, flip=flip))
    return steps


if __name__ == "__main__":
    dest = ROOT / "out/h03"
    for s in ["round", "full"]:
        r = json.loads((dest / f"rec_{s}.json").read_text())
        steps = plan(r)
        print(s, len(steps), [k for k, p in enumerate(steps) if p["flip"]])
        (dest / f"{s}.json").write_text(json.dumps(steps, indent=2))
