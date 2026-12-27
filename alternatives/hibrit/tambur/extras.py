"""Shoe change, split, and clearing with any number of cards. Real contact physics, same planner and controller as the round."""
import json, math, sys
import numpy as np, mujoco
from .params import P, DEG, NP, slot_pose
from .plan import Plan
from .round import prepare, execute, START

CHECK = 0.50               # s, assumed time to verify the new shoe (label and first card)
SHIFT = 0.60               # s, travel of the shoe slide


def shoe_change(p=P(), rec=None, noise=None):
    """Worst case: the round ends with 8 old cards on the drum, 8 in the platter and one in the cassette."""
    pl = Plan(p, START, yaw=-210 * DEG); pa = pl.path; old = pl.next_card; pl.cas_i = pl.take(); pa.wait(.3); t0 = pa.t
    pl.phase('x', 'Kesme kartı çıktı, el bitti'); pl.phase('x', 'Artan kartlar masaya bırakılır', t0 + .02)
    pl.do(t0, 'feed', pl.cas_i, p.f_shoe); pl.drop_all(-.10, .50); pl.do(t0 + .15, 'drop', pl.cas_i)
    pl.pick(); n = len(pa.rows); pl.park_after_pick(.13, .49); pl.drop_all(.13, .49, .001)
    ts = max(pl.free, t0 + .2); pl.phase('x', 'Dolu hazne yerine kayar', ts); pl.do(ts, 'move', 'bay', -.110, SHIFT); pl.free = ts + SHIFT + CHECK; pl.cas_i = pl.shoe_i = None
    first = pl.next_card; pl.next_pad = 0; pl.refill(8); pl.phase('x', 'Eski kartlar toplanır'); pl.sweep(first=-46.0); t_sw = pl.sw
    pl.phase('x', 'Tambur ve tabla yeni desteden dolar'); pl.pick(); pl.park_after_pick(-.30, .15); pl.refill(8, flip_at=7); pa.until(pl.free - .1)
    pa.until(pl.free); t1 = pa.t; pl.phase('x', 'Yeni desteden ilk kart'); pl.place(0, 0, req=t1); pa.goto(*START); pa.wait(.3)
    N = pl.next_card; c = prepare(p, pl, N, cas=old, shoe=None); execute(c, pl); T = []
    c.run(pa.t, rec=rec, hook=lambda c, t: T.append((t, float(c.d.xpos[c.cb[:old]][:, :, 2].max()))))
    X = c.d.xpos[c.cb].mean(1); l = pl.lays[-1]; olds = list(range(old))
    cleared = next((t for t, z in T if t > t_sw[0] and z < -.005), None)
    k = [i for i in pl.on if i is not None]; nz = c.d.xmat[c.cb[:, 3], 8]; hole = pl.nest[7]
    m = dict(t0=t0, total=l['tr'] - t0, ready=t1 - t0, cleared=cleared and cleared - t0, old_left=int((X[olds, 2] > -.1).sum()), new_on_drum=len(k), drum_ok=bool(all(abs(X[i, 2] - .024) < .002 for i in k)),
             nests_ok=bool(all(abs(X[i, 2] - p.ld_z) < .002 for i in pl.nest if i is not None)), hole_down=bool(nz[hole] < -.99), others_up=bool(all(nz[i] > .99 for i in k)), first_err=float(np.hypot(X[l['i'], 0] - l['x'], X[l['i'], 1] - l['y']) * 1e3))
    return c, pl, m


