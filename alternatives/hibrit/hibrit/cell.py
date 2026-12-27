"""The hybrid cell: ORBIT's laying head and card physics, TAMBUR's half ring scoop on the same head, a catalogue SCARA as carrier.
The carrier in MuJoCo is ORBIT's polar arm made strong; the joint torques of the SCARA are checked separately in path.py."""
import math, re
import numpy as np, mujoco
from . import path as hp
from orbit import model as om, cell as oc, round as rnd, extras, sweep as osw, motion
from orbit.params import P as OP, DEG
from orbit.motion import ev, quintic

RING_R, RING_H, HALF, LIFT, UP, SW_R, SW_V, SW_Y = .1865, .038, 105 * DEG, .035, .035, .523, 1.20, -.245
SLOT = (.330, .710, -.150, 0.0)
DOCK, DOCK_R = (-128., -154.), (.45, .60)

def P(**k): return OP().with_(**{**dict(v_lay=.8, v_lay_dealer=.8, tau_max=400., f_max=800., psi_max=20., dock_deg=DOCK, dock_r=DOCK_R), **k})

def ring():
    n = 20; L = 2 * RING_R * math.tan(HALF / n) + .0006; s = ''
    for j in range(n):
        b = math.pi - HALF + 2 * HALF * (j + .5) / n                        # wall centre at -t: it trails the head while clearing
        s += f'<geom name="ring{j}" class="blade" type="box" size=".001 {L/2:.5f} {RING_H/2}" pos="{(RING_R+.001)*math.cos(b):.5f} {(RING_R+.001)*math.sin(b):.5f} {RING_H/2}" euler="0 0 {b:.6f}" mass="0.018"/>'
    for i, (t0, t1, r0, r1) in enumerate(ROOF):                                 # clear roof: a card that springs up cannot jump over the wall
        for j, sg in enumerate((1, -1) if r0 > 0 else (1,)): s += f'<geom name="roof{i}{j}" class="blade" type="box" size="{(t1-t0)/2:.4f} {(r1-r0)/2:.4f} .0006" pos="{(t0+t1)/2:.4f} {sg*(r0+r1)/2:.4f} {RING_H+.0006:.4f}" mass="0.02"/>'
    return s

ROOF = ((-.170, -.120, -.095, .095), (-.120, -.078, -.142, .142), (-.078, .0, .083, .168))

def felt():
    x0, x1, y0, y1 = SLOT; b = lambda n, c, h: f'<geom name="{n}" class="felt" type="box" size="{h[0]:.5f} {h[1]:.5f} {h[2]:.5f}" pos="{c[0]:.5f} {c[1]:.5f} {c[2]:.5f}"/>'
    r = lambda n, xa, xb, ya, yb: b(n, ((xa+xb)/2, (ya+yb)/2, -.01), ((xb-xa)/2, (yb-ya)/2, .01))
    cx, cy, w, d = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2, (y1-y0)/2
    s = r('felt', -1.2, 1.2, y1, 1.2) + r('felt2', -1.2, x0, -.9, y1) + r('felt3', x1, 1.2, -.9, y1) + r('felt4', x0, x1, -.9, y0) + b('binfloor', (cx, cy, -.215), (w+.04, d+.04, .005))
    for i, sx in enumerate((-1, 1)): s += b(f'binx{i}', (cx+sx*(w+.012), cy, -.115), (.010, d+.02, .094)) + b(f'biny{i}', (cx, cy+sx*(d+.012), -.115), (w+.02, .010, .094))
    return s

