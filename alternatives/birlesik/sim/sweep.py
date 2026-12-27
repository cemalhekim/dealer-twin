"""Clearing with the half ring into a 16 mm deep tray that leaves room for the stacker (Hibrit 03 tray, Hibrit 04 depth).
python sweep.py round | full | full SEED   run from the repository root with PYTHONPATH=alternatives/hibrit"""
import sys, os, json, functools, tempfile
from pathlib import Path
import numpy as np
from hibrit import h02, h03
H = h02.h; ROOT = h02.ROOT; OUT = ROOT / "out/birlesik"; DEPTH = 0.016

def tray():
    x = h03.receiving(); a = "0.57000 -0.22500 -0.21500"
    assert a in x
    return x.replace(a, f"0.57000 -0.22500 {-DEPTH - .005:.6f}")

def setup():
    h02.configure(); H.felt = tray

def faces(c):
    c_ = c.d; nz = np.array([c_.xmat[b[3], 8] for b in c.cb]); z = c_.xpos[c.cb][:, :, 2]
    ax = np.array([c_.xmat[b[3]].reshape(3, 3)[:, 1] for b in c.cb]); ang = np.degrees(np.arctan2(ax[:, 1], ax[:, 0])) % 180
    return dict(face_down=int((nz < 0).sum()), tilted=int((abs(nz) < .98).sum()), top_mm=float(z.max()*1e3), angle=np.round(ang, 1).tolist())

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); setup(); w = sys.argv[1]
    if w in ("round", "full") and len(sys.argv) == 2:
        os.chdir(OUT); Path("out").mkdir(exist_ok=True); sys.argv = ["x", w]; H.table = functools.partial(H.table, park=True)
        import runpy; runpy.run_module("hibrit.export", run_name="__main__"); os.replace(f"out/rec_{w}.json", f"rec_{w}.json")
    else:
        s = int(sys.argv[2]); c, m = H.table(seed=s, park=True); m = {k: v for k, v in m.items() if k != "c"} | faces(c); m["seed"] = s
        (OUT / f"full_{s}.json").write_text(json.dumps(m, default=float)); print({k: v for k, v in m.items() if k != "angle"})
