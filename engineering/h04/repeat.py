"""Fresh 33-card sweeps testing the 16 mm receiving shelf."""

from pathlib import Path
import sys, json, numpy as np
from multiprocessing import Pool

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "alternatives/hibrit"))


def run(seed):
    from hibrit import h02, h04

    h02.configure()
    h02.h.felt = lambda: h04.tray(16)
    c, m = h02.h.table(seed=seed, park=True)
    R = c.d.xmat[c.cb].reshape(33, 7, 3, 3)
    z = R[:, :, 2, 2]
    pos = c.d.xpos[c.cb]
    half = np.abs(R) @ np.array([0.0045, 0.044, 0.00015])
    gap = np.minimum(pos - half - [0.22, -0.45, -0.016], [0.92, 0, 0.0] - pos - half)
    return dict(
        seed=seed,
        left=m["left"],
        clear=m["time"],
        down=int(sum(z[:, 3] < 0)),
        tilted=int(sum(np.min(z, axis=1) < 0.98)),
        margin_mm=round(float(gap.min() * 1000), 3),
    )


if __name__ == "__main__":
    with Pool(3, maxtasksperchild=1) as p:
        rows = p.map(run, range(1, 7))
    (Path(__file__).parent / "repeat.json").write_text(
        json.dumps(rows, indent=2) + "\n"
    )
