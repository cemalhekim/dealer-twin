"""Recordings for the viewer: 200 frames per second, only frames in which a card moved are stored."""
import base64, json, math, sys
import numpy as np
from .params import P
from . import round as rnd
from .extras import shoe_change, split
from .sweep import sweep

b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()


def pack(c, cards, shoe_free=False):
    F = c.frames; Q = np.array([f[1] for f in F]); T = np.array([f[0] for f in F])
    iq = c.iq
    arm = np.stack([Q[:, iq['phi']] + Q[:, iq['flex']], Q[:, iq['r']], Q[:, iq['psi']], Q[:, iq['blade']], Q[:, iq['paddle']], [f[2] * (1 if f[3] else -1) for f in F]], 1)
    log = np.array(c.log); k = np.searchsorted(log[:, 0], T - 1e-9).clip(0, len(log) - 1)
    tau = log[k, 1]; om = np.gradient(arm[:, 0], T)
    if 'finger' in c.act: arm = np.concatenate([arm, Q[:, [c.m.joint('finger').qposadr[0]]]], 1)
    out = dict(n=len(T), fps=round(1 / (T[1] - T[0])), arm=b64(arm.astype('<f4')), armw=arm.shape[1], tau=b64(np.clip(tau, -200, 200).astype('<f4')), om=b64(om.astype('<f4')), cards=[])
    for i in range(c.n):
        a = c.cq[i]; q = Q[:, a:a + 7 + c.p.n_seg - 1].copy()
        q[:, :3] *= 20000; q[:, 3:7] *= 32000; q[:, 7:] *= 10000
        q = np.round(q).clip(-32767, 32767).astype('<i2')
        mv = np.abs(Q[:, a:a + 2] - c.m.qpos0[a:a + 2]).max(1) > .05; s = int(np.argmax(mv)) if mv.any() else len(q)
        keep = [s] if s < len(q) else []
        for f in range(s + 1, len(q)):
            if np.abs(q[f].astype(int) - q[keep[-1]]).max() > 2:
                if keep[-1] != f - 1: keep.append(f - 1)
                keep.append(f)
        out['cards'].append(dict(id=cards[i], f=b64(np.array(keep, '<u2')), q=b64(q[keep])))
    if shoe_free:
        for nm in ('shoe', 'shoe2'):
            j = c.m.joint(nm).qposadr[0]; out[nm] = b64(Q[:, j:j + 7].astype('<f4'))
    return out


def main_round():
    c, pl, m, _ = rnd.run(P(), rec=5, verbose=False)
    r = pack(c, rnd.SHOE)
    r['lays'] = [{k: l[k] for k in ('i', 'seat', 'k', 'up', 'kind', 'req', 'release', 'rest', 'err_t', 'err_r', 'yaw', 'slip')} for l in pl['lays']]
    r['phases'] = pl['phases']; r['hands'] = pl['hands']; r['t_start'] = pl['t_start']; r['t_reveal'] = pl['t_reveal']; r['t_clear'] = pl['t_clear']
    r['metrics'] = m
    return r


if __name__ == '__main__':
    w = sys.argv[1]
    if w == 'round': r = main_round()
    if w == 'shoe':
        c, m = shoe_change(rec=5); r = pack(c, ['As'], True); r['metrics'] = m
        r['phases'] = [(m['t0'], 'x', 'Kesme kartı çıktı, değişim başlar'), (m['t_a'], 'x', 'Biten hazne A yuvasına bırakılır'), (m['t_b'], 'x', 'Dolu hazne B yuvasından alınır'), (m['t_p'], 'x', 'İlk kart dağıtılır')]
    if w == 'split':
        c, m = split(rec=5); r = pack(c, ['8h', '8c', 'Td', '3s']); r['metrics'] = m
        r['phases'] = [(.1, 'x', 'Bir çift dağıtılır'), (m['t_req'], 'x', 'Oyuncu split ister, parmak üst kartı yana çeker'), (m['t_done'], 'x', 'İki ele birer kart gelir')]
    if w == 'full':
        m = sweep(per_hand=4, dealer=5, passes=2, T1=1.2, T2=2.1, rec=5); c = m.pop('c')
        g = np.random.default_rng(5); r = pack(c, [a + b for a, b in zip(g.choice(list('A23456789TJQK'), 33), g.choice(list('shdc'), 33))]); r['metrics'] = m
        r['phases'] = [(.15, 'x', 'Birinci geçiş: 5, 6 ve 7. oyuncular'), (m['t2'], 'x', 'İkinci geçiş: kalan eller ve krupiye')]
    json.dump(r, open(f'out/rec_{w}.json', 'w'), default=float)
    print(w, {k: v for k, v in r['metrics'].items() if not isinstance(v, list)}, len(json.dumps(r, default=float)) // 1024, 'KB')
