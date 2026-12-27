"""One complete seven seat round in a single uninterrupted physics run."""
import math, sys, time
import numpy as np, mujoco
from .params import P, DEG, NP, slot_pose
from .plan import Plan, J3_PICK
from .cell import Cell
from .robot import limits, tcp_acc

# Same shoe order as the earlier designs, so the times can be compared.
SHOE = "Ts 5h 6c Ad Kh 9d Qc 6d 8h 3d 5c Ks 7c Qs Jd Tc Jh Td 3s 4c 9h 2d Kc As 7h 8s 6h Jc".split()
UP, HOLE = 7, 15
START = (-0.38, 0.10)


def plan(p, react=0.7):
    pl = Plan(p, START, yaw=-210 * DEG); pa = pl.path
    pl.cas_i, pl.shoe_i = pl.take(), pl.take()
    pa.wait(.4); t0 = pa.t; pl.t_start = t0; pl.phase('deal', 'Dağıtım')
    for lap in range(2):
        for s in range(8):
            if lap and s == 0: pl.after_pick(s, lap)
            else: pl.place(s, lap, req=t0 if not lap and not s else None)
        if not lap: pl.pick()
    # players: seat 2 hits, seat 3 doubles. The drum is topped up while the first player thinks.
    pl.phase('fill', 'Tambur yeniden dolar')
    pa.goto(*START, tmin=.2)
    pl.refill(6, t=pa.t - .2); pl.pick(); pl.park_after_pick(-.20, .20)
    for seat, what in ((1, 'Kart ister'), (2, 'İkiye katlar')):
        pa.wait(react); pl.phase('hit', f'{seat+1}. oyuncu: {what}'); pl.place(seat, 2, req=pa.t, kind='demand'); pa.goto(-.20, .20)
    pa.goto(.12, .15); pa.wait(react)
    pl.t_reveal = pl.reveal(); pl.phase('reveal', 'Kapalı kart açılır'); pa.wait(.36)
    pl.phase('draw', 'Krupiye kart çeker'); pl.place(7, 2, req=pa.t, kind='dealer', height=0); pa.goto(-.1, .15); pa.wait(react)
    pl.t_clear = pa.t; pl.phase('clear', 'Masa toplanır'); pl.sweep(); pl.phase('empty', 'Kartlar toplandı', pl.sw[1])
    y = pa.yaw; pl.t_ready0 = pa.t; pa.goto(*START, -210*DEG, z=0.0); pl.t_ready = pa.t; pa.wait(.2)
    return pl


CAMS = np.array([(R*math.sin(a), R*math.cos(a), z) for a in np.radians([-80, -69, -46, -23, 0, 23, 46, 69, 80]) for R, z in ((1.25, .30), (1.35, .50), (1.5, .80), (1.8, 1.4))] + [(0, .5, 1.6)])


def exposed(c, i, cover=True):
    """Can any of 37 player and studio cameras see a face-side corner or the centre of card i? Blockers: drum plate and rim, table top, lid, feeder housing."""
    d, p = c.d, c.p; m = c.m; D = m.body('drum').id; o = d.xpos[D]; lid = d.qpos[c.iq['lidA']]; f = c.f[:2]; ld = c.ld[:2]
    P_, N_ = [], []
    for j in (0, 3, 6):
        b = c.cb[i, j]; R = d.xmat[b].reshape(3, 3)
        for y in (-.036, 0, .036): P_.append(d.xpos[b] + R[:, 1]*y + R[:, 2]*2e-4); N_.append(R[:, 2])
    P_, N_ = np.array(P_), np.array(N_); V = CAMS[None] - P_[:, None]; see = (V @ N_[:, :, None])[..., 0] / np.linalg.norm(V, axis=2) > .02
    if not see.any(): return False
    if not cover: return True
    def hit(z):
        s = (z - P_[:, None, 2]) / V[..., 2]; q = P_[:, None, :2] + s[..., None] * V[..., :2]; return (s > 0) & (s < 1), q
    ok, q = hit(o[2] + .030); see &= ~(ok & (np.hypot(*(q - o[:2]).transpose(2, 0, 1)) < p.drum_R))                      # drum plate
    a = (V[..., :2]**2).sum(2); w = P_[:, None, :2] - o[:2]; b = (w * V[..., :2]).sum(2); cc = (w**2).sum(2) - p.drum_R**2; disc = b*b - a*cc
    s = (-b + np.sqrt(np.maximum(disc, 0))) / a; z = P_[:, None, 2] + s * V[..., 2]
    see &= ~((cc < 0) & (s > 0) & (s < 1) & (z > o[2] + .020) & (z < o[2] + .031))                                       # rim
    ok, q = hit(-.0005); r = q - ld; along = r @ f; across = r @ np.array([-f[1], f[0]])                                  # table top with its round opening
    see &= ~(ok & (np.hypot(r[..., 0], r[..., 1]) > p.pit_R))
    ok, q = hit(-.0034); r = q - ld; across = np.abs(r @ np.array([-f[1], f[0]])); along = np.abs(r @ f)
    see &= ~(ok & (across > lid) & (along < p.pit_R))                                                                        # lid leaves
    w = P_[:, None, :2] - ld; b = (w * V[..., :2]).sum(2); cc = (w**2).sum(2) - p.pit_R**2; disc = b*b - a*cc                 # fixed skirt around the opening, down to z = -14 mm
    for g in (-1, 1):
        s = (-b + g*np.sqrt(np.maximum(disc, 0))) / a; z = P_[:, None, 2] + s * V[..., 2]; see &= ~((disc > 0) & (s > 0) & (s < 1) & (z > -.014) & (z < 0))
    return bool(see.any())


