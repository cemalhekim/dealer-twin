"""Random hands on the time table: any occupancy, basic strategy, one split per seat. The physics runs show how close the table is to reality."""
import json, sys
import numpy as np
from multiprocessing import Pool
from .params import P
from .plan import Game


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


def game(seed):
    g = np.random.default_rng(seed); n = int(g.choice([1, 2, 3, 4, 5, 6, 7], p=[.03, .04, .06, .09, .13, .2, .45]))
    seats = sorted(int(x) for x in g.choice(7, n, replace=False)); pop = g.choice([2, 3, 4, 5, 6, 7, 8, 9, 10, 10, 10, 10, 11], 120).tolist().pop
    G = Game(P(), react=.05); G.deal(seats); hand = {s: [pop(), pop()] for s in seats}; D = [pop(), pop()]
    if val(D)[0] != 21:
        for s in seats:
            q = [(('A', s), hand[s], True)]
            while q:
                m, h, first = q.pop(0)
                if val(h)[0] == 21 and first: continue
                while len(h) < 8:
                    a = basic(h, D[0], first and len(h) == 2, len(h) == 2)
                    if a == 'S' or val(h)[0] >= 21: break
                    if a == 'P':
                        G.split(s); x, y = [h[0], pop()], [h[1], pop()]; G.hit(('A', s)); G.hit(('B', s)); q = [(('A', s), x, False), (('B', s), y, False)]; break
                    h.append(pop()); G.hit(m)
                    if a == 'D': break
    G.reveal()
    while val(D)[0] < 17 and len(D) < 8: D.append(pop()); G.draw()
    G.react = .3; cl = G.clear(); L = G.tb.lays; r = [l['plan'] for l in L if l['kind'] == 'initial']
    k = lambda x: [float(l['plan'] - l['req']) for l in L if l['kind'] == x]
    return dict(n=n, cards=len({l['i'] for l in L}), deal=[float(x) for x in np.diff([G.t_start] + r)], total=float(r[-1] - G.t_start), demand=k('demand'), dealer=k('dealer'), split=k('split'), clear=float(cl))


def job(s):
    try: return game(s)
    except Exception as e: return dict(error=f'{s}: {e!r}')


if __name__ == '__main__':
    N = int(sys.argv[1])
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 4) as po: R = po.map(job, range(N), chunksize=4)
    bad = [r['error'] for r in R if 'error' in r]; R = [r for r in R if 'error' not in r]
    f = lambda x: dict(n=len(x), p50=round(float(np.percentile(x, 50)) * 1e3), p99=round(float(np.percentile(x, 99)) * 1e3), max=round(float(np.max(x)) * 1e3))
    c = lambda k: f(np.concatenate([r[k] for r in R if r[k]]))
    out = dict(rounds=N, failed=bad, deal=c('deal'), demand=c('demand'), dealer=c('dealer'), split=c('split'), clear=f([r['clear'] for r in R]), full_table=f([r['total'] for r in R if r['n'] == 7]), cards_max=max(r['cards'] for r in R))
    print(json.dumps(out)); json.dump(out, open('out/pace.json', 'w'))
