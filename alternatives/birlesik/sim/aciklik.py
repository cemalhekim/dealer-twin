"""Least distance between the moving tool and everything that stands on the table, all frames of the round (sampled points, no tolerance)."""
import sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cell as C
from cell import R, DEG
ROOT = Path(__file__).resolve().parents[3]; D = np.load(ROOT/"out/birlesik/check.npz"); a, t = D["arm"], D["t"]; p = C.robot(); al = C.FEED*DEG
u = np.array([np.sin(al), np.cos(al)]); n = np.array([u[1], -u[0]]); P = np.array(C.PICK)
OB = {"kasa": (.046, .229, .038, 0, .074), "yuva duvarı": (-.049, .046, .036, 0, .0385), "kart makinesi": (.229, .60, .075, 0, .200)}         # s from, to (behind the pocket), half width, z
g = np.linspace(-105, 105, 85)*DEG; ring = np.concatenate([np.c_[-q*np.cos(g), q*np.sin(g)] for q in (.1865, .1895)]); th = np.linspace(0, 6.283, 24)
disc = lambda r: np.concatenate([np.c_[np.cos(th), np.sin(th)]*r*k for k in (.5, 1)])
TOOL = {"halka": (ring, 4, .0, .040), "halka çatısı": (np.concatenate([np.c_[-q*np.cos(g[17:68]), q*np.sin(g[17:68])] for q in (.10, .14, .18)]), 4, .038, .040), "vantuz": (disc(.0125), 7, .0, .06), "gövde": (disc(.060), None, .10, .17)}
x, y = R.fk(p, a[:, 0], a[:, 1]); res = {}
for nm, (pt, col, z0, z1) in TOOL.items():
    h = a[:, 3] + (a[:, col] if col else 0); c, s = np.cos(a[:, 2]), np.sin(a[:, 2])
    X = x[:, None] + pt[:, 0]*c[:, None] + pt[:, 1]*s[:, None]; Y = y[:, None] - pt[:, 0]*s[:, None] + pt[:, 1]*c[:, None]
    q = np.stack([X, Y], -1) - P; S, W = -(q @ u), q @ n
    for o, (s0, s1, w, b0, b1) in OB.items():
        d = np.sqrt(np.maximum(0, np.maximum(s0-S, S-s1))**2 + np.maximum(0, abs(W)-w)**2 + np.maximum(0, np.maximum((h+z0)[:, None]-b1, b0-(h+z1)[:, None]))**2).min(1)
        res[f"{nm} / {o}"] = (float(round(d.min()*1e3, 1)), float(round(t[d.argmin()]/1e3, 2)))
    d = np.hypot(X, Y+.13).min(1) - .10; zt = np.maximum(0, h+z0-.28); d = np.hypot(np.maximum(0, d), zt); res[f"{nm} / robot gövdesi"] = (float(round(d.min()*1e3, 1)), float(round(t[d.argmin()]/1e3, 2)))
# carried cards against the front lip of the pocket and the felt
low = 9
for i in range(19):
    for f in np.nonzero((t > D["touch"][i]) & (t < D["rel"][i]))[0]:
        q = np.array([x[f], y[f]]) - P; z = a[f, 3] + a[f, 7]; e = np.hypot(*(np.maximum(0, abs(q) - .10)))
        if np.hypot(*q) < .10 and z > .0365: low = min(low, 9 if abs(q @ u) < .002 and abs(q @ n) < .002 else z - .0385)
res["taşınan kart / yuva duvarı"] = (float(round(low*1e3, 1)), None)
del res["vantuz / yuva duvarı"]          # the tip enters the open pocket
for k, v in res.items(): print(k, v)
print("en uzak erişim mm", round(np.hypot(x, y+.13).max()*1e3, 1), "en yakın", round(np.hypot(x, y+.13).min()*1e3, 1), "J4 aralığı °", round(np.degrees(np.ptp(-a[:, 2]-a[:, 0]-a[:, 1]))))
json.dump(res, open(ROOT/"alternatives/birlesik/out/aciklik.json", "w"), ensure_ascii=False, indent=1)