def execute(c, pl):
    """Schedules the plan's commands on the cell."""
    p = c.p
    for t, n, a in pl.cmd:
        if n == 'flip':
            def fl(T=a[0]): c.ax['cas'].move(c.d.time, c.ax['cas'].x1 + math.pi, T)
            c.at(t, fl)
        elif n == 'reveal':
            A = c.act; setc = lambda n, v: c.d.ctrl.__setitem__(A[n], v); q = lambda x: math.pi * (10*x**3 - 15*x**4 + 6*x**5)
            c.at(t, setc, 'vac', 1.0)
            for k in range(241): c.at(t + .015 + k*.001, setc, 'paddle', q(k/240))
            c.at(t + .285, setc, 'vac', 0.0)
            for k in range(131): c.at(t + .300 + k*.001, setc, 'paddle', q(1 - k/130))
        else: c.at(t, getattr(c, n), *a)


def prepare(p, pl, N, cas=16, shoe=17, **ck):
    """Cell with the cards of the plan's starting state on the pads, in the nests and in the feeder."""
    c = Cell(p, N, **ck); yaw = pl.path.rows[0][2]; c.init(pl.path.array()); c.ax['pl'].x0 = c.ax['pl'].x1 = yaw; c.d.qpos[c.iq['pl']] = yaw; mujoco.mj_forward(c.m, c.d)
    for k in range(NP):
        if pl.start[0][k] is not None: c.on_pad(pl.start[0][k], k)
        if pl.start[1][k] is not None: c.in_nest(pl.start[1][k], k, pl.start[1][k] != HOLE or cas != 16)
    if cas is not None: c.in_shoe(cas, p.f_cas)
    if shoe is not None: c.in_shoe(shoe)
    mujoco.mj_forward(c.m, c.d)
    return c


def analyse(c, pl, T, X, NZ, t_end):
    """Rest time, error and face of every dealt card."""
    at = lambda t: min(len(T) - 1, int(np.searchsorted(T, t - 1e-9)))
    for l in pl.lays:
        i = l['i']; nxt = min([m['tc'] - .02 for m in pl.lays if m['seat'] == l['seat'] and m['k'] == l['k'] + 1] + [t_end])
        if l['seat'] == 7 and l['k'] == 1: nxt = min(nxt, getattr(pl, 't_reveal', t_end))
        a, b = at(l['tc'] - .1), at(nxt) - 1; fin = X[b, i]
        far = np.abs(X[a:b, i] - fin).reshape(b - a, -1).max(1) > 1e-3
        l['still'] = float(T[a + (np.nonzero(far)[0][-1] + 1 if far.any() else 0)]); l['rest'] = max(l['still'], l['tr'])
        e = at(l['tr'] + .15) if nxt > l['tr'] + .15 else b
        fin = X[e, i]; ctr = fin.mean(0); d = fin[-1] - fin[0]; er = np.array([math.sin(l['az']), math.cos(l['az'])]); et = np.array([er[1], -er[0]])
        l['err_t'], l['err_r'] = [float((ctr[:2] - [l['x'], l['y']]) @ v * 1e3) for v in (et, er)]
        l['yaw'] = float((math.degrees(math.atan2(d[:2] @ er, d[:2] @ et)) + 90) % 180 - 90); l['nz'] = float(NZ[e, i])
    return at


