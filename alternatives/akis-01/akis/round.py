"""Complete rounds in one uninterrupted physics run, and everything that is measured on them."""
import math, sys, time
import numpy as np
from .params import P
from .plan import Game
from .sim import Sim
from .net import rowy

# Same shoe order as the earlier designs, so the times can be compared.
SHOE = "Ts 5h 6c Ad Kh 9d Qc 6d 8h 3d 5c Ks 7c Qs Jd Tc Jh Td 3s".split()
CAMS = np.array([(R * math.sin(a), .35 + R * math.cos(a), z) for a in np.radians([-90, -70, -45, -20, 0, 20, 45, 70, 90]) for R, z in ((1.0, .30), (1.2, .50), (1.4, .80), (1.6, 1.4))] + [(0, .5, 1.6)])


def hidden(p, x, seat=7):
    """Camera rays from the points x that are stopped by the opaque hood over an exit nip (14 mm high, ends 32 mm after the nip)."""
    lo = np.array([p.nip_x(seat) - .022, p.y_d - .050, -.001]); hi = np.array([p.nip_x(seat) + .032, p.y_d + .050, .014])
    d = CAMS - x; a, b = (lo - x) / d, (hi - x) / d
    return np.minimum(a, b).max(1).clip(0) <= np.maximum(a, b).min(1).clip(None, 1)


def standard(p, react=0.7):
    g = Game(p, react=react); g.deal()
    g.hit(('A', 1), '2. oyuncu: Kart ister'); g.hit(('A', 2), '3. oyuncu: İkiye katlar')
    g.reveal(); g.draw(); g.clear(); return g


def splits(p, react=0.7):
    g = Game(p, react=react); g.deal(range(7))
    for s, n in ((1, 2), (5, 6)):
        g.split(s, f'{n}. oyuncu: Split'); g.hit(('A', s), 'Birinci ele kart'); g.hit(('B', s), 'İkinci ele kart')
    g.reveal(); g.clear(); return g


def big(p, react=0.05):
    """33 cards: four in every hand, five for the dealer."""
    g = Game(p, react=react); g.deal()
    for s in range(7):
        for k in range(2): g.hit(('A', s), f'{s+1}. oyuncu: Kart ister' if not k else None)
    g.reveal()
    for k in range(3): g.draw('Krupiye kart çeker' if not k else None)
    g.react = .5; g.clear(); return g


GAMES = dict(round=standard, split=splits, full=big)


