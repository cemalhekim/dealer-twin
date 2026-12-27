"""Screen one-packet-per-seat collection against the H03 pre-sweep meshes."""

from pathlib import Path
import base64, json, math, sys
import numpy as np
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "engineering/h03"), str(ROOT / "alternatives/hibrit")]
from plan import records, mesh
from hibrit import h02


def read_pose(card, frame):
    f = np.frombuffer(base64.b64decode(card["f"]), dtype="<u2")
    i = np.searchsorted(f, frame, side="right") - 1
    assert i >= 0
    q = (
        np.frombuffer(base64.b64decode(card["q"]), dtype="<i2")
        .reshape(-1, 13)[i]
        .astype(float)
    )
    g = mesh(q)
    assert np.cross(g[4, 0] - g[3, 0], g[0, 1] - g[0, 0])[2] > 0
    return g


def hands(r, name):
    t = r.get("t_clear", r["metrics"].get("t0"))
    cards = [read_pose(c, int(t * r["fps"])) for c in r["cards"]]
    poses = {}
    ids = {}
    for seat in range(9 if name.startswith("C") else 8):
        indices = (
            [i for i, l in enumerate(r["lays"]) if l["seat"] == seat]
            if name in ("round", "C19")
            else (list(range(seat, 28, 7)) if seat < 7 else list(range(28, 33)))
        )
        if seat >= 7 and name == "C":
            indices = [30, 31, 32] if seat == 7 else [28, 29]
        if seat >= 7 and name == "C19":
            indices = [18] if seat == 7 else [7, 15]
        key = str(seat + 1) if seat < 7 else ("D" if seat == 7 else "E")
        ids[key] = indices
        g = np.array([cards[i] for i in indices]).reshape(-1, 3)[:, :2]
        angle = math.radians(h02.h.P().seat_deg[seat]) if seat < 7 else 0
        rot = np.array(
            [[math.cos(angle), -math.sin(angle)], [math.sin(angle), math.cos(angle)]]
        )
        local = g @ rot.T
        cen = ((local.max(0) + local.min(0)) / 2) @ rot
        if name == "C" and seat == 7:
            cen[0] -= 12
        if name == "C19" and seat == 7:
            cen[0] = -70.78
        poses[key] = (*cen, angle, *np.ptp(local, axis=0))
    return poses, ids, np.array(cards)


def polar(point):
    x, y, angle = point[:3]
    phi = math.atan2(x, y)
    return phi, math.hypot(x, y) / 1000, angle - phi


def run(name, r):
    h02.configure()
    poses, ids, cards = hands(r, name)
    assert sorted(i for group in ids.values() for i in group) == list(range(len(cards)))
    dealer = "DE" if name.startswith("C") else "D"
    stops = len(ids)
    poses["S"] = (-380 * math.sin(math.pi / 3), 190, -math.pi / 3)
    poses["B"] = (530, -125, math.pi / 2)
    assert all(178 < math.hypot(x, y + 130) < 800 for x, y, *_ in poses.values())
    cache = {}

    def cost(a, b):
        if (a, b) not in cache:
            phi, dist, psi = polar(poses[a])
            pa = h02.h.Path(h02.h.P(), phi, dist, psi)
            phi, dist, psi = polar(poses[b])
            pa.goto(phi, dist, psi=psi)
            cache[a, b] = round(pa.t * 1000)
        return cache[a, b]

    def time(seq):
        return sum(cost(a, b) for a, b in zip(seq, seq[1:]))

    choices = ["S" + "1234567"[:i] + dealer + "1234567"[i:] + "B" for i in range(8)]
    best = min(choices, key=time)
    ms = time(best)
    direct = time("S" + "B".join("123" + dealer + "4567") + "B")
    pa = h02.h.Path(h02.h.P(), *polar(poses["S"]))
    for s in best[1:]:
        phi, dist, psi = polar(poses[s])
        pa.goto(phi, dist, psi=psi)
    assert round(pa.t * 1000) == ms
    J = np.array([h02.hp.pol2j(pa.rp, q)[:, 0] for q in pa.rows])
    w = -(J[:, 0] + J[:, 1] + J[:, 2])

    def dims(seq):
        return np.round(np.max([poses[s][3:] for s in seq], axis=0), 2).tolist()

    margins = {}
    if name.startswith("C"):
        mouth = np.array([70, 85])
        outline = box(-73, -88, 73, 88)
        for s in ids:
            x, y, a, *_ = poses[s]
            R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
            g = (cards[:, :, :, :2] - [x, y]) @ R.T
            inside = (mouth - np.max(abs(g[ids[s]]), axis=(0, 1, 2))).min()
            outside = min(
                outline.distance(Polygon(g[i][[0, 0, 7, 7], [0, 1, 1, 0]]))
                for i in range(len(cards))
                if i not in ids[s]
            )
            assert min(inside, outside) > 0
            margins[s] = [round(float(inside), 3), round(outside, 3)]
    return dict(
        margins_mm=margins,
        n=len(r["cards"]),
        player_max_mm=dims("1234567"),
        dealer_mm=dims(dealer),
        ids=ids,
        route=best,
        poses_mm_deg={
            s: [round(x, 2), round(y, 2), round(math.degrees(a), 2)]
            for s, (x, y, a, *_) in poses.items()
        },
        move_ms=ms,
        legs_ms=[cost(a, b) for a, b in zip(best, best[1:])],
        j4_deg=np.round(np.rad2deg([w.min(), w.max()]), 2).tolist(),
        each_trip_ms=direct,
        seat_budget_ms=(5000 - ms - 200) / stops,
        total_ms={str(d): ms + stops * d + 200 for d in [200, 300, 400, 500]},
    )


if __name__ == "__main__":
    data = records()
    print(
        json.dumps(
            {
                s: run(s, data[{"C": "full", "C19": "round"}.get(s, s)])
                for s in ["round", "full", "C", "C19"]
            },
            indent=2,
        )
    )
