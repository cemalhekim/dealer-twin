"""ORBIT head carried by a catalogue SCARA. Same planner calls as orbit.motion.Path, but every free move is a
synchronous quintic in SCARA joint space and is limited by the torque the catalogue cycle implies (TAMBUR's robot model)."""
import sys, math, json, importlib.util
import numpy as np

from orbit import motion, params as OP
from tambur import robot as R, params as TP
DEG = math.pi/180; DT = .001
ROB = {
 'LS10-B': dict(cyc=.44, q1d=380*DEG, q2d=500*DEG, q4d=2000*DEG, L1=.4, L2=.4, z3d=1.1),
 'GX10-B': dict(cyc=.37, q1d=440*DEG, q2d=600*DEG, q4d=2400*DEG, L1=.45, L2=.4),
 'TS2-80': dict(cyc=.30, L1=.4, L2=.4),
}
CFG = dict(base=(0., -.13), mtool=2.9, Jt=.045, acc4=160., robot='GX10-B', scale=1.0)
def rp():
    k = dict(ROB[CFG['robot']]); return TP.P().with_(base=CFG['base'], m_drum=CFG['mtool']-1.0, acc_scale=CFG['scale'], **k)
def pol2j(p, s, eps=1e-4):
    """polar state (phi,r,psi with v,a) -> joint state (q1,q2,th with v,a); second order finite difference."""
    s = np.asarray(s, float)
    def f(h):
        q = [s[i]+h*s[i+1]+h*h/2*s[i+2] for i in (0, 3, 6)]
        x, y = q[1]*math.sin(q[0]), q[1]*math.cos(q[0])
        a, b = R.ik(p, x, y, ELB); return np.array([canon(a), b, q[0]+q[2]])
    m, c, n = f(-eps), f(0), f(eps)
    return np.stack([c, (n-m)/(2*eps), (n-2*c+m)/eps**2], 1)
def j2pol(p, q):
    x, y = R.fk(p, q[:, 0], q[:, 1]); phi = np.unwrap(np.arctan2(x, y)); return np.stack([phi, np.hypot(x, y), q[:, 2]-phi], 1)
ELB = -1
J1_MID = 155*DEG          # direction of the J1 zero when the base is bolted down; J1 may move 152 deg either way
def canon(a): return J1_MID + (a-J1_MID+math.pi) % (2*math.pi) - math.pi
def load(p, q2, v, a):
    return R.torque(p, q2, v[:, 0], v[:, 1], a[:, 0], a[:, 1])
STAT = []
class SPath(motion.Path):
    def __init__(s, p, *a, **k):
        super().__init__(p, *a, **k); s.rp = rp(); s.lim = R.limits(s.rp); s.jl = []
    def chk(s, q2, v, a, T):
        r = s.rp; t1, t2 = load(r, q2, v, a); L1, L2 = s.lim
        q4v = v[:, 2]+v[:, 0]+v[:, 1]; q4a = a[:, 2]+a[:, 0]+a[:, 1]       # th grows clockwise, q counter-clockwise
        u = [abs(t1).max()/L1, abs(t2).max()/L2, abs(v[:, 0]).max()/(.9*r.q1d), abs(v[:, 1]).max()/(.9*r.q2d), abs(q4v).max()/(.9*r.q4d), abs(q4a).max()/(CFG['acc4']*CFG['scale'])]
        return u
    def join(s, b, tmin=0.):
        a = s.rows[-1]; r = s.rp
        if np.allclose(a, b, atol=1e-12) and tmin == 0: return
        arc = abs(a[3]-b[3]) < 1e-9 and abs(a[1])+abs(b[1])+abs(a[4])+abs(b[4]) < 1e-9 and tmin > 9e9       # unused in the hybrid
        A, B = pol2j(r, a), pol2j(r, b)
        u = np.linspace(0, 1, 60)[:, None]; w = A[:2, 0] + (B[:2, 0]-A[:2, 0])*u; x, y = R.fk(r, w[:, 0], w[:, 1]); f = np.unwrap(np.arctan2(x, y))
        B[2, 0] = a[0] + f[-1]-f[0] + b[6]                       # the head turns with the arm, never the other way round
        n = max(8, int(math.ceil(tmin/DT)))
        def tr(n):
            T = n*DT; t = np.linspace(0, T, max(61, 0) if n > 60 else n+1)
            if arc:
                f, w, c = motion.ev(motion.quintic(a[:3], b[:3], T), t)
                P = np.stack(R.ik(r, a[3]*np.sin(f), a[3]*np.cos(f), ELB)+(f+a[6],), 1); P[:, 0] = np.unwrap(P[:, 0])
                h = t[1]-t[0]; V = np.gradient(P, h, axis=0); return P, V, np.gradient(V, h, axis=0)
            X = [motion.ev(motion.quintic(A[i], B[i], T), t) for i in range(3)]
            return tuple(np.stack([x[k] for x in X], 1) for k in range(3))
        while True:
            P, V, C = tr(n); u = s.chk(P[:, 1], V, C, n*DT)
            x, y = R.fk(r, P[:, 0], P[:, 1])
            if max(u) <= 1.0001: break
            n += 1
            if n > 4000: raise RuntimeError(f'no join {a}->{b} {u}')
        STAT.append(u)
        t = np.arange(-2, n+3)*DT
        if arc:
            t = np.arange(1, n+1)*DT; s._ext(motion.ev(motion.quintic(a[:3], b[:3], n*DT), t), motion.ev(motion.quintic(a[3:6], b[3:6], n*DT), t), motion.ev(motion.quintic(a[6:], b[6:], n*DT), t)); return
        q = np.stack([motion.ev(motion.quintic(A[i], B[i], n*DT), t)[0] for i in range(3)], 1)
        z = j2pol(r, q); z[:, 0] += 2*math.pi*round((a[0]-z[2, 0])/(2*math.pi)); z[:, 2] = q[:, 2]-z[:, 0]
        v = (z[2:]-z[:-2])/(2*DT); c = (z[2:]-2*z[1:-1]+z[:-2])/DT**2
        for i in range(1, n+1):
            k = i+2; s.rows.append(tuple(float(w) for j in range(3) for w in (z[k, j], v[k-1, j], c[k-1, j])))
        e = list(map(float, b)); e[0] += 2*math.pi*round((s.rows[-1][0]-e[0])/(2*math.pi)); e[6] += 2*math.pi*round((s.rows[-1][6]-e[6])/(2*math.pi)); s.rows[-1] = tuple(e)
