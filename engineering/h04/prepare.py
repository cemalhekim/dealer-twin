"""Generate 1 ms arm samples and screen jaw alignment on the shallow shelf."""

from depth import root, analyse
import json, numpy as np
from packet import polar, h02
from jog import close

out = root / "out/h04"


def motion(plan):
    h02.configure()
    loc = {k: (x, y, np.deg2rad(a)) for k, (x, y, a) in plan["poses_mm_deg"].items()}
    pa = h02.h.Path(h02.h.P(), *polar(loc["S"]))
    steps = []
    for i, key in enumerate(plan["route"][1:]):
        start = pa.t
        angle, r, psi = polar(loc[key])
        pa.goto(angle, r, psi=psi)
        assert round((pa.t - start) * 1000) == plan["legs_ms"][i]
        steps.append(dict(key=key, start=start, at=pa.t, ids=plan["ids"].get(key, [])))
        pa.wait(0.2 if key == "B" else 0.30)
    assert round(pa.t * 1000) == plan["total_ms"]["300"]
    j = np.array([h02.hp.pol2j(pa.rp, q)[:, 0] for q in pa.rows])
    return dict(steps=steps, arm=j.round(7).tolist(), end=pa.t)


def angles(poses, mu):
    t = np.array(poses)[:, 3]
    a = []
    for axis, g in [(45, 88.5), (135, 88.5), (90, 64.0)]:
        t, actual = close(t, axis, g, mu)
        a.append(dict(axis=axis, gap=float(actual[0]), theta=t.tolist()))
    return a


if __name__ == "__main__":
    plan = json.loads((root / "engineering/h04/packet.json").read_text())["C"]
    poses = analyse(json.loads((out / "16/rec_full.json").read_text()))["poses"]
    data = dict(
        motion=motion(plan),
        poses=poses,
        free=angles(poses, 0),
        friction=angles(poses, 0.05),
    )
    for k in ["free", "friction"]:
        a = np.abs(np.array(data[k][-1]["theta"]))
        print(
            k,
            [s["gap"] for s in data[k]],
            np.sum(
                (63 * np.sin(a) + 88 * np.cos(a) <= 67)
                & (88 * np.sin(a) + 63 * np.cos(a) <= 91)
            ),
        )
    (out / "demo.json").write_text(json.dumps(data))
