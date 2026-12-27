"""Enumerate every nonempty seat mask. Directed pair timings, no random weights."""

import csv
from itertools import combinations
from functools import lru_cache
import numpy as np
from .h02 import ROOT, configure, h

CASES = [
    ("H01", "GX10-B", 1.9, 1.0),
    ("GX10-B", "GX10-B", 2.9, 0.72),
    ("TS2-100", "TS2-100", 2.9, 0.72),
    ("H02", "TS2-80", 2.9, 0.72),
    ("H02-heavy", "TS2-80", 3.9, 0.72),
    ("H02-derated", "TS2-80", 2.9, 0.65),
]


def compare(case):
    name, robot, mass, scale = case
    configure(robot, mass=mass, scale=scale)
    p = h.P()

    def lay(pa, seat):
        s, k = seat
        return (
            pa.lay(
                *h.rnd.slot(p, s, k),
                s != 7 or k == 0,
                p.v_lay,
                theta=None if s != 7 else 0.0,
            )
            + 0.034 / p.v_lay
            + 0.120
        )

    def path(seat):
        pa = h.Path(p, h.rnd.slot(p, *seat)[1] - np.pi / 6, p.seat_r - 0.02)
        pa.wait(0.1)
        return pa

    @lru_cache(None)
    def interval(a, b):
        if a is None:
            return lay(path(b), b) - 0.1
        pa = path(a)
        start = lay(pa, a)
        return lay(pa, b) - start

    for cnt in range(1, 8):
        for seats in combinations(range(7), cnt):
            seq = [(s, k) for k in (0, 1) for s in (*seats, 7)]
            iv = np.array([interval(a, b) for a, b in zip([None] + seq, seq)])
            if seats in [(0, 6), (0, 2, 4, 6), tuple(range(7))]:
                pa = path(seq[0])
                assert np.allclose(
                    iv, np.diff([0.1] + [lay(pa, b) for b in seq]), atol=1e-8, rtol=0
                )
            i = int(iv.argmax())
            yield [
                name,
                "".join(str(s + 1) for s in seats),
                len(iv),
                round(iv.sum() * 1000, 2),
                round(iv[i] * 1000, 2),
                int((iv >= 0.65 - 1e-9).sum()),
                i + 1,
            ]


if __name__ == "__main__":
    with (ROOT / "engineering/review/occupancy.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "case",
                "seats",
                "cards",
                "opening_ms",
                "max_ms",
                "over_or_at_650",
                "worst_card",
            ]
        )
        for case in CASES:
            rows = list(compare(case))
            writer.writerows(rows)
            print(
                case,
                max(rows, key=lambda r: r[4]),
                rows[-1],
                sum(bool(r[5]) for r in rows),
                flush=True,
            )
