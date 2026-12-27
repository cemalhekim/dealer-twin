"""Kinematic Monte Carlo of whole rounds: any occupancy, basic strategy, splits. Settling time comes from the physics runs."""
import math, json, sys
import numpy as np
from multiprocessing import Pool
from .params import P, DEG
from .motion import Path
from .round import slot

SETTLE = 0.12          # nip release to card at rest; the slowest seen in the nominal physics run is 117 ms
SPLIT = 0.67


def val(h):
    s = sum(h); a = h.count(11)
    while s > 21 and a: s -= 10; a -= 1
    return s, a > 0


def basic(h, up, can_split, can_dbl):
    s, soft = val(h)
    if can_split and len(h) == 2 and h[0] == h[1]:
        c = h[0]
        if c in (11, 8) or (c in (2, 3, 7) and up <= 7) or (c == 6 and up <= 6) or (c == 9 and up not in (7, 10, 11)): return 'P'
    if can_dbl and len(h) == 2:
        if not soft and ((s == 11 and up < 11) or (s == 10 and up < 10) or (s == 9 and 3 <= up <= 6)): return 'D'
        if soft and 13 <= s <= 18 and 5 <= up <= 6: return 'D'
    if soft: return 'S' if s >= 19 or (s == 18 and up < 9) else 'H'
    if s >= 17 or (13 <= s and up <= 6) or (s == 12 and 4 <= up <= 6): return 'S'
    return 'H'


def game(g):
    n = int(g.choice([1, 2, 3, 4, 5, 6, 7], p=[.03, .04, .06, .09, .13, .2, .45]))
    seats = sorted(g.choice(7, n, replace=False).tolist())
    p = P(); shoe = g.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11], 120).tolist(); pop = shoe.pop
    pa = Path(p, slot(p, seats[0], 0)[1] - 30 * DEG, p.seat_r - .02)
    pa.wait(.1); t0 = pa.t
    rest = []
    def lay(seat, k, up=True, dphi=0.0, tmin=0.0):
        r, f = slot(p, seat, min(k, 6)); v = p.v_lay if seat < 7 else p.v_lay_dealer
        tz = pa.lay(r, f + dphi, up, v, tmin=tmin, theta=None if seat < 7 else 0.0)
        rest.append(tz + .034 / v + SETTLE); return rest[-1]
    hand = {s: [] for s in seats}; D = []
    for lap in range(2):
        prev = None
        for s in seats:
            gap = 23 * DEG * p.seat_r if prev is not None and s == prev + 1 else 0
            lay(s, lap, tmin=max(0, gap - .046) / p.v_lay if gap else 0); hand[s].append(pop()); prev = s
        lay(7, lap, lap == 0); D.append(pop())
    deal = np.diff([t0] + rest)
    dem = []; ncard = 2 * n + 2
    def ask(seat, k, dphi=0.0):
        nonlocal ncard
        pa.goto(slot(p, seat, 0)[1] + dphi - 30 * DEG, p.park_r); pa.wait(.3); t = pa.t
        dem.append(lay(seat, k, True, dphi) - t); ncard += 1
    if val(D)[0] != 21:
        for s in seats:
            q = [(hand[s], 0.0, True)]
            while q:
                h, dp, first = q.pop(0)
                if val(h)[0] == 21 and first: continue
                while True:
                    a = basic(h, D[0], first and len(h) == 2 and dp == 0, len(h) == 2)
                    if a == 'S' or val(h)[0] >= 21: break
                    if a == 'P':
                        pa.wait(SPLIT); q = [([h[0], pop()], 0.0, False), ([h[1], pop()], .092 / p.seat_r, False)]
                        ask(s, 1); ask(s, 1, .092 / p.seat_r); break
                    h.append(pop()); ask(s, len(h) - 1, dp)
                    if a == 'D': break
    k = 2; dd = []
    pa.goto(-48 * DEG, p.park_r); pa.wait(.3)
    t = pa.t + .0; pa.wait(.30); t = pa.t
    while val(D)[0] < 17:
        D.append(pop()); dd.append(lay(7, k) - t); ncard += 1; k += 1
        pa.goto(-48 * DEG, p.park_r); pa.wait(.05); t = pa.t
    pa.goto(-60 * DEG, p.park_r); pa.wait(.2); t = pa.t
    pa.goto(-92 * DEG, p.park_r); pa.wait(.03); pa.goto(87 * DEG, p.park_r, tmin=2.6)
    clear = pa.t - t
    return dict(n=n, cards=ncard, deal=deal.tolist(), deal_total=rest[2 * n + 1] - t0, demand=dem, dealer=dd, clear=clear)


def immediate():
    """The player asks again the moment the last card is at rest: the arm goes straight back, it does not park first."""
    p = P(); worst = 0
    for s in range(7):
        for k in range(2, 6):
            pa = Path(p, slot(p, s, 0)[1] - 30 * DEG, p.park_r); pa.wait(.1)
            a = pa.lay(*slot(p, s, k - 1), True, p.v_lay) + .034 / p.v_lay; b = pa.lay(*slot(p, s, k), True, p.v_lay) + .034 / p.v_lay
            worst = max(worst, b - a)          # both cards settle for the same time
    return worst


def job(s): return game(np.random.default_rng(s))


if __name__ == '__main__':
    N = int(sys.argv[1])
    with Pool(4) as po: R = po.map(job, range(N), chunksize=4)
    f = lambda x: dict(n=len(x), p50=round(float(np.percentile(x, 50)) * 1e3), p99=round(float(np.percentile(x, 99)) * 1e3), max=round(float(np.max(x)) * 1e3))
    out = dict(rounds=N, deal=f(np.concatenate([r['deal'] for r in R])), demand=f(np.concatenate([r['demand'] for r in R if r['demand']])), dealer=f(np.concatenate([r['dealer'] for r in R if r['dealer']])),
               clear=f([r['clear'] for r in R]), full_table=f([r['deal_total'] for r in R if r['n'] == 7]), cards_p99=float(np.percentile([r['cards'] for r in R], 99)), cards_max=max(r['cards'] for r in R), immediate=round(immediate() * 1e3), settle=SETTLE)
    print(json.dumps(out)); json.dump(out, open('out/pace.json', 'w'))