def build(p, n_cards=19, spare=False, finger=False):
    src = mujoco.MjModel.from_xml_string; got = {}
    class Grab:
        @staticmethod
        def from_xml_string(x): got['x'] = x; return None
    keep, om.mujoco = om.mujoco, type('m', (), {'MjModel': Grab})
    try: om.build(p, n_cards, spare, finger)
    finally: om.mujoco = keep
    x = got['x']
    x = re.sub(r'<geom name="felt" class.*?(?=<geom name="shelf")', lambda m: felt() + '\n ', x, flags=re.S)
    x = re.sub(r'<body name="blade".*?</body>', '', x, flags=re.S)
    blade = (f'<body name="blade" pos="0 0 0" gravcomp="1"><joint name="blade" type="slide" axis="0 0 1" range="{p.blade_gap - LIFT} 0.05" solreflimit="0.001 1" solimplimit="0.98 0.999 0.0001" damping="3"/>{ring()}</body>')
    x = x.replace('<body name="head" pos="0 0 0">', '<body name="head" pos="0 0 0" gravcomp="1"><joint name="z3" type="slide" axis="0 0 1" range="-0.002 0.3" armature="3" damping="5"/>')
    i = x.index('<body name="shoe">'); j = x.rindex('</body></body>', 0, i)
    x = x[:j] + blade + x[j:]
    x = x.replace('<body name="shoe">', '<body name="shoe" gravcomp="1">').replace('<body name="shoe2">', '<body name="shoe2" gravcomp="1">')
    x = x.replace('<actuator>', '<actuator><position name="z3" joint="z3" kp="300000" kv="2600"/>')
    return src(x)

ZEV = []                                                                      # (time, function of model time) for J3 and the ring of the plan under construction
class Path(hp.SPath):
    def __init__(s, *a, **k): super().__init__(*a, **k); ZEV.clear()
    def lift(s, t, z0, z1, T=.13): ZEV.append((t, z0, z1, T))
    def clearing(s, first=-69., T=None):
        """TAMBUR's one pass: an arc over all hands, then straight across the discard opening. Head stays radial, the ring trails."""
        f0, f1 = first * DEG, 90 * DEG
        th0 = s.rows[-1][3]; s.goto(f0 - .001, SW_R); s.lift(s.t - .16, 0., LIFT); down = s.t - .075; s.wait(.03)
        La, Ls = SW_R * (f1 - f0), SW_R * (f1 - f0) - SW_Y; T = T or 1.875 * Ls / SW_V; n = int(math.ceil(T / motion.DT)); a0 = s.rows[-1]
        u = np.clip(np.arange(-2, n + 3) / n, 0, 1); d = Ls * u**3 * (10 - 15*u + 6*u*u)
        az = np.minimum(f0 + d / SW_R, f1); ex = np.maximum(0, d - La); X, Y = SW_R * np.sin(az), SW_R * np.cos(az) - ex
        phi = np.unwrap(np.arctan2(X, Y)); g = np.linspace(-.5, .5, 41); g = np.cos(np.pi * g)**2; g /= g.sum(); w = np.linspace(-.08, .08, 41)
        yaw = sum(b * np.minimum(f0 + np.maximum(d + e, 0) / SW_R, f1) for b, e in zip(g, w))            # the turn of the head fades out before the straight part
        q = np.stack([phi, np.hypot(X, Y), yaw - phi], 1); h = motion.DT
        v = np.gradient(q, h, axis=0); a = np.gradient(v, h, axis=0)
        J = np.array([hp.pol2j(s.rp, [w for i in range(3) for w in (q[k, i], v[k, i], a[k, i])]) for k in range(3, n + 1, 8)])
        s.use_sweep = s.chk(J[:, 1, 0], J[:, :, 1], J[:, :, 2], 0); hp.STAT.append(s.use_sweep)
        t0 = s.t
        for k in range(3, n + 3): s.rows.append(tuple(float(w) for i in range(3) for w in (q[k, i], v[k, i], a[k, i])))
        r = list(s.rows[-1]); r[1] = r[2] = r[4] = r[5] = r[7] = r[8] = 0.; s.rows[-1] = tuple(r); t1 = s.t
        s.wait(.05); up = s.t; s.wait(.10); s.lift(s.t, LIFT, 0., .15)
        return down, t0, t1, up

