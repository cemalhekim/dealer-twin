"""Clearing the felt with any number of cards. Cards start at rest at their dealt places."""
import math, sys, json
import numpy as np, mujoco
from multiprocessing import Pool
from .params import P, DEG
from .motion import Path
from .cell import Cell
from .round import slot


def sweep(per_hand=2, dealer=3, passes=1, T1=1.5, T2=2.4, kw=None, seed=0, T=None, rec=None):
    p = P().with_(**(kw or {}))
    g = np.random.default_rng(seed)
    pl = [(s, k) for k in range(per_hand) for s in range(7)] + [(7, k) for k in range(dealer)]
    pa = Path(p, -60 * DEG, p.park_r); pa.wait(.15)
    t0 = pa.t
    bl = []
    end = (p.slot_deg + 2) * DEG
    if passes == 2:
        pa.goto(4.5 * DEG, p.park_r); bl.append((pa.t - .1, -.010)); pa.wait(.03)
        pa.goto(end, p.park_r, tmin=T1); pa.wait(.10); bl.append((pa.t - .02, .035)); pa.wait(.05)
    t2 = pa.t
    pa.goto(-92 * DEG, p.park_r); bl.append((pa.t - .1, -.010)); pa.wait(.03)
    pa.goto(end, p.park_r, tmin=T or T2); pa.wait(.25)
    c = Cell(p, len(pl), seed=seed)
    for t, z in bl: c.at(t, lambda z=z: c.d.ctrl.__setitem__(c.act['blade'], z))
    c.init(pa.array())
    lay = {}
    for i, (s, k) in enumerate(pl):
        r, f = slot(p, s, k)
        if s == 7:
            x = [p.dealer_s[0], -p.dealer_s[1], p.dealer_s[1], p.dealer_s[1] - .022, p.dealer_s[1] - .044][k]; xy = np.array([x, p.dealer_r]); th = 0.
            z = p.card_t * (.5 + max(0, k - 2)) + 2e-5
        else: xy = r * np.array([math.sin(f), math.cos(f)]); th = f; z = p.card_t * (.5 + k) + 2e-5
        xy = xy + g.normal(0, .001, 2); th += g.normal(0, .01)
        l = p.card_w / p.n_seg; ex = np.array([math.cos(th), -math.sin(th)])
        q = c.cq[i]; c.d.qpos[q:q + 2] = xy - ex * (p.card_w - l) / 2; c.d.qpos[q + 2] = z * 1.02
        c.d.qpos[q + 3:q + 7] = [math.cos(-th / 2), 0, 0, math.sin(-th / 2)]
        c.d.tree_awake[c.m.body_treeid[c.cb[i, 0]]] = 1
    mujoco.mj_forward(c.m, c.d)
    tl = []
    c.run(pa.t, rec=rec, hook=lambda c, t: tl.append((t, int((c.d.xpos[c.cb][:, :, 2].max(1) > -.005).sum()))))
    left = tl[-1][1]
    done = next((t for t, n in tl if n == 0), None)
    return dict(n=len(pl), passes=passes, left=left, time=(done - t0) if done else None, t2=t2, c=c if rec else None)


def job(a): r = sweep(**a); r.pop('c'); return a, r


if __name__ == '__main__':
    J = [dict(per_hand=2, dealer=2, passes=1), dict(per_hand=3, dealer=3, passes=1), dict(per_hand=3, dealer=3, passes=2), dict(per_hand=4, dealer=5, passes=2),
         dict(per_hand=4, dealer=5, passes=2, seed=1, kw=dict(mu_cc=.45, mu_felt=.35)), dict(per_hand=5, dealer=5, passes=2), dict(per_hand=2, dealer=3, passes=1, seed=2), dict(per_hand=3, dealer=4, passes=2, seed=3, kw=dict(mu_cc=.2,mu_felt=.7))]
    out = []
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as po:
        for a, r in po.imap(job, J, chunksize=1): print(a, r, flush=True); out.append((a, r)); json.dump(out, open('out/sweep.json', 'w'))
