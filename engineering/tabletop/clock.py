"""ASTRA 04-S tabletop concept. Release clock only, not a robot program."""

import csv, math, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT),
    str(ROOT / "alternatives/hibrit"),
    str(ROOT / "alternatives/birlesik/sim"),
]
import cell as model
from physics.scene import spot_card


def target(s, k):
    if s == 7:
        # 33 mm offset, 30 mm overlap for the original on-felt reveal.
        return (0.0508065 - 0.033 * k, 0.41955, 0.0)
    return spot_card(s, k)


def scan(mass, feed, seal, vent):
    robot = model.robot(mass, base=-0.10)
    home = (*model.PICK, -model.FEED * model.DEG)
    times = {}
    for s in range(8):
        for k in (0, 1):
            goal = target(s, k)
            assert 0.178 <= math.hypot(goal[0], goal[1] + 0.10) <= 0.8
            outward, yaw = model.best(robot, home, goal)
            times[s, k] = (
                max(125, outward),
                max(125, model.leg(robot, (*goal[:2], yaw), home)),
            )
    for mask in model.masks():
        seq = model.order(mask)
        last = arm = start = 0
        iv = []
        for i, key in enumerate(seq):
            if i:
                # The next card is inside the cassette during shuttle retraction.
                flip = model.TURN if key == model.HOLE else 0
                start = max(
                    grip + model.CLEAR,
                    start + model.PUSH + max(feed, model.RETRACT + flip + model.GAP),
                )
            grip = max(arm, start + model.PUSH + model.SETTLE) + 10 + seal
            out, back = times[key]
            release = grip + model.LEAD + out + model.REST + vent
            arm = release + back
            iv.append(release - last)
            last = release
        yield [
            mass,
            feed,
            seal,
            vent,
            "".join(str(s + 1) for s in mask),
            max(iv),
            sum(iv),
            iv[0],
            iv[-1],
        ]


if __name__ == "__main__":
    with Path(__file__).with_name("timing.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            "kg replenish_ms seal_ms vent_ms seats worst_ms opening_ms first_ms hole_ms".split()
        )
        for case in [
            (2.5, 380, 20, 10),
            (2.5, 400, 20, 10),
            (2.5, 450, 20, 10),
            (2.5, 380, 40, 20),
            (3, 380, 20, 10),
            (2, 380, 20, 10),
        ]:
            rows = list(scan(*case))
            assert len(rows) == 127
            writer.writerows(rows)
            print(
                case,
                max(rows, key=lambda r: r[5])[4:6],
                rows[-1][5:],
                sum(r[5] >= 650 for r in rows),
            )
