"""Re-run H02 contact cases and random motion scenarios independently."""

import json
from multiprocessing import Pool
import numpy as np
from .h02 import ROOT, configure, h, hp

CASES = [
    ("Nominal", {}, {}),
    ("High stiffness", dict(card_E=6.6e9), {}),
    ("Lip gap 0.15 mm", dict(blade_gap=0.00015), {}),
    ("Low roller friction", dict(mu_roller=0.55), {}),
    ("Slippery felt", dict(mu_felt=0.3), {}),
    ("Load +1 kg", {}, dict(mass=3.9)),
    ("65 percent torque proxy", {}, dict(scale=0.65)),
    ("Line acceleration 10 m/s2", {}, dict(stop=10.0)),
]


def stress(case):
    name, params, config = case
    opt = dict(config)
    hp.STOP = opt.pop("stop", 20.0)
    configure(**opt)
    _, pl, m, _ = h.rnd.run(h.P(**params), verbose=False)
    worst = max([m["first"], *m["gaps_rest"], *m["demand"]])
    ok = (
        worst < 0.650
        and m["clear"] is not None
        and m["clear"] < 5
        and not m["left"]
        and max(m["err"]) < 10
        and pl["faces_ok"]
        and not m["hole_seen"]
        and not m["touched"]
    )
    return dict(
        case=name,
        worst_ms=round(worst * 1000),
        opening=m["deal16"],
        clear=m["clear"],
        left=m["left"],
        error_mm=round(max(m["err"]), 2),
        visible=m["hole_seen"],
        touched=m["touched"],
        faces=bool(pl["faces_ok"]),
        passed=bool(ok),
    )


def random_hand(seed):
    from .pace import op

    configure()
    hp.STOP = 20.0
    return op.job(seed)


if __name__ == "__main__":
    dest = ROOT / "engineering/review/h02-stress.json"
    with Pool(3) as pool:
        out = {"contact": []}
        for v in pool.imap(stress, CASES):
            out["contact"].append(v)
            print(v, flush=True)
            dest.write_text(json.dumps(out, indent=2, default=float) + "\n")
        rows = pool.map(random_hand, range(300), chunksize=4)
        for k in ("deal", "demand", "dealer"):
            times = np.array([t for row in rows for t in row[k]]) * 1000
            out[k] = dict(
                count=len(times),
                max=round(times.max(), 2),
                p99=round(np.percentile(times, 99), 2),
                over=int((times >= 650 - 1e-6).sum()),
            )
        dest.write_text(json.dumps(out, indent=2, default=float) + "\n")
