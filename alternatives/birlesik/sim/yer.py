"""Where may the card machine stand? Pocket position scan, both elbows."""
import cell as C, json, sys
from pathlib import Path
from multiprocessing import Pool
def f(a):
    e, x, y = a; C.ELB = e
    try: return dict(elbow=e, x=x, y=y, **C.survey(C.robot(), pick=(x, y)))
    except Exception: return None
if __name__ == "__main__":
    J = [(e, x/1000, y/1000) for e in (-1, 1) for x in range(-600, 601, 50) for y in (46, 80, 100, 150, 200, 250, 280)]
    with Pool(4) as p: R = [r for r in p.map(f, J, chunksize=8) if r]
    (Path(__file__).resolve().parents[1]/"out"/"yer.json").write_text(json.dumps(R))
    for e in (-1, 1):
        print("elbow", e); ys = sorted({r["y"] for r in R}); print("x\\y", ys)
        for x in sorted({r["x"] for r in R}): print(f"{x:6.2f}", *(next((f'{r["worst"]:5d}/{r["deal16"]:5d}' for r in R if (r["elbow"], r["x"], r["y"]) == (e, x, y)), "     -     ") for y in ys))
