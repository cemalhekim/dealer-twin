"""Per-card intervals of both cells and their sensitivity to slower hardware."""

import csv
from pathlib import Path

import numpy as np

from .integrated import LAYOUTS, NOMINAL, compose


def main():
    cases = {}
    for layout in LAYOUTS:
        for f in (1, 0.8, 0.7, 0.6, 0.5, 0.4):
            cases[f"{layout}_accel_{f}_ms"] = compose(np.array(NOMINAL) * f, layout=layout)
        for seal, vent in ((3, 2), (4, 2), (5, 3)):
            cases[f"{layout}_seal{seal * 10}_vent{vent * 10}_ms"] = compose(
                seal_ticks=seal, release_ticks=vent, layout=layout
            )
    ms = {k: [round(1000 * t) for t in d["meta"]["timing"]["deal_cycles"]] for k, d in cases.items()}
    prep = {k: round(1000 * d["meta"]["timing"]["prep"]) for k, d in cases.items()}
    for k, v in ms.items():
        print(f"{k:28s} en yavaş {max(v)}  16 kart {sum(v[:16]) + prep[k]}  {sum(t < 650 for t in v)}/19")
    with Path("engineering/deal-sweep.csv").open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["card", "interval", *ms])
        for i, row in enumerate(zip(*ms.values()), 1):
            w.writerow([i, "command" if i == 1 else "release" if i <= 16 else "request", *row])
        w.writerow(["1-16", "loaded", *(sum(v[:16]) for v in ms.values())])
        w.writerow(["1-16", "with_first_load", *(sum(v[:16]) + prep[k] for k, v in ms.items())])


if __name__ == "__main__":
    main()