def run(p, name='round', rec=None, verbose=False, seed=0, noise=0.0, **k):
    g = GAMES[name](p, **k); s = Sim(p, g, g.n, seed, noise); L = g.tb.lays; hole = g.hole
    T_end = g.t + .30; tr = []; seen = []; bare = []
    def hook(s, t):
        k = int(round(t * 1000))
        if k % 2 == 0:
            tr.append((t, s.d.xpos[s.cb].astype(np.float32).copy(), s.d.xmat[s.cb[:, 3]].astype(np.float32).copy()))
        if t < g.t_reveal + .08:                       # face of the hole card toward any camera while it is above the table
            for b in s.cb[hole]:
                x = s.d.xpos[b]
                if x[2] > .0005 and s.d.xmat[b][8] < .98:
                    n = s.d.xmat[b].reshape(3, 3)[:, 2]; v = CAMS - x
                    f = (v @ n) / np.linalg.norm(v, axis=1) > .02
                    if f.any() and (not bare or bare[-1] != t): bare.append(t)
                    if (f & ~hidden(p, x)).any(): seen.append(t); break
    w = time.time(); s.run(T_end, rec=rec, hook=hook); wall = time.time() - w
    T = np.array([a[0] for a in tr]); X = np.array([a[1] for a in tr]); R = np.array([a[2] for a in tr]); C = X.mean(2)
    at = lambda t: min(len(T) - 1, int(np.searchsorted(T, t)))
    out = []
    for l in L:
        i, mod = l['i'], (l['row'], l['seat'])
        nxt = min([m0 for m0, *_ in g.tb.belts[mod] if m0 > l['plan'] + .001] + [T_end])
        a, b = at(l['start']), at(min(nxt, l['plan'] + .25)) - 1; fin = X[b, i]      # at rest: from here on within 1 mm for a quarter of a second
        far = np.abs(X[a:b, i] - fin).reshape(b - a, -1).max(1) > 1e-3
        l['rest'] = float(T[a + (np.nonzero(far)[0][-1] + 1 if far.any() else 0)])
        b = at(nxt) - 1; c = C[b, i]; l['u'] = float((c[0] - p.nip_x(l['seat']) - p.card_w / 2) * 1e3); l['dx'] = l['u'] - p.home * 1e3; l['dy'] = float((c[1] - rowy(p, l['row'])) * 1e3)
        l['yaw'] = float(np.degrees(np.arctan2(R[b, i, 3], R[b, i, 0]))); l['yaw'] = (l['yaw'] + 90) % 180 - 90
        l['up_ok'] = bool(R[b, i, 8] > .99 if l['up'] else R[b, i, 8] < -.99); l['z'] = float(c[2] * 1e3)
    # just before clearing: everything on its hand and face up
    b = at(g.t_clear) - 1; strips = []
    H = {}
    for l in L: H.setdefault((l['row'], l['seat']), []).append(l['i'])
    for m, v in H.items():
        v = [i for i in v if [l for l in L if l['i'] == i][-1]['row'] == m[0]]
        for a_, b_ in zip(v, v[1:]): strips.append(float((C[b, a_, 0] - C[b, b_, 0]) * 1e3))
    dealt = sorted({l['i'] for l in L})
    allup = all(R[b, i, 8] > .99 and X[b, i, :, 2].min() > -.001 for i in dealt)
    # clearing: time at which the last card has left the felt, and the last one lies in the box
    k0 = at(g.t_clear); off = X[:, :, :, 2][:, dealt].max((1, 2)) < -.003; idx = np.nonzero(off[k0:])[0]; t_felt = float(T[k0 + idx[0]] - g.t_clear) if len(idx) else None
    inbox = (C[:, dealt, 1] > p.y_disc - .02) & (np.abs(C[:, dealt, 0] - p.x_hub) < .01) & (C[:, dealt, 2] < -.052)
    idx = np.nonzero(inbox[k0:].all(1))[0]; t_box = float(T[k0 + idx[0]] - g.t_clear) if len(idx) else None
    left = [int(i) for i, ok in zip(dealt, inbox[-1]) if not ok]
    zs = C[-1, g.order, 2] if not left else None; order_ok = bool(zs is not None and (np.diff(zs) > 0).all())
    ini = [l for l in L if l['kind'] == 'initial']; r = [l['rest'] for l in ini]
    gaps = [r[0] - g.t_start] + np.diff(r).tolist(); dem = [l['rest'] - l['req'] for l in L if l['kind'] in ('demand', 'dealer')]
    rv = at(g.t_reveal); hb = at(g.t_reveal_end + .12); fin = X[hb, hole]; far = np.abs(X[rv:hb, hole] - fin).reshape(hb - rv, -1).max(1) > 1e-3
    m = dict(gaps=gaps, worst_gap=max(gaps), deal16=r[-1] - g.t_start, demand=dem, worst_demand=max(dem, default=0), split=[l['rest'] - l['req'] for l in L if l['kind'] == 'split'],
             reveal=float(T[rv + (np.nonzero(far)[0][-1] + 1 if far.any() else 0)] - g.t_reveal), clear=t_felt, box=t_box, left=left, order_ok=order_ok,
             err_x=max(abs(l['dx']) for l in L), err_y=max(abs(l['dy']) for l in L), yaw=max(abs(l['yaw']) for l in L), strip=(min(strips), max(strips)) if strips else None,
             faces=all(l['up_ok'] for l in L) and allup, hole_seen=len(seen), hole_bare=len(bare) * 2, n=len(dealt), wall=wall, T=T_end)
    m['ok'] = bool(m['faces'] and not left and order_ok and m['worst_gap'] < .65 and m['worst_demand'] < .65 and m['clear'] and m['box'] and m['box'] < 5 and m['hole_seen'] == 0)
    if verbose:
        for l in L: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in l.items() if k not in ('start',)})
        for a, b in m.items(): print(a, np.round(b, 3).tolist() if isinstance(b, (list, tuple, float)) and b else b)
    return s, g, m, (T, X, R)


if __name__ == '__main__': run(P(), sys.argv[1] if len(sys.argv) > 1 else 'round', verbose=True)
