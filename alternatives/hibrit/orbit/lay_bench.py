"""One card laid on the fly. Used for tuning and for the robustness matrix."""
import math, itertools, sys
import numpy as np
from multiprocessing import Pool
from .params import P
from .motion import Path
from .cell import Cell


def lay_once(kw=None, up=True, rc=0.64, v=None, j_err=1.0, enc_noise=0.0, seed=0):
    p = P().with_(**(kw or {}))
    v = v or (p.v_lay if rc > 0.5 else p.v_lay_dealer)
    try:
        c = Cell(p, 1, j_err=j_err, enc_noise=enc_noise, seed=seed)
        sg = 1 if up else -1
        pa = Path(p, -sg * .55, rc - .01); pa.wait(.04); tz = pa.lay(rc, 0., up, v)
        pa.goto(sg * .55, rc - .01); pa.until(tz + .35)
        c.init(pa.array()); c.at(.01, c.prime, 0); c.feed(0, tz, v, up)
        tr = []
        c.run(pa.t, hook=lambda c, t: tr.append((t, *c.d.xpos[c.cb[0]].ravel())))
        x, R = c.card_pose(0)
        tr = np.array(tr)
        far = np.abs(tr[:, 1:] - c.d.xpos[c.cb[0]].ravel()).max(1) > 1e-3
        rest = tr[far][-1, 0] - tz
        yaw = math.degrees(math.atan2(R[1, 0], R[0, 0]) if up else math.atan2(R[1, 0], -R[0, 0]))
        side = R[2, 2] * (1 if up else -1)
        tau = max(abs(l[1]) for l in c.log)
        return dict(dt=x[0] * 1e3, dr=(x[1] - rc) * 1e3, yaw=yaw, side=side, rest=rest * 1e3, tau=tau, ok=bool(side > .99 and abs(x[0]) < .006 and abs(x[1] - rc) < .004 and abs(yaw) < 3))
    except Exception as e:
        return dict(dt=999, dr=999, yaw=999, side=0, rest=999, tau=0, ok=False, err=repr(e)[:80])


CASES = [(True, .64), (True, .40), (False, .40)]


def _job(a): return a, lay_once(a[0], *a[1])


def grid(designs, envs, n=4):
    jobs = [({**d, **e}, c) for d in designs for e in envs for c in CASES]
    with Pool(n) as po: res = po.map(_job, jobs, chunksize=2)
    k = len(envs) * len(CASES)
    return [res[i * k:(i + 1) * k] for i in range(len(designs))]


if __name__ == '__main__':
    envs = [dict(card_E=E, mu_guide=g) for E in (1.5e9, 3e9, 4.5e9, 6.6e9) for g in (.12, .2, .3)]
    designs = [dict(preload=a, gap=g, R_bend=r) for a in (4, 6, 9) for g in (.0012, .0016) for r in (.042, .045)]
    for d, r in zip(designs, grid(designs, envs)):
        e = np.array([[abs(x['dt']), abs(x['dr']), abs(x['yaw']), x['rest']] for _, x in r])
        print(d, 'ok', sum(x['ok'] for _, x in r), '/', len(r), 'median', np.median(e, 0).round(2), 'max', e.max(0).round(1), flush=True)
