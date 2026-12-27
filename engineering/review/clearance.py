"""Audit Hybrid paddle clearance without relying on MuJoCo collision masks.

Run from repository root with numpy and mujoco==4.1.0, one process per version.
    python engineering/review/clearance.py
    python engineering/review/clearance.py --h02 --subdivisions 5 --check

Only the reveal interval is checked. This is a geometric replay of the polar
carrier and tool shapes, not a loaded SCARA simulation or proof of clearances
to the whole robot, hoses, fixtures or real cards. Both route guides are tested
as a conservative envelope even when the diverter hides one. Rolling elements
are rotationally symmetric. The intentional wiping contact after the reveal
is outside this test. All distances in the JSON report are in millimetres.
"""

import argparse
import base64
import json
import sys
from pathlib import Path

import mujoco as mj
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PRIMARY = ROOT / "alternatives/hibrit"


def geometry(new):
    sys.path.insert(0, str(PRIMARY))
    try:
        from hibrit import cell, path

        if new:
            from hibrit import h02

            h02.configure()
        cfg = path.CFG
        dims = path.ROB[cfg["robot"]]
        return (
            cell.build(cell.P(), 1),
            cfg["robot"],
            dims["L1"],
            dims["L2"],
            cfg["base"],
        )
    finally:
        sys.path.pop(0)


def audit(recording, new, subdivisions=1, delay_control=False):
    if subdivisions < 1:
        raise ValueError("subdivisions must be positive")
    rec = json.loads(Path(recording).read_text())
    arm = np.frombuffer(base64.b64decode(rec["arm"]), "<f4").reshape(-1, rec["armw"])
    fps = rec["fps"]
    if delay_control:
        if new:
            raise ValueError("This timing-only control is specific to Hybrid 01")
        # Shift only the carrier after its 300 ms dwell. No changes to the paddle.
        arm = arm.copy()
        pivot = round((rec["t_reveal"] + 0.30) * fps)
        idx = np.arange(pivot, len(arm)) - round(0.25 * fps)
        arm[pivot:, :5] = arm[np.maximum(pivot - 1, idx), :5]
    t = np.arange(len(arm)) / fps - rec["t_reveal"]
    if t[0] > -0.05 or t[-1] < 0.90 or rec["t_clear"] - rec["t_reveal"] < 0.90:
        raise ValueError("Expected complete reveal before sweep")
    sel = (t >= -0.05 - 1 / fps) & (t <= 0.90 + 1 / fps)
    rows = arm[sel, :6].astype(float)
    if not np.isfinite(rows).all() or np.max(rows[:, 5]) < 3.0:
        raise ValueError("Expected valid reveal motion through ~180 degrees")
    rows[:, :3] = np.unwrap(rows[:, :3], axis=0)
    model, robot, a, b, (bx, by) = geometry(new)
    data = mj.MjData(model)
    paddle = model.geom("paddle").id
    tool = np.flatnonzero(
        model.body_rootid[model.geom_bodyid] == model.body("rotor").id
    ).tolist()
    if not tool:
        raise ValueError("No tool shapes")
    dofs = [
        model.joint(k).qposadr[0] for k in ("phi", "r", "psi", "z3", "blade", "paddle")
    ]
    samples = []
    for i in range((len(rows) - 1) * subdivisions):
        j, rem = divmod(i, subdivisions)
        time = t[sel][0] + i / (fps * subdivisions)
        if time < -0.05 - 1e-8 or time > 0.90 + 1e-8:
            continue
        q1, q2, yaw, z3, blade, angle = rows[j] + rem / subdivisions * (
            rows[j + 1] - rows[j]
        )
        x = bx + a * np.cos(q1) + b * np.cos(q1 + q2)
        y = by + a * np.sin(q1) + b * np.sin(q1 + q2)
        phi = np.arctan2(x, y)
        data.qpos[dofs] = phi, np.hypot(x, y), yaw - phi, z3, blade, angle
        mj.mj_forward(model, data)
        assert np.allclose(data.body("head").xpos[:2], [x, y], atol=1e-7)
        gap, gid = min(
            (mj.mj_geomDistance(model, data, paddle, g, 1.0, None) * 1000, g)
            for g in tool
        )
        samples.append((gap, round(time * 1000, 3), gid, np.degrees(angle)))
    gap, when, gid, angle = min(samples)
    overlaps = [ms for d, ms, _, _ in samples if d < 0]
    return {
        "robot": robot,
        "delay_control": delay_control,
        "arm_mm": [a * 1000, b * 1000],
        "base_y_mm": by * 1000,
        "fps": fps,
        "subdivisions": subdivisions,
        "shapes": len(tool),
        "samples": len(samples),
        "min_gap_mm": round(gap, 4),
        "min_gap_to_495_ms": round(
            min(d for d, ms, _, _ in samples if 0 <= ms <= 495), 4
        ),
        "min_at_ms": when,
        "paddle_deg": round(float(angle), 3),
        "geom": gid,
        "body": model.body(model.geom_bodyid[gid]).name,
        "mask_allows_contact": bool(
            (model.geom_contype[gid] & model.geom_conaffinity[paddle])
            or (model.geom_contype[paddle] & model.geom_conaffinity[gid])
        ),
        "overlaps": len(overlaps),
        "first_last_ms": [overlaps[0], overlaps[-1]] if overlaps else [],
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("recording", nargs="?", type=Path)
    cli.add_argument(
        "--h02", action="store_true", help="Use updated robot configuration and replay"
    )
    cli.add_argument(
        "--subdivisions", type=int, default=1, help="Linear intervals per input frame"
    )
    cli.add_argument(
        "--check", action="store_true", help="Exit nonzero on any touch or overlap"
    )
    cli.add_argument(
        "--delay-control",
        action="store_true",
        help="Delay only Hybrid 01 carrier by 250 ms, kinematic check only",
    )
    args = cli.parse_args()
    default = (
        ROOT / "out/h02/rec_round.json" if args.h02 else PRIMARY / "out/rec_round.json"
    )
    result = audit(
        args.recording or default, args.h02, args.subdivisions, args.delay_control
    )
    print(json.dumps(result, indent=2))
    if args.check and result["min_gap_mm"] <= 0:
        raise SystemExit(1)
