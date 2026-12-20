"""Generate offline review bundle using the simulation and STEP export."""

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

src = Path(__file__).parent
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
cad = Path("out/cad")
base = Path("out/flip")
rows = list(csv.reader((src / "bom.psv").read_text().splitlines(), delimiter="|"))
assert all(len(row) == 7 for row in rows)
parts = (cad / "parts.json").read_text()
assert not json.loads((cad / "overlap.json").read_text())
assert not {p["id"] for p in json.loads(parts)} - {r[0] for r in rows} - {"REF"}
for name in ("ASTRA.step", "F3.step"):
    shutil.copyfile(cad / name, out / name)
with (out / "BOM.csv").open("w", encoding="utf-8-sig", newline="") as f:
    csv.writer(f, delimiter=";").writerows(rows)
js = subprocess.run(
    ["./node_modules/.bin/esbuild", "--bundle", "--minify", "--format=iife"],
    input=(src / "viewer.js").read_text(),
    capture_output=True,
    check=True,
    cwd="gripper3d",
    text=True,
).stdout
labels = {
    "p35": "Pasif • nominal",
    "draw2": "−40 kPa",
    "p6": "6 ms vakum",
    "pHot": "Sıcak ve ağır",
    "pFast": "Hareket sırasında",
    "pSoft": "Yumuşak yay",
    "pSlow": "Uzun transfer",
    "draw0": "95 ms çıkış",
    "draw1": "95 ms • 6 ms vakum",
    "draw3": "140 ms çıkış",
}
stats = []
traces = []
full = {}
for c, label in labels.items():
    d = json.loads((base / (c + ".json")).read_text())
    full[c] = d
    a = np.load(base / (c + ".npy"))
    flips = d["flips"]
    assert len(flips) == 19 and sorted(f["card"] for f in flips) == list(range(1, 20))

    def passed(f):
        return (
            f["pickup"]
            and f["regrip"]
            and f["jaw50"] > 0
            and abs(f["angle_deg"] - 180) < 1
            and abs(f["feed_mm"] - 12) < 0.2
            and abs(f["back_mm"]) < 0.2
        )

    n = sum(map(passed, flips))
    release = sum(v["face_ok"] and v["mm"] < 3 for v in d["cards"])
    results = sum(r["ok"] for r in d["round"])
    if c == "p35":
        assert n == 19 and release == 19 and results >= 11 and not d["overloads"]
        assert d["linear"]["rms_A"] < 1.32 and d["servo"]["peak_A"] < 0.951
        for f in flips:
            i = round(f["start"] * 4000)
            x = a[i : i + 929 : 4]
            traces.append(
                [
                    f["card"],
                    np.round(
                        np.stack(
                            [
                                x[:, 1] * 1000,
                                x[:, 6] * 180 / np.pi,
                                x[:, 4],
                                x[:, 9],
                                x[:, 12],
                                x[:, 13],
                                x[:, 14],
                                x[:, 17] * 1000,
                                x[:, 16],
                                x[:, 29],
                                x[:, 15] * 1000,
                                x[:, 30] * 1000,
                                *x[:, 31:43].T,
                            ],
                            axis=1,
                        ),
                        5,
                    ).tolist(),
                ]
            )
        with (out / "Eksenler.csv").open("w") as stream:
            stream.write(
                "card,ms,Y_mm,angle_deg,Y_A,servo_A,upper_N,lower_N,pad_N,Z_mm,held_id,vac_equiv_N,upper_mm,lower_mm,card_x_mm,card_y_mm,card_z_mm,r00,r01,r02,r10,r11,r12,r20,r21,r22\n"
            )
            for card, trace in traces:
                for t, r in enumerate(trace):
                    stream.write(",".join(map(str, [card, t] + r)) + "\n")
    stats.append(
        [
            c,
            label,
            n,
            release,
            len(d["overloads"]),
            round(max(a[:, 29]), 2),
            round(d["linear"]["peak_A"], 3),
            round(d["linear"]["rms_A"], 3),
            d["linear"]["limit_ms"],
            round(d["servo"]["rms_A"], 3),
            results,
        ]
    )
with (out / "Deneyler.csv").open("w", encoding="utf-8-sig", newline="") as stream:
    writer = csv.writer(stream, delimiter=";")
    writer.writerow(
        [
            "Kod",
            "Durum",
            "Devir teslim",
            "Yerleşim",
            "Kopma",
            "Vakum eşd. N",
            "Y tepe A",
            "Y RMS A",
            "Y sınırlama ms",
            "Servo RMS A",
            "Senaryo",
        ]
    )
    writer.writerows(stats)
(out / "Sonuclar.json").write_text(json.dumps(full, indent=2, ensure_ascii=False))
table = "".join(
    "<tr>" + "".join(f"<td>{x}</td>" for x in r[1:]) + "</tr>" for r in stats
)
bom = "".join(
    f'<tr><td>{r[0]}</td><td>{r[2]}</td><td><a href="{r[6]}">{r[3]}</a></td><td>{r[4]}</td><td>{r[5]}</td></tr>'
    for r in rows[1:]
)
report = (
    (src / "report.html")
    .read_text()
    .replace("@@COUNT@@", str(len(json.loads(parts))))
    .replace("@@TABLE@@", table)
    .replace("@@BOM@@", bom)
    .replace(
        "@@DATA@@",
        f"const BOM={json.dumps(rows[1:])},PARTS={parts},TRACES={json.dumps(traces)};",
    )
    .replace("@@VIEWER@@", js)
)
(out / "ASTRA.html").write_text(report)
print(stats)
