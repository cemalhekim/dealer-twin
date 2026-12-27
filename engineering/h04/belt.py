"""Screen one-belt capture using H03 approach poses. All lengths are mm."""

import sys
from pathlib import Path
import math
import base64

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "h03"))
from plan import mesh, records


def crossings(r):
    t0 = r.get("t_clear", r["metrics"].get("t0"))
    rows = []
    for i, c in enumerate(r["cards"]):
        frames = np.frombuffer(base64.b64decode(c["f"]), dtype="<u2")
        poses = (
            np.frombuffer(base64.b64decode(c["q"]), dtype="<i2")
            .reshape(-1, 13)
            .astype(float)
        )
        for f, q in zip(frames, poses):
            if f / r["fps"] < t0 or q[1] / 20 > 110:
                continue
            g = mesh(q)
            if g[:, :, 1].min() > 0:
                continue
            U = (g[4, 0] - g[3, 0]) / 9
            V = (g[0, 1] - g[0, 0]) / 88
            z = np.cross(U, V)[2]
            yaw = abs(math.degrees(math.atan2(V[0], V[1])))
            rows.append(
                (
                    i,
                    f / r["fps"] - t0,
                    g[:, :, 0].min(),
                    g[:, :, 0].max(),
                    min(yaw, 180 - yaw),
                    z,
                    g[:, :, 2].mean(),
                )
            )
            break
    return np.array(rows)


def screen(a):
    t = np.sort(a[:, 1])
    widths = a[:, 3] - a[:, 2]
    first, last = t[0], t[-1]
    result = dict(
        count=len(t),
        xmin=a[:, 2].min(),
        xmax=a[:, 3].max(),
        min_z_normal=a[:, 5].min(),
        angle_min_deg=a[:, 4].min(),
        angle_max_deg=a[:, 4].max(),
        max_card_width=widths.max(),
        fit_67mm=int((widths <= 67).sum()),
        fit_92mm=int((widths <= 92).sum()),
        first_s=first,
        last_s=last,
        max_height_centre_mm=a[:, 6].max(),
        peak_50ms=max(int(((t >= k) & (t < k + 0.05 - 1e-8)).sum()) for k in t),
    )
    rows = []
    # FIFO assumes an ideal, ordered queue. Delays below are hypotheses.
    for path in [63, 88]:
        for gap in (10, 20, 30):
            for v in (0.6, 0.8, 1.0, 1.2, 1.4, 1.6):
                for delay in (0.0, 0.2, 0.4):
                    for cycle in (0.0, 0.02, 0.04):
                        pitch = (path + gap) / (v * 1000) + cycle
                        ends = []
                        for arrival in t:
                            ends.append(
                                max(arrival + delay, ends[-1] if ends else 0) + pitch
                            )
                        pending = int((np.array(ends) > last + 1e-8).sum())
                        rows.append(
                            dict(
                                length=path,
                                gap=gap,
                                v=v,
                                start_delay_s=delay,
                                dead_s=cycle,
                                total_s=ends[-1] + 0.1,
                                pending_at_last=pending,
                            )
                        )

    def select(path=88, v=1.2, delay=0.2, cycle=0.02):
        return next(
            r
            for r in rows
            if r["length"] == path
            and r["gap"] == 20
            and r["v"] == v
            and r["start_delay_s"] == delay
            and r["dead_s"] == cycle
        )

    result.update(
        cases=len(rows),
        under_5s=sum(bool(r["total_s"] < 5) for r in rows),
        baseline=select(),
        best=min(rows, key=lambda x: x["total_s"]),
        faster=select(v=1.6),
        crosswise=select(path=63),
        crosswise_fast=select(path=63, v=1.4),
        crosswise_late=select(path=63, v=1.4, delay=0.4),
        min_v_88=(88 + 20) / (1000 * ((5 - first - 0.2 - 0.1) / len(t) - 0.02)),
    )
    # Independent max-plus identity for the FIFO recurrence.
    for r in rows:
        pitch = (r["length"] + r["gap"]) / (1000 * r["v"]) + r["dead_s"]
        expected = max(t + np.arange(len(t), 0, -1) * pitch) + r["start_delay_s"] + 0.1
        assert abs(r["total_s"] - expected) < 1e-10
    assert all(
        r["total_s"]
        >= first + 0.1 + len(t) * (r["length"] + r["gap"]) / (1000 * r["v"]) - 1e-8
        for r in rows
    )
    return result


if __name__ == "__main__":
    import json

    data = records()
    output = {}
    for scene, N in [("round", 19), ("full", 33)]:
        a = crossings(data[scene])
        assert len(a) == N and len(set(a[:, 0])) == N
        output[scene] = screen(a)
    out = json.dumps(output, indent=2, default=float) + "\n"
    Path(__file__).with_suffix(".json").write_text(out)
    print(out)
