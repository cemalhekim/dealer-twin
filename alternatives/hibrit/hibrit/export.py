"""python3 -m hibrit.export round|shoe|split|full : recordings for the viewer, 200 frames per second."""
import json, sys, math, base64
import numpy as np
from . import cell as H, path as hp
from orbit import export as oe
b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
LAST = []
_o = H.Path.__init__
def _i(s, *a, **k): _o(s, *a, **k); LAST[:] = [s]
H.Path.__init__ = _i

def pack(c, cards, shoe=False):
    r = oe.pack(c, cards, shoe); Q = np.array([f[1] for f in c.frames]); T = np.array([f[0] for f in c.frames]); iq = c.iq; p = hp.rp()
    ph = Q[:, iq['phi']] + Q[:, iq['flex']]; R = Q[:, iq['r']]; x, y = R*np.sin(ph), R*np.cos(ph); q = np.array([[hp.canon(a), b] for a, b in zip(*hp.R.ik(p, x, y, hp.ELB))])
    z = Q[:, c.m.joint('z3').qposadr[0]]; v = np.array([f[2]*(1 if f[3] else -1) for f in c.frames])
    A = [q[:, 0], q[:, 1], ph + Q[:, iq['psi']], z, Q[:, iq['blade']], Q[:, iq['paddle']], v]
    if 'finger' in c.act: A.append(Q[:, c.m.joint('finger').qposadr[0]])
    A = np.stack(A, 1); rows = np.array(LAST[0].rows); L1, L2 = LAST[0].lim; load = []
    for t in T:
        k = min(len(rows)-1, int(round(t*1000))); J = hp.pol2j(p, rows[k]); a, b = hp.load(p, J[1:2, 0], J[None, :, 1], J[None, :, 2]); load.append(max(abs(a[0])/L1, abs(b[0])/L2)*100)
    sp = np.hypot(np.gradient(x, T), np.gradient(y, T)); del r['tau'], r['om']
    r.update(arm=b64(A.astype('<f4')), armw=A.shape[1], load=b64(np.clip(load, 0, 100).astype('<f4')), speed=b64(sp.astype('<f4'))); return r

if __name__ == '__main__':
    w = sys.argv[1]; S = H.rnd.SHOE
    if w == 'round':
        c, pl, m, _ = H.rnd.run(H.P(), rec=5, verbose=False); r = pack(c, S); r['lays'] = [{k: l[k] for k in ('i', 'seat', 'k', 'up', 'kind', 'req', 'release', 'rest', 'err_t', 'err_r', 'yaw', 'slip')} for l in pl['lays']]
        for k in ('phases', 'hands', 't_start', 't_reveal', 't_clear'): r[k] = pl[k]
        r['use'] = np.max(hp.STAT, 0).tolist()
    if w == 'shoe': c, m = H.shoe_change(rec=5); r = pack(c, ['As'], True); r['phases'] = [(m['t0'], 'x', 'Kesme kartı çıktı, değişim başlar'), (m['t_a'], 'x', 'Biten hazne A yuvasına'), (m['t_b'], 'x', 'Dolu hazne B yuvasından'), (m['t_p'], 'x', 'İlk kart')]
    if w == 'split': c, m = H.extras.split(H.P(), rec=5); r = pack(c, ['8h', '8c', 'Td', '3s']); r['phases'] = [(.1, 'x', 'Bir çift dağıtılır'), (m['t_req'], 'x', 'Split: parmak üst kartı yana çeker'), (m['t_done'], 'x', 'İki ele birer kart gelir')]
    if w == 'full':
        c, m = H.table(rec=5); g = np.random.default_rng(5); r = pack(c, [a+b for a, b in zip(g.choice(list('A23456789TJQK'), 33), g.choice(list('shdc'), 33))]); r['phases'] = [(m['t0'], 'x', 'Halka iner'), (m['t_a'], 'x', 'Tek geçişte toplama'), (m['t_b'], 'x', 'Kartlar kutuda')]
    r['metrics'] = m; json.dump(r, open(f'out/rec_{w}.json', 'w'), default=float); print(w, {k: v for k, v in m.items() if not isinstance(v, list)}, r.get('use'))
