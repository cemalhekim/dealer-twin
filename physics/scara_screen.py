"""Screen SCARA kinematics against the integrated wrist trace. No torque model."""

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
# L1, L2, +/-J1, +/-J2, stroke, +/-J4, J1/s, J2/s, Z mm/s, J4/s.
# Zero speeds are undisclosed. Sources and mounting assumptions in engineering/scara.md.
MODELS = {
    "Epson GX10-C854S": (450, 400, 152, 152.5, 420, 360, 0, 0, 2350, 2400),
    "Epson GX20-C854S": (450, 400, 152, 152.5, 420, 360, 0, 0, 2350, 1700),
    "MELFA RH-12FRH8535": (525, 325, 170, 153, 350, 360, 280, 450, 2800, 2400),
    "MELFA RH-20FRH8535": (525, 325, 170, 153, 350, 360, 280, 450, 2400, 1700),
    "MELFA RH-20FRH10035": (525, 475, 170, 153, 350, 360, 280, 450, 2400, 1700),
    "DENSO HM-40854": (350, 500, 165, 147, 400, 360, 0, 0, 2760, 2220),
    "DENSO HM-40A04": (500, 500, 165, 147, 400, 360, 0, 0, 2760, 2220),
    "Staubli TS2-80": (380, 420, 180, 155, 400, 500, 550, 700, 2100, 2500),
    "Staubli TS2-100": (580, 420, 180, 160, 400, 500, 550, 700, 2100, 2500),
    "FANUC SR-20iA": (550, 550, 145, 145, 450, 720, 440, 500, 2800, 1700),
    "Inovance IR-S20-100Z42S-INT": (550, 450, 132, 152, 420, 360, 0, 0, 1010, 705),
    "Inovance IR-GS20-100Z42S-INT": (550, 450, 132, 152, 420, 360, 0, 0, 1010, 705),
    "Inovance IR-S35-100Z42S-INT": (550, 450, 139, 151, 420, 360, 0, 0, 2100, 705),
    "FANUC SR-12iA": (450, 450, 145, 145, 300, 720, 440, 510, 2800, 2500),
    "ABB IRB 930-12/0.85": (360, 490, 145, 145, 300, 400, 410, 534, 2240, 1702),
    "ABB IRB 930-12/1.05": (560, 490, 145, 145, 450, 400, 402, 524, 2240, 1702),
    "OMRON i4-850H": (475, 375, 152, 140, 410, 360, 450, 720, 1583, 2400),
    "Shibaura THE1000": (550, 450, 132, 152, 420, 360, 300, 540, 2200, 1100),
    "Yamaha YK900XG": (500, 400, 130, 150, 400, 360, 0, 0, 1700, 920),
    "IAI IXA-4NSN10040": (400, 600, 137, 142, 400, 360, 230, 380, 2800, 1300),
}


def screen(p, marks, fps, base=-145):
    x, y, z = p[:, :3].T * 1000
    y = y - base
    radius = np.hypot(x, y)
    yaw = np.degrees(np.unwrap(2 * np.arctan2(p[:, 6], p[:, 3])))
    legs = marks["legs"]
    initial = legs[:31]
    assert [i[3] for i in initial] == ["out", "back"] * 15 + ["out"]
    for name, (a, b, j1, j2, stroke, j4, s1, s2, sz, s4) in MODELS.items():
        inner = abs(a + b * np.exp(1j * np.radians(j2)))
        gap = min(radius.min() - inner, a + b - radius.max())
        row = {
            "model": name,
            "base_y_mm": base,
            "radial_margin_mm": gap,
            "stroke_margin_mm": stroke - np.ptp(z),
        }
        if gap < 0:
            yield row
            continue
        for sign in (1, -1):
            elbow = sign * np.arccos((radius**2 - a * a - b * b) / (2 * a * b))
            shoulder = np.unwrap(
                np.arctan2(y, x) - np.angle(a + b * np.exp(1j * elbow))
            )
            shoulder -= 2 * np.pi * round((shoulder[0] - np.pi / 2) / (2 * np.pi))
            q1, q2 = np.degrees([shoulder, elbow])
            q4 = yaw - q1 - q2
            q = np.c_[q1, q2, z, q4]
            v = np.abs(np.diff(q, axis=0)) * fps
            deal = v[: legs[-1][1] - 1].max(axis=0)
            full = v.max(axis=0)
            data = dict(
                row,
                elbow_sign=sign,
                j1_margin_deg=j1 - max(abs(q1 - 90)),
                j2_margin_deg=j2 - max(abs(q2)),
                j4_half_span_deg=np.ptp(q4) / 2,
                centered_j4_margin_deg=j4 - np.ptp(q4) / 2,
            )
            for label, values in [("deal", deal), ("full", full)]:
                data.update({f"{label}_j{i + 1}_peak": n for i, n in enumerate(values)})
            if s1 and s2:
                limits = np.array([s1, s2, sz, s4])
                # Uniform stretch of a window is only a speed sensitivity test.
                cut = round(marks["cleanup_start"] * fps) - 1
                window = round(0.30 * fps)
                data["entry_scale"] = max(1.0, np.max(v[cut : cut + window] / limits))
                data["remaining_speed_ratio"] = np.max(v[cut + window :] / limits)
                data["deal_speed_ratio"] = np.max(deal / limits)
                bounds, stretch = [], []
                for start, end, _, _ in initial:
                    # Frame start-1 is the last pose before the motion.
                    bounds.append(max(abs(q[end - 1] - q[start - 1]) / limits) * 1000)
                    stretch.append(
                        np.max(v[start - 1 : end - 1] / limits)
                        * (end - start)
                        * 1000
                        / fps
                    )
                for key, times in [
                    ("endpoint", bounds),
                    ("trace", stretch),
                    ("cap90", [max(230, t / 0.9) for t in stretch]),
                ]:
                    intervals = [400 + times[0]] + [
                        150 + sum(times[i : i + 2]) for i in range(1, 31, 2)
                    ]
                    data[key + "_worst_ms"] = max(intervals)
                    data[key + "_over650"] = sum(t > 650 for t in intervals)
                    data[key + "_16_ms"] = sum(intervals)
            yield data


def main():
    replay = json.loads((ROOT / "out/cad/integrated.json").read_text())
    m = replay["meta"]
    idx = m["tracked"].index("tool")
    p = np.array([f["b"][idx] for f in replay["frames"]])
    rows = [r for base in (-145, -95) for r in screen(p, m["marks"], m["fps"], base)]
    with (ROOT / "engineering/scara.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=list(rows[0] | max(rows, key=len)), lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()}
            )


if __name__ == "__main__":
    main()
