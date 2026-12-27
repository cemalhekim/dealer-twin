"""Static landing sensitivity. Check target containment and adjacent-card interference."""

from packet import ROOT, read_pose, records
import numpy as np
import json


def trials(r, plan, n=5000):
    frames = int(r.get("t_clear", r["metrics"].get("t0")) * r["fps"])
    corners = np.array(
        [read_pose(c, frames)[[0, 0, 7, 7], [0, 1, 1, 0], :2] for c in r["cards"]]
    )
    rng = np.random.default_rng(42)
    noise = rng.uniform(-1, 1, (9, n, 3))
    result = []
    for delta, angle in [(0, 0), (0.5, 0.5), (1, 1), (2, 2), (3, 3), (5, 5)]:
        hit = np.zeros(n, bool)
        miss = np.zeros(n, bool)
        removed = set()
        for j, key in enumerate(plan["route"][1:-1]):
            x, y, a = plan["poses_mm_deg"][key]
            ids = plan["ids"][key]
            theta = np.deg2rad(a + angle * noise[j, :, 2])
            c, s = np.cos(theta), np.sin(theta)
            mat = np.stack([c, -s, s, c], axis=-1).reshape(n, 2, 2)
            center = [x, y] + noise[j, :, :2] * delta

            def local(poly):
                return np.einsum("nik,njk->nji", mat, poly - center[:, None, :])

            targets = local(corners[ids].reshape(-1, 2))
            miss |= (np.abs(targets) > [70, 85]).any(axis=(1, 2))
            for i, card in enumerate(corners):
                if (
                    i in ids
                    or i in removed
                    or np.linalg.norm(card.mean(axis=0) - [x, y]) > 180
                ):
                    continue
                q = local(card)
                separated = (
                    (q.min(axis=1) > [73, 88]) | (q.max(axis=1) < [-73, -88])
                ).any(axis=1)
                # Additional axes normal to all four card edges.
                for k in range(4):
                    edge = q[:, (k + 1) % 4] - q[:, k]
                    axis = np.stack([-edge[:, 1], edge[:, 0]], axis=-1)
                    radius = np.abs(axis) @ [73, 88]
                    proj = np.einsum("nki,ni->nk", q, axis)
                    separated |= (proj.min(axis=1) > radius) | (
                        proj.max(axis=1) < -radius
                    )
                hit |= ~separated
            removed.update(ids)
        result.append(
            dict(
                mm=delta,
                deg=angle,
                trials=n,
                miss=int(miss.sum()),
                neighbor=int(hit.sum()),
                clear=int((~(hit | miss)).sum()),
            )
        )
    assert result[0]["clear"] == n
    return result


if __name__ == "__main__":
    folder = ROOT / "engineering/h04"
    plans = json.loads((folder / "packet.json").read_text())
    data = records()
    rows = {k: trials(data[s], plans[k]) for s, k in [("round", "C19"), ("full", "C")]}
    print(rows)
    (folder / "tolerance.json").write_text(json.dumps(rows, indent=2) + "\n")
