import sys, json
from pathlib import Path
import cell as C
R = {}
p = C.robot()
print("kütle")
for m in (1.4, 1.6, 1.9, 2.9):
    for s in (1., .72, .65, .6, .5): r = C.survey(C.robot(m, s)); R.setdefault("kutle", []).append(dict(m=m, scale=s, **r)); print(m, s, r)
print("makine")
for T in (0, 100, 200, 260, 300, 350, 400, 450, 500, 550, 600): r = C.survey(p, machine=T); R.setdefault("makine", []).append(dict(T=T, **r)); print(T, r)
for t in (160, 200, 240, 300): r = C.survey(p, turn=t); R.setdefault("cevirme", []).append(dict(turn=t, **r)); print("çevirme", t, r)
for sl, v in ((30, 10), (40, 20), (50, 30)): r = C.survey(p, seal=sl, vent=v); R.setdefault("vakum", []).append(dict(seal=sl, vent=v, **r)); print("vakum", sl, v, r)
o = Path(__file__).resolve().parents[1]/"out"; o.mkdir(exist_ok=True); (o/"tarama.json").write_text(json.dumps(R, indent=1))