class Cell(oc.Cell):
    def __init__(s, *a, **k): super().__init__(*a, **k); s.zev = []
    def init(s, ref): s.zev = list(ZEV); super().init(ref)
    def run(s, T, rec=None, hook=None):
        A = s.act; m, d = s.m, s.d
        if not getattr(s, '_z', 0):
            s._z = 1
            def setz(v): d.ctrl[A['z3']] = v
            for t, a, b, D in s.zev:
                n = int(D * 1000)
                for k in range(n + 1): u = k / n; s.at(t + k * .001, setz, a + (b - a) * u**3 * (10 - 15*u + 6*u*u))
        return super().run(T, rec, hook)

def plan(p, react=.7, sweep_T=None, *, reveal_wait=.30):
    slot = rnd.slot; lays, evs, ph = [], [], []; wait = lambda k: slot(p, k, 0)[1] - 30 * DEG
    pa = Path(p, wait(0), p.seat_r - .02); pa.wait(.5); ph.append((pa.t, 'deal', 'Dağıtım'))
    def lay(seat, k, up, req=None, kind='initial'):
        i = len(lays); rc, f = slot(p, seat, k); v = p.v_lay if seat < 7 else p.v_lay_dealer
        tz = pa.lay(rc, f, up, v, theta=None if seat < 7 else 0.)
        lays.append(dict(i=i, seat=seat, k=k, up=up, tz=tz, v=v, r=rc, phi=f, kind=kind, req=req, release=tz + .034 / v))
    t_start = pa.t
    for lap in range(2):
        for k in range(7): lay(k, lap, True, t_start if not lays else None)
        lay(7, lap, lap == 0)
    hands = {k: [k, k + 8] for k in range(7)}
    for seat, k, what in ((1, 2, 'Kart ister'), (2, 2, 'İkiye katlar')):
        pa.goto(wait(seat), .38); pa.wait(react); ph.append((pa.t, 'hit', f'{seat+1}. oyuncu: {what}')); hands[seat].append(len(lays)); lay(seat, k, True, pa.t, 'demand')
    pa.goto(-48 * DEG, .38); pa.wait(react); t_rev = pa.t; ph.append((t_rev, 'reveal', 'Kapalı kart açılır')); evs.append((t_rev, 'reveal')); pa.wait(reveal_wait)
    ph.append((pa.t, 'draw', 'Krupiye kart çeker')); lay(7, 2, True, pa.t, 'dealer'); pa.goto(-60 * DEG, .38); pa.wait(react)
    t_c = pa.t; ph.append((t_c, 'clear', 'Masa toplanır')); down, t_s, t_e, up = pa.clearing(T=sweep_T)
    evs += [(down, 'blade', -LIFT - .010), (up, 'blade', UP)]; ph.append((t_e, 'empty', 'Kartlar kutuda')); pa.goto(wait(0), p.seat_r - .02); pa.wait(.2)
    return dict(path=pa, lays=lays, events=evs, phases=ph, hands=hands, t_start=t_start, t_reveal=t_rev, t_clear=t_c, t_sweep=t_s, t_end_sweep=t_e)

