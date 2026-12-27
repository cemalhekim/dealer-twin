"""Recheck the 19-card dump using the public replay and compute a conditional swap budget."""

import json
from pathlib import Path
from math import sqrt

ROOT = Path(__file__).resolve().parents[2]


def inside(pose, box):
    # Same oriented box test and contact tolerance as physics/run_scenario.py.
    x, y, z, *q = pose[:7]
    norm = sqrt(sum(v * v for v in q))
    w, a, b, d = (v / norm for v in q)
    axes = [
        (1 - 2 * (b * b + d * d), 2 * (a * b - w * d), 2 * (a * d + w * b)),
        (2 * (a * b + w * d), 1 - 2 * (a * a + d * d), 2 * (b * d - w * a)),
        (2 * (a * d - w * b), 2 * (b * d + w * a), 1 - 2 * (a * a + b * b)),
    ]
    half = (0.0315, 0.044, 0.00015)
    dx, dy, dz = [sum(abs(v) * h for v, h in zip(row, half)) for row in axes]
    bx, by = box["pos"]
    width, length = box["inner"]
    return (
        abs(x - bx) + dx <= width / 2 + 0.00005
        and abs(y - by) + dy <= length / 2 + 0.00005
        and z + dz <= box["top"]
        and z - dz >= box["floor"] - 0.00005
    )


def cleanup():
    raw = (ROOT / "out/exports/ASTRA-Blackjack.html").read_text()
    replay, _ = json.JSONDecoder().raw_decode(raw.split("window.SCENARIO=", 1)[1])
    meta = replay["meta"]
    marks = meta["marks"]
    ids = [meta["tracked"].index(f"c{i:02}") for i in range(1, 20)]
    fps = meta["fps"]
    start = round(marks["cleanup_start"] * fps)
    # The viewer uses frame index t*fps - 1.
    counts = [
        sum(inside(frame["b"][k], meta["bin"]) for k in ids)
        for frame in replay["frames"][start - 1 :]
    ]
    stable = 1 + max(i for i, n in enumerate(counts) if n != 19)
    dump = marks["dump"] - marks["cleanup_start"]
    assert stable <= round(dump * fps) < len(counts)
    assert marks["gate_close"] < marks["dump"]
    return stable / fps, counts[round(4.54 * fps)], dump


def swap_budget(refill_ms):
    """Planning allocations for a staged manual exchange, not operator observations."""
    stop_and_unlock = 2
    exchange = 20
    verify_and_restart = 3
    # Inlet to pocket, using the same index and settling times as the deal clock.
    return (
        stop_and_unlock + exchange + verify_and_restart + (refill_ms + 130 + 10) / 1000
    )


if __name__ == "__main__":
    print("stable containment (s), cards at 4.54 s, dump (s):", cleanup())
    print("Manual change budget (s):", swap_budget(380))
