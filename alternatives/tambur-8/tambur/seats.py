"""Opening deal in real contact physics for one to six players. The drum is always topped up after the dealer's first card."""
import json, sys
import numpy as np
from multiprocessing import Pool
from .params import P, DEG
from .plan import Plan
from .round import prepare, execute, analyse, START

SEATS = {1: (0,), 2: (1, 6), 3: (0, 3, 6), 4: (0, 2, 4, 6), 5: (0, 1, 3, 5, 6), 6: (0, 1, 2, 4, 5, 6)}


def deal(n, p=P()):
    pl = Plan(p, START, yaw=-210 * DEG); pa = pl.path; pl.cas_i, pl.shoe_i = pl.take(), pl.take(); pa.wait(.4); t0 = pa.t
    for lap in range(2):
        for j, s in enumerate((*SEATS[n], 7)): (pl.after_pick if lap and not j else pl.place)(s, lap)
        if not lap: pl.pick()
    pa.goto(*START); pa.wait(.2); L = pl.lays; hole = L[-1]['i']; c = prepare(p, pl, pl.next_card)
    for a, put in ((pl.start[0], c.on_pad), (pl.start[1], c.in_nest)):
        for k, i in enumerate(a):
            if i is not None and (i == hole or i == 15): put(i, k, i != hole)      # the feeder knows the number of players and turns the right card
    execute(c, pl); tr = []
    c.run(pa.t, hook=lambda c, t: tr.append((t, c.d.xpos[c.cb].copy(), c.d.xmat[c.cb[:, 3], 8].copy())))
    analyse(c, pl, *[np.array([a[i] for a in tr]) for i in range(3)], pa.t); r = [l['rest'] for l in L]
    return n, dict(cards=len(L), worst=max([r[0] - t0, *np.diff(r)]), total=r[-1] - t0, err=max(float(np.hypot(l['err_t'], l['err_r'])) for l in L), faces=bool(all(l['nz'] > .99 if l['up'] else l['nz'] < -.99 for l in L)))


if __name__ == '__main__':
    with Pool(int(sys.argv[1])) as po: out = po.map(deal, SEATS, chunksize=1)
    for r in out: print(*r)
    json.dump(out, open('out/seats.json', 'w'), indent=1)