def table(per_hand=4, dealer=5, kw=None, seed=0, T=None, rec=None, *, park=False):
    """Clearing any number of cards that lie at their dealt places."""
    p = P(**(kw or {})); g = np.random.default_rng(seed); pl = [(k, j) for j in range(per_hand) for k in range(7)] + [(7, j) for j in range(dealer)]
    pa = Path(p, -60 * DEG, .38); pa.wait(.15); t0 = pa.t; down, a, b, up = pa.clearing(T=T)
    if park:
        pa.goto(rnd.slot(p, 0, 0)[1] - 30 * DEG, p.seat_r - .02)
        pa.wait(.2)
    else:
        pa.wait(.35)
    c = Cell(p, len(pl), seed=seed); f = lambda z: c.d.ctrl.__setitem__(c.act['blade'], z); c.at(down, f, -LIFT - .010); c.at(up, f, UP); c.init(pa.array())
    for i, (s, k) in enumerate(pl):
        r, az = rnd.slot(p, s, k)
        if s == 7: x = [p.dealer_s[0], -p.dealer_s[1], p.dealer_s[1], p.dealer_s[1]-.022, p.dealer_s[1]-.044][k]; xy = np.array([x, p.dealer_r]); th = 0.; z = p.card_t * (.5 + max(0, k-2)) + 2e-5
        else: xy = r * np.array([math.sin(az), math.cos(az)]); th = az; z = p.card_t * (.5 + k) + 2e-5
        xy = xy + g.normal(0, .001, 2); th += g.normal(0, .01); l = p.card_w / p.n_seg; ex = np.array([math.cos(th), -math.sin(th)]); q = c.cq[i]
        c.d.qpos[q:q+2] = xy - ex * (p.card_w - l) / 2; c.d.qpos[q+2] = z * 1.02; c.d.qpos[q+3:q+7] = [math.cos(-th/2), 0, 0, math.sin(-th/2)]; c.d.tree_awake[c.m.body_treeid[c.cb[i, 0]]] = 1
    mujoco.mj_forward(c.m, c.d); tl = []
    c.run(pa.t, rec=rec, hook=lambda c, t: tl.append((t, int((c.d.xpos[c.cb][:, :, 2].max(1) > -.005).sum()))))
    done = next((t for t, n in tl if n == 0), None)
    return c, dict(n=len(pl), left=tl[-1][1], time=done - t0 if done else None, t0=t0, t_a=a, t_b=b)

oc.build = build
for m_ in (rnd, extras, osw): m_.Path, m_.Cell = Path, Cell
rnd.plan = plan

def shoe_change(p=None, rec=None, latch=.20, verify=.25):
    p = p or P(); a, b = (x * DEG for x in p.dock_deg); on, off = p.dock_r; slot = rnd.slot; from_ = 60 * DEG
    pa = Path(p, from_, .45); pa.wait(.2); t0 = pa.t
    pa.goto(a, off); pa.goto(a, on); pa.wait(.05); t_a = pa.t                      # the ring passes outside the dock post
    pa.wait(latch); pa.goto(a, off); pa.goto(b, off); pa.goto(b, on); pa.wait(.05); t_b = pa.t; pa.wait(latch + verify); pa.goto(b, off); t_p = pa.t
    r0, f0 = slot(p, 0, 0); tz = pa.lay(r0, f0, True); pa.goto(f0 + 25 * DEG, .62); pa.wait(.2)
    c = Cell(p, 1, spare=True); m, d = c.m, c.d; m.opt.enableflags &= ~int(mujoco.mjtEnableBit.mjENBL_SLEEP); c.init(pa.array())
    T_, Z_ = om.SHOE_T, om.SHOE_Z; j = m.joint('shoe2').qposadr[0]; xy = on * np.array([math.sin(b), math.cos(b)]) + T_ * np.array([math.cos(b), -math.sin(b)])
    d.qpos[j:j+3] = [*xy, Z_]; d.qpos[j+3:j+7] = [math.cos(-b/2), 0, 0, math.sin(-b/2)]; mujoco.mj_forward(m, d); c.attach('shoe2', 'world'); gap = {}
    def rel(e): R_ = d.xmat[c.head].reshape(3, 3); return float(np.linalg.norm(R_.T @ (d.xpos[m.body(e).id] - d.xpos[c.head]) - [T_, 0, Z_]) * 1e3)
    def drop(): c.attach('shoe', 'world'); c.shoe_on = False
    def take(): gap['dock'] = rel('shoe2'); c.attach('shoe2', 'head'); c.shoe_on = True
    c.at(t_a + latch*.7, drop); c.at(t_b + latch*.7, take); c.at(t_p, c.prime, 0); c.feed(0, tz, p.v_lay); c.path = pa
    c.run(pa.t, rec=rec); x, R_ = c.card_pose(0)
    return c, dict(total=t_p + .10 - t0, first_card=tz + .10 - t0, dock_error=gap['dock'], card_err=float(np.linalg.norm(x[:2] - r0*np.array([math.sin(f0), math.cos(f0)]))*1e3), face=float(R_[2, 2]), left_shoe=rel('shoe') > 100, t0=t0, t_a=t_a, t_b=t_b, t_p=t_p)
