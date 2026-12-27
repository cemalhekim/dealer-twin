"""Pocket position and feed direction near the centre."""
import cell as C, json
from pathlib import Path
from multiprocessing import Pool
def f(a):
    x, y, b = a; return dict(x=x, y=y, feed=b, **C.survey(C.robot(), pick=(x, y), feed=b))
if __name__ == "__main__":
    J = [(x/1000, y/1000, b) for x in (-60, -30, 0, 20, 50, 80, 110) for y in (230, 250, 265) for b in (0, 20, 30, 38, 45, 60, 90)]
    with Pool(4) as p: R = p.map(f, J, chunksize=6)
    (Path(__file__).resolve().parents[1]/"out"/"yer2.json").write_text(json.dumps(R))
    for r in sorted(R, key=lambda r: r["worst"])[:12]: print(r)
    for r in R:
        if r["feed"] == 38 and r["y"] == .25: print(r)
