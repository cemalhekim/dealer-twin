"""Recordings for the viewer: 200 frames per second; of a card only the frames in which it moved are stored."""
import base64, json, sys
import numpy as np
from .params import P
from .plan import Game
from .sim import Sim
from . import round as rnd, shoe, net

b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
KINDS = ['s', 'h', 'd', 'c']


def names(n, seed=5):
    g = np.random.default_rng(seed); deck = [a + b for a in 'A23456789TJQK' for b in 'shdc']; return [deck[k] for k in g.permutation(52)[:n]]


def pack(s, g, ids, m=None):
    Q = np.array([f[1] for f in s.frames]); T = np.array([f[0] for f in s.frames]); Z = s.zlog; p = s.p
    out = dict(n=len(T), fps=round(1 / (T[1] - T[0])), nz=len(s.zones), nb=len(s.ex), zones=[list(map(str, z)) for z in s.zones], belts=[[k[0], k[1]] for _, k, *_ in s.ex], gates=list(s.gates),
               zv=b64((np.array([z[0] for z in Z]) * 1000).round().astype('<i2')), bv=b64((np.array([z[1] for z in Z]) * 1000).round().astype('<i2')),
               gs=b64(np.array([[0 if x in ('flat', 'chute') else 1 for x in z[3]] for z in Z], np.uint8)), drop=b64(np.array([z[4] for z in Z], np.uint8)), cards=[])
    for i in range(s.n):
        a = s.cq[i]; q = Q[:, a:a + 6 + p.n_seg].copy(); live = np.abs(q[:, 0] - s.m.qpos0[a]) + np.abs(q[:, 1] - s.m.qpos0[a + 1]) > .05
        q[:, :3] *= 20000; q[:, 3:7] *= 32000; q[:, 7:] *= 10000; q = np.round(q).clip(-32767, 32767).astype('<i2')
        st = int(np.argmax(live)) if live.any() else len(q); keep = [st] if st < len(q) else []
        for f in range(st + 1, len(q)):
            if np.abs(q[f].astype(int) - q[keep[-1]]).max() > 2:
                if keep[-1] != f - 1: keep.append(f - 1)
                keep.append(f)
        out['cards'].append(dict(id=ids[i], f=b64(np.array(keep, '<u2')), q=b64(q[keep])))
    out['phases'] = [[float(a), k, t] for a, k, t in g.phases]; out['t_start'] = float(g.t_start)
    out['lays'] = [{k: (float(l[k]) if isinstance(l[k], (float, np.floating)) else l[k]) for k in ('i', 'row', 'seat', 'k', 'up', 'kind', 'req', 'rest', 'dx', 'dy', 'yaw') if k in l} for l in g.tb.lays]
    if m: out['metrics'] = m
    return out


if __name__ == '__main__':
    w = sys.argv[1]; p = P()
    if w == 'shoe':
        r, x = shoe.change(); t0 = .30; t1 = t0 + shoe.T_LIFT + r['t_still'] + .02; g = Game(p, t0=t1 + .28); g.deal([0, 1, 2, 3, 4, 5, 6]); s = Sim(p, g, g.n)
        rest = {}; last = {}
        def hook(s, t):
            c = s.center(0)
            if np.linalg.norm(c - last.get('c', c + 1)) > 2e-5: last['t'] = t
            last['c'] = c.copy()
        s.run(g.t_start + 1.6, rec=5, hook=None)
        F = [(t, q[s.cq[0]:s.cq[0] + 3]) for t, q in s.frames]; L = g.tb.lays[0]; nx = g.tb.belts[('A', 0)][1][0] if len(g.tb.belts[('A', 0)]) > 1 else 9
        F = [(t, c) for t, c in F if t < min(nx, g.t_start + 1.2)]; far = [t for t, c in F if np.abs(c - F[-1][1]).max() > 1e-3]; t_rest = far[-1] + .005
        o = pack(s, g, rnd.SHOE + names(8)); o['lays'] = []
        o['shift'] = b64(np.interp([f[0] for f in s.frames], t0 + shoe.T_LIFT + x[:, 0], x[:, 1]).astype('<f4'))
        o['metrics'] = dict(total=float(t_rest - t0), t_feed=float(t1 - t0), **r); o['t_start'] = t0
        o['phases'] = [[t0, 'x', 'Kesme kartı çıktı, göz değişir'], [t1, 'x', 'Yeni desteden ilk kart'], [float(t_rest), 'x', 'Dağıtım sürer']]
    else:
        s, g, m, _ = rnd.run(p, w, rec=5); o = pack(s, g, rnd.SHOE + ['2c', '4h'] if w == 'round' else names(g.n), m); o['order'] = [int(c) for c in g.order]
    json.dump(o, open(f'out/rec_{w}.json', 'w'), default=float, ensure_ascii=False)
    print(w, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in o['metrics'].items() if not isinstance(v, list)}, len(json.dumps(o, default=float)) // 1024, 'KB')