def use():
    from orbit import round as rnd, extras, sweep, pace
    for m in (motion, rnd, extras, sweep, pace): m.Path = SPath
    return rnd
_lay = motion.Path.lay
def lay(s, rc, phic, face_up=True, v=None, s_a=-.012, s_b=.034, tmin=0., theta=None):
    v = v or s.p.v_lay; last = getattr(s, 'tz', None)          # feeder needs one full stroke between two cards
    if last is not None: tmin = max(tmin, .135/v+v/s.p.acc_feed+.035-(s.t-last)+s_a/v)
    s.tz = _lay(s, rc, phic, face_up, v, s_a, s_b, tmin, theta); return s.tz
SPath.lay = lay
STOP = 20.        # CP acceleration in m/s^2: when set, every card line starts and ends at rest (standard PTP + straight line commands)
def lay2(s, rc, phic, face_up=True, v=None, s_a=-.012, s_b=.034, tmin=0., theta=None):
    if STOP is None: return lay(s, rc, phic, face_up, v, s_a, s_b, tmin, theta)
    p = s.p; v = v or p.v_lay; rc += p.bias_r; th = phic if theta is None else theta; sg = 1 if face_up else -1
    tn = p.t_rear if face_up else p.t_front; T = math.ceil(1.5*v/STOP/DT)*DT; d = v*T/2         # smooth-step speed ramp, peak STOP
    last = getattr(s, 'tz', None)
    if last is not None: tmin = max(0, .135/v+v/p.acc_feed+.035-(s.t-last)-T+s_a/v)
    at = lambda x, w: s.line_state(rc, phic, sg*x, sg*w, tn, th)
    r0 = list(at(s_a-d, 0.)); s.join(tuple(r0), tmin)
    ramp = lambda u: v*T*(u**3-u**4/2)
    n = int(round(T/DT)); m = int(math.ceil((s_b-s_a)/v/DT)); t0 = s.t+T
    X = [s_a-d+ramp(k/n) for k in range(n+1)]+[s_a+k*DT*v for k in range(1, m+1)]; e = X[-1]
    X += [e+d-ramp(1-k/n) for k in range(1, n+1)]; X = [2*X[0]-X[1]]+X+[X[-1]]
    q = np.array([s.ik(rc, phic, sg*x, tn, th) for x in X]); V = (q[2:]-q[:-2])/(2*DT); A = (q[2:]-2*q[1:-1]+q[:-2])/DT**2
    J = np.array([pol2j(s.rp, [w for i in range(3) for w in (q[k+1, i], V[k, i], A[k, i])]) for k in range(1, len(V)-1, 3)])
    STAT.append(s.chk(J[:, 1, 0], J[:, :, 1], J[:, :, 2], 0))
    for k in range(1, len(V)): s.rows.append(tuple(float(w) for i in range(3) for w in (q[k+1, i], V[k, i] if k < len(V)-1 else 0., A[k, i] if k < len(V)-1 else 0.)))
    s.tz = t0-s_a/v; return s.tz
SPath.lay = lay2