def run(p, rec=None, verbose=True, react=0.5, vis=True, N=24, **ck):
    pl = plan(p, react); c = prepare(p, pl, N, **ck); ref = c.ref
    execute(c, pl); tr = []; seen, bare = {}, []; dealt = {l['i']: l['tc'] for l in pl.lays}; touched, why = set(), set()
    owner = np.full(c.m.ngeom, -1)
    for i in range(N):
        for b in c.cb[i]: owner[c.m.body_geomadr[b]] = i
    root = c.m.body('m1').id; tool = np.array([c.m.body_rootid[c.m.geom_bodyid[g]] == root for g in range(c.m.ngeom)]); rel = np.array([next((l['tr'] for l in pl.lays if l['i'] == i), 1e9) for i in range(N)])
    err = []; pad_id = {c.m.body(f'pad{k}').id: k for k in range(NP)}
    # the pad presses a new card onto the hand: the thin stack passes that force on to the lower cards, which is no touch by the robot
    press = [(l['pad'], q['i'], l['tc'] - .010, l['tr'] + .010) for l in pl.lays for q in pl.lays if q['seat'] == l['seat'] and q['k'] < l['k'] and not (l['seat'] == 7)]
    through = lambda b, i, t: any(pad_id.get(b) == k and i == j and a <= t <= e for k, j, a, e in press)
    def hook(c, t):
        ms = int(round(t*1000))
        if ms % 2 == 0: tr.append((t, c.d.xpos[c.cb].astype(np.float32).copy(), c.d.xmat[c.cb[:, 3], 8].copy()))
        if t < pl.t_clear and c.d.ncon:
            g = c.d.contact.geom
            for a, b in ((0, 1), (1, 0)):
                k = owner[g[:, b]]; bad = tool[g[:, a]] & (k >= 0) & (t > rel[k] + .03); hit = [(int(i), int(c.m.geom_bodyid[q])) for i, q in zip(k[bad], g[bad, a])]; hit = [(i, b_) for i, b_ in hit if not through(b_, i, t)]; touched.update(i for i, _ in hit); why.update((c.m.body(b_).name, round(t, 3)) for _, b_ in hit)
        if vis and ms % 4 == 0:
            for i in range(N):
                if t < dealt.get(i, 1e9) - .058 and c.d.xpos[c.cb[i, 3], 2] < .2 and c.d.xpos[c.cb[i, 3], 2] > -.1 or (i == HOLE and t < pl.t_reveal):
                    if exposed(c, i): seen.setdefault(i, []).append(t)
        if ms % 1 == 0:
            o = c.d.xpos[c.m.body('drum').id]; x, y = c_fk(p, ref[min(ms, len(ref)-1)]); err.append(math.hypot(o[0]-x, o[1]-y))
    from .robot import fk
    c_fk = lambda p, r: fk(p, r[0], r[1])
    w = time.time(); c.run(pl.path.t, rec=rec, hook=hook); wall = time.time() - w
    T = np.array([a[0] for a in tr]); X = np.array([a[1] for a in tr]); NZ = np.array([a[2] for a in tr])
    at = analyse(c, pl, T, X, NZ, pl.t_clear); L = pl.lays; rest = [l['rest'] for l in L]
    nz2 = NZ[at(pl.t_clear) - 1, HOLE]
    faces = all((l['nz'] > .99) if l['up'] else (l['nz'] < -.99) for l in L) and nz2 > .99
    ids = [l['i'] for l in L]; low = X[:, ids][..., 2].max((1, 2)) < -.005; k0 = at(pl.sw[0]); g = np.nonzero(low[k0:])[0]; t_done = float(T[k0 + g[0]]) if len(g) else None
    left = int((X[-1][ids][:, :, 2].max(1) > -.005).sum()); held = [i for i in pl.on if i is not None]
    kk = at(pl.t_reveal); e = at(pl.t_clear) - 1; far = np.abs(X[kk:e, HOLE] - X[e, HOLE]).reshape(e - kk, -1).max(1) > 1e-3
    log = np.array(c.log); r = ref; tq = limits(p); q4 = r[:, 2] - r[:, 0] - r[:, 1]; q4v = r[:, 6] - r[:, 4] - r[:, 5]
    di = [l for l in L if l['kind'] == 'initial']; kt = {k: v for k, v in seen.items()}
    m = dict(first=rest[0] - pl.t_start, gaps=np.diff([l['rest'] for l in di]).tolist(), deal16=di[-1]['rest'] - pl.t_start, demand=[l['rest'] - l['req'] for l in L if l['kind'] in ('demand', 'dealer')],
             reveal=float(T[kk + (np.nonzero(far)[0][-1] + 1 if far.any() else 0)] - pl.t_reveal), clear=t_done - pl.t_clear if t_done else None, ready=pl.t_ready - pl.t_clear, left=left,
             err=[math.hypot(l['err_t'], l['err_r']) for l in L], yaw=[l['yaw'] for l in L], faces=bool(faces), touched=sorted(touched), why=sorted(why)[:6], seen={k: len(v)*4 for k, v in kt.items()}, seen_t={k: [min(v), max(v)] for k, v in kt.items()},
             held=held, held_z=[float(X[-1, i, 3, 2]) for i in held], tau1=float(abs(log[:, 1]).max() / tq[0]), tau2=float(abs(log[:, 2]).max() / tq[1]), rms1=float(np.sqrt((log[:, 1]**2).mean()) / tq[0]), rms2=float(np.sqrt((log[:, 2]**2).mean()) / tq[1]), tau4=float(abs(log[:, 3]).max()),
             v1=float(abs(r[:, 4]).max() / p.q1d), v2=float(abs(r[:, 5]).max() / p.q2d), v4=float(abs(q4v).max() / p.q4d), q4=[float(np.degrees(q4.min())), float(np.degrees(q4.max()))], track=float(max(err) * 1e3), T=pl.path.t, wall=wall)
    if verbose:
        for l in L: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in l.items() if k not in ('x', 'y', 'az')})
        for a, b in m.items(): print(a, np.round(b, 3) if isinstance(b, float) or (isinstance(b, list) and b and isinstance(b[0], float)) else b)
        print([(round(t, 2), k) for t, k, _ in pl.phases])
    return c, pl, m, (T, X, NZ)


if __name__ == '__main__':
    c, pl, m, tr = run(P(), react=.3)
