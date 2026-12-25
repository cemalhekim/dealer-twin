"""Reproduce the acceleration sensitivity study and per-card interval table."""
import csv
from pathlib import Path
import numpy as np
from .integrated import compose, NOMINAL


def main():
    cases = {}
    for factor in (.5, 1, 1.5, np.inf):
        meta = compose(np.array(NOMINAL) * factor)["meta"]
        tm = meta["timing"]
        ms = [round(1000*t) for t in tm["deal_cycles"]]
        cases[str(factor)] = ms
        print(factor, sum(ms[:16]), max(ms), sum(t < 650 for t in ms))
    with Path("engineering/deal-sweep.csv").open("w", newline="") as out:
        w = csv.writer(out, lineterminator="\n")
        w.writerow(["card", "interval", *["accel_" + key + "_ms" for key in cases]])
        for i, row in enumerate(zip(*cases.values()), 1):
            interval = "ready" if i == 1 else "release" if i <= 16 else "request"
            w.writerow([i, interval, *row])
        w.writerow(["1-16", "ready", *(sum(x[:16]) for x in cases.values())])
        w.writerow(["1-16", "cold", *(sum(x[:16])+round(tm["prep"]*1000) for x in cases.values())])


if __name__ == "__main__":
    main()
