"""Monte Carlo of whole rounds with the same planner: any occupancy, basic strategy, splits. Motion only, no contact physics.
The card counts as dealt when the pad has let go of it, as in the physics runs."""
import json, math, sys
import numpy as np
from multiprocessing import Pool
from .params import P, DEG, NP, slot_pose
from .plan import Plan
from .round import START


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


def game(a):
    seed, react, scale = a
    g = np.random.default_rng(seed); p = P(acc_scale=scale); n = int(g.choice([1, 2, 3, 4, 5, 6, 7], p=[.03, .04, .06, .09, .13, .2, .45]))
    seats = sorted(g.choice(7, n, replace=False).tolist()); shoe = g.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11], 200).tolist(); pop = shoe.pop
    first = int(g.integers(0, NP))                                         # pad that happens to be next when the round starts
    pl = Plan(p, START, yaw=(-210 + 45 * first) * DEG); pa = pl.path; pl.cas_i, pl.shoe_i = pl.take(), pl.take()
    pl.next_pad = first; pa.wait(.1)
    def loader(until):
        """The loader fills empty nests in the background, one card at a time, as long as a cycle ends in time."""
        while any(c is None for c in pl.nest) and pl.free + .26 <= until: pl.refill(1)
    def lay(seat, k, X=None, req=None, kind='initial', h=None):
        f = pl.after_pick if pl.picks and abs(pl.picks[-1]['tl'] + .035 - pa.t) < .0015 else pl.place; loader(pa.t)
        if pl.on[pl.next_pad] is None:
            if pl.nest[pl.next_pad] is None: pl.refill(1)
            pl.pick(); f = pl.after_pick
        f(seat, k, X=X, req=req, kind=kind, height=h); return pl.lays[-1]['tr']
    def topup():
        """Use a pause to bring cards from the platter to the empty pads."""
        loader(pa.t + .10)
        if sum(a is None and b is not None for a, b in zip(pl.on, pl.nest)) >= 2: pl.pick(); pl.park_after_pick(-.05, .25)
    def rest_pose():
        q = pl.path.q; y = pa.yaw - q[0] - q[1]; pa.goto(-.05, .25, pa.yaw - 2*math.pi if y > 4.5 else None)      # unwind J4
    t0 = pa.t; rest = []; D = []; hand = {s: [] for s in seats}
    for lap in range(2):
        for s in seats: rest.append(lay(s, lap)); hand[s].append(pop())
        rest.append(lay(7, lap)); D.append(pop())
        if not lap: loader(pa.t); pl.pick()                               # the dealer's place is next to the loader: always top up here
    deal = np.diff([t0] + rest); dem = []; dd = []
    def think(): return float(g.exponential(react)) if react else 0.0
    def ask(s, k, X=None):
        t = pa.t; w = think()
        if pl.on[pl.next_pad] is None:                                         # an empty drum goes back at once, it does not wait for a request
            if pl.nest[pl.next_pad] is None: pl.refill(1)
            loader(pa.t + .15); pl.pick()
            if pa.t - t < w: pl.park_after_pick(-.05, .25)
        elif w > .30: topup()
        if w > .25 and pa.t - t < w: rest_pose()
        pa.until(t + w); r = t + w; dem.append(lay(s, k, X=X, req=r, kind='demand') - r)
    if val(D)[0] != 21:
        for s in seats:
            q = [(hand[s], 0.0, True)]
            while q:
                h, dx, fst = q.pop(0)
                if val(h)[0] == 21 and fst: continue
                sh = lambda k: (lambda X: (X[0] + dx * math.cos(X[2]), X[1] - dx * math.sin(X[2]), X[2]))(slot_pose(p, s, min(k, 6)))
                while True:
                    m = basic(h, D[0], fst and len(h) == 2 and dx == 0, len(h) == 2)
                    if m == 'S' or val(h)[0] >= 21: break
                    if m == 'P':
                        pa.wait(.35); q = [([h[0], pop()], 0.0, False), ([h[1], pop()], .085, False)]; ask(s, 1); dx = .085; ask(s, 1, sh(1)); break
                    h.append(pop()); ask(s, len(h) - 1, sh(len(h) - 1))
                    if m == 'D': break
    t = pa.t; topup(); pa.goto(-.05, .15); pa.until(max(pa.t, t + .7)); k = 2
    while val(D)[0] < 17:
        t = pa.t; D.append(pop()); dd.append(lay(7, k, kind='dealer', h=max(0, k - 2)) - t); k += 1
    q4 = pa.array(); q4 = q4[:, 2] - q4[:, 0] - q4[:, 1]
    return dict(n=n, cards=len(pl.lays), deal=deal.tolist(), total=rest[-1] - t0, demand=dem, dealer=dd, q4=float(np.degrees(np.abs(q4).max())))


if __name__ == '__main__':
    N = int(sys.argv[1]); out = {}
    with Pool(int(sys.argv[2])) as po:
        for name, react, sc in (('normal', .8, 1.0), ('hizli_oyuncu', 0.0, 1.0), ('robot_60', .8, .6)):
            r = po.map(game, [(s, react, sc) for s in range(N)], chunksize=8); f = lambda k: np.array([x for g in r for x in g[k]]) * 1e3
            out[name] = dict(rounds=N, cards_max=max(g['cards'] for g in r), seven=float(np.mean([g['total'] for g in r if g['n'] == 7])), q4=max(g['q4'] for g in r),
                             **{k: dict(max=round(float(f(k).max())), p95=round(float(np.percentile(f(k), 95))), mean=round(float(f(k).mean())), n=len(f(k)), over=int((f(k) > 650).sum())) for k in ('deal', 'demand', 'dealer')})
            print(name, out[name], flush=True)
    json.dump(out, open('out/pace.json', 'w'), indent=1)