def split(p=P(), rec=None):
    pl = Plan(p, START, yaw=-210 * DEG); pa = pl.path; pl.cas_i, pl.shoe_i = pl.take(), pl.take(); pa.wait(.3); pl.phase('x', 'Bir çift dağıtılır')
    s = 3; X0, X1 = slot_pose(p, s, 0), slot_pose(p, s, 1); X2 = (X0[0] + .085, X0[1], X0[2])
    pl.place(s, 0); a = pl.lays[-1]['i']; pl.place(s, 1); b = pl.lays[-1]['i']; pa.goto(-.05, .25); pa.wait(.4)
    t = pa.t; pl.phase('x', 'Oyuncu split ister, vantuz üst kartı yana taşır'); i = pl.lift(b, X1, 1); pl.place(s, 0, X=X2, pad=i, height=0); td = pl.lays[-1]['tr']
    pl.phase('x', 'İki ele birer kart gelir'); f = lambda X: (X[0] + p.fan_t, X[1] + p.fan_r, X[2]); pl.place(s, 1, X=f(X0)); pl.place(s, 1, X=f(X2)); te = pl.lays[-1]['tr']; pa.goto(-.05, .25); pa.wait(.4)
    c = prepare(p, pl, pl.next_card); execute(c, pl); c.run(pa.t, rec=rec); X = c.d.xpos[c.cb].mean(1); last = {l['i']: l for l in pl.lays}
    return c, pl, dict(t0=t, separate=td - t, both=te - t, err=max(float(np.hypot(X[i, 0] - l['x'], X[i, 1] - l['y']) * 1e3) for i, l in last.items()), faces=bool(all(c.d.xmat[c.cb[i, 3], 8] > .99 for i in last)))


def clearing(p=P(), per_hand=4, dealer=5, seed=3, rec=None):
    pl = Plan(p, (-.1, .15), yaw=0., loaded=False); pa = pl.path; pa.wait(.15); t0 = pa.t; pl.phase('x', 'Tek geçişte toplama'); pl.sweep(); pl.phase('x', 'Kartlar toplandı'); pa.goto(*START, 0., z=0.0); pa.wait(.2)
    H = [(s, k) for k in range(per_hand) for s in range(7)] + [(7, k) for k in range(dealer)]; c = prepare(p, pl, len(H), cas=None, shoe=None); execute(c, pl); g = np.random.default_rng(seed)
    for i, (s, k) in enumerate(H):
        x, y, a = slot_pose(p, s, k)
        if s == 7 and k == 1: x = 2 * p.flip_x - p.hole_x
        c.put(i, x + g.normal(0, .001), y + g.normal(0, .001), (.5 + (k if s < 7 else max(0, k - 2))) * p.card_t + 2e-5 + p.felt_dz, math.pi/2 - a + g.normal(0, .01))
    mujoco.mj_forward(c.m, c.d); T = []
    c.run(pa.t, rec=rec, hook=lambda c, t: T.append((t, int((c.d.xpos[c.cb][:, :, 2].max(1) > -.005).sum()))))
    done = next((t for t, n in T if n == 0), None)
    return c, pl, dict(t0=t0, n=len(H), left=T[-1][1], time=done and done - t0)


def job(a):
    k, kw = a
    if k == 'shoe': return k, kw, shoe_change()[2]
    if k == 'split': return k, kw, split()[2]
    kw = dict(kw); q = kw.pop('p', {}); return k, dict(kw, **q), clearing(P(**q), **kw)[2]


if __name__ == '__main__':
    from multiprocessing import Pool
    J = [('shoe', {}), ('split', {}), ('clear', dict(per_hand=4, dealer=5)), ('clear', dict(per_hand=2, dealer=3)), ('clear', dict(per_hand=5, dealer=5, seed=1)), ('clear', dict(per_hand=4, dealer=5, seed=7, p=dict(mu_felt=.3))),
         ('clear', dict(per_hand=4, dealer=5, p=dict(mu_cc=.45, mu_felt=.7))), ('clear', dict(per_hand=3, dealer=4, p=dict(lip=.00015))), ('clear', dict(per_hand=3, dealer=4, p=dict(lip=.00025))), ('clear', dict(per_hand=3, dealer=4, p=dict(lip=.00035)))]
    out = []
    with Pool(4) as po:
        for r in po.imap(job, J, chunksize=1): print(r, flush=True); out.append(r); json.dump(out, open('out/extras.json', 'w'), indent=1)
