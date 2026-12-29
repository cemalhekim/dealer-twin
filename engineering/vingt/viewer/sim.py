"""Contact simulation of the cleanup on the viewer's table. Usage: sim.py <dealer-twin checkout> <cards.json> <sim.json>. Same model and motion as simulation/sc_feeder.py."""
import json, os, sys
from pathlib import Path
root, layout, out = sys.argv[1:4]; here = Path(__file__).resolve().parent
os.environ.update(DROW="reveal", DEALER="3"); rows = json.loads(Path(layout).read_text())
sys.argv = ["sc_feeder.py", root, "5", "0"]
src = (here.parent / "simulation/sc_feeder.py").read_text().split("bx, by = sc.BIN")[0]
a = "names = [q[0] for q in sc.shoe_cards()]"; assert src.count(a) == 1
src = src.replace(a, "check = cards; cards = [(x, y, .0003*(k+.5)+.0002*k, w, True) for _, x, y, w, k in LAYOUT]\nassert max(abs(p[0]-q[0])+abs(p[1]-q[1]) for p, q in zip(check, cards)) < .002, 'layout differs from sc_feeder.py'\n" + a).replace("fps=50", "fps=100")
g = dict(LAYOUT=rows, __name__="sim"); exec(src, g)
r, marks, rs, sc, n, S = (g[k] for k in ("r", "marks", "rs", "sc", "n", "S")); order = [q[0] for q in rows]
frames = []
for f in r["frames"]:
    off = len(f["b"]) - n; b = {k: f["b"][i] for i, k in enumerate(rs.TRACKED) if k in ("tool", "pad", "scoop", "roller", "guide", "feeder", "presser", "trapdoor", "liner")}
    b.update({o: f["b"][off + i] for i, o in enumerate(order)}); frames.append(dict(t=f["t"], b={k: [float(x) for x in v] for k, v in b.items()}, c={k: float(v) for k, v in f["c"].items()}))
bx, by = sc.BIN["pos"]; w, l = sc.BIN["inner"]; last = frames[-1]["b"]
inside = sum(abs(last[o][0]-bx) < w/2 and abs(last[o][1]-by) < l/2 and last[o][2] < sc.BIN["top"] for o in order)
caps = [q["t0"] for q in S.captions][-5:]
Path(out).write_text(json.dumps(dict(start=marks["cleanup_start"], marks={k: marks[k] for k in ("arc", "gate_open", "gate_close", "dump")} | {}, captions=caps, inside=inside, clearance=list(g["near"]["min"].values()), frames=frames)))
print("in box", inside, "of", n, "frames", len(frames), "t0", frames[0]["t"], "start", marks["cleanup_start"], "captions", caps, "clearance", [q[0] for q in g["near"]["min"].values()])
