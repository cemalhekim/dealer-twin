"""Recordings for the viewer: 200 frames per second; card frames are stored only while the card moves."""
import base64, json, sys
import numpy as np
from .params import P, NP
from .robot import limits
from . import round as rnd
from .extras import shoe_change, split, clearing

b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
CH = ['q1', 'q2', 'z3', 'q4', *(f'pad{k}' for k in range(NP)), 'scoop', 'pl', 'cas', 'lidA', 'bay', 'paddle']


def pack(c, names):
    F = c.frames; Q = np.array([f[1] for f in F]); T = np.array([f[0] for f in F]); iq = c.iq
    ch = {k: Q[:, iq[k]] for k in CH}; ch['q1'] = ch['q1'] + Q[:, iq['f1']]; ch['q2'] = ch['q2'] + Q[:, iq['f2']]
    log = np.array(c.log); k = np.searchsorted(log[:, 0], T - 1e-9).clip(0, len(log) - 1); L = limits(P())
    x, y = np.zeros(len(T)), np.zeros(len(T)); a, b = ch['q1'], ch['q1'] + ch['q2']; x, y = .4*np.cos(a) + .4*np.cos(b), .4*np.sin(a) + .4*np.sin(b)
    v = np.hypot(np.gradient(x, T), np.gradient(y, T))
    arm = np.stack([ch[k] for k in CH] + [v, np.abs(log[k, 1]) / L[0], np.abs(log[k, 2]) / L[1]], 1)
    out = dict(n=len(T), fps=round(1 / (T[1] - T[0])), arm=b64(arm.astype('<f4')), armw=arm.shape[1], cards=[])
    for i in range(c.n):
        a = c.cq[i]; q = Q[:, a:a + 7 + c.p.n_seg - 1].copy(); up = Q[:, a + 2] > -.2; seen = Q[:, a] < 1.6
        q[:, :3] *= 20000; q[:, 3:7] *= 32000; q[:, 7:] *= 10000; q = np.round(q).clip(-32767, 32767).astype('<i2')
        s = int(np.argmax(seen)) if seen.any() else len(q); keep = [s] if s < len(q) else []
        for f in range(s + 1, len(q)):
            if np.abs(q[f].astype(int) - q[keep[-1]]).max() > 2:
                if keep[-1] != f - 1: keep.append(f - 1)
                keep.append(f)
        out['cards'].append(dict(id=names[i], f=b64(np.array(keep, '<u2')), q=b64(q[keep])))
    return out


def deck(n, seed):
    g = np.random.default_rng(seed); return [a + b for a, b in zip(g.choice(list('A23456789TJQK'), n), g.choice(list('shdc'), n))]


if __name__ == '__main__':
    w = sys.argv[1]; p = P()
    if w == 'round':
        c, pl, m, _ = rnd.run(p, rec=5, verbose=False); r = pack(c, rnd.SHOE)
        r['lays'] = [{k: l[k] for k in ('i', 'seat', 'k', 'up', 'kind', 'req', 'tc', 'tr', 'rest', 'err_t', 'err_r', 'yaw')} for l in pl.lays]; r['t_start'] = pl.t_start; r['picks'] = pl.picks
    if w == 'shoe': c, pl, m = shoe_change(p, rec=5); r = pack(c, deck(c.n, 4))
    if w == 'split':
        c, pl, m = split(p, rec=5); names = deck(c.n, 9); names[:4] = ['8h', '8c', 'Td', '3s']; r = pack(c, names)
    if w == 'full': c, pl, m = clearing(p, rec=5); r = pack(c, deck(c.n, 5))
    r['phases'], r['metrics'] = pl.phases, m
    json.dump(r, open(f'out/rec_{w}.json', 'w'), default=float)
    print(w, {k: v for k, v in m.items() if not isinstance(v, list)}, len(json.dumps(r, default=float)) // 1024, 'KB')
