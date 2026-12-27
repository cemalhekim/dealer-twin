"""python3 -m hibrit.pace N : random hands, motion only."""
import sys, json
import numpy as np
from multiprocessing import Pool
from orbit import pace as op
from . import cell as H
class PPath(H.Path):
    def goto(s, phi, r, tmin=0., psi=0.):
        if tmin > 1: return                                   # clearing is measured in the physics runs
        super().goto(phi, max(r, .38) if r < .4 else r, tmin, psi)
op.Path, op.P = PPath, H.P
if __name__ == '__main__':
    N = int(sys.argv[1])
    with Pool(int(sys.argv[2])) as po: R = po.map(op.job, range(N), chunksize=4)
    f = lambda x: dict(n=len(x), p99=round(float(np.percentile(x, 99))*1e3), max=round(float(np.max(x))*1e3), over=int((np.array(x) >= .65).sum())); c = lambda k: np.concatenate([r[k] for r in R if len(r[k])])
    o = dict(rounds=N, settle=op.SETTLE, deal=f(c('deal')), demand=f(c('demand')), dealer=f(c('dealer')), cards_max=max(r['cards'] for r in R)); print(o); json.dump(o, open('out/pace.json', 'w'))
