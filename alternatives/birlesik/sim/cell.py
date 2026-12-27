"""BIRLESIK 01: ARRISE card machine -> turning cassette -> pocket -> vacuum tip on a TS2-80 -> table. Motion and feeder clock.
Same robot model and margins as Hibrit 02 (72 % of the torque implied by the catalogue cycle, 88 % of the axis speeds)."""
import math
from functools import lru_cache
from itertools import combinations
import numpy as np
from tambur import robot as R, params as TP
from orbit.params import P as OP, DEG
from orbit.round import slot
from hibrit.cell import P as HP

PICK, FEED = (.020, .250), 38.                     # pocket centre, m; feed direction, degrees clockwise from +y (toward the players)
MASS = 1.6                       # kg at the flange, calculated by the weight study (1.4 to 1.9)
PUSH, SETTLE, RETRACT, TURN, GAP, CLEAR = 130, 10, 100, 160, 20, 30      # ms, cassette contact experiment of ASTRA 04-S
SEAL, VENT, STROKE, LEAD, REST = 20, 10, 60, 20, 10                       # ms, cup: vacuum, vent, 30 mm stroke, stroke before travel, arm at rest before release
LAYP = HP()
HOLE = (7, 1)

def robot(mass=MASS, scale=.72, base=-.13):
    k = dict(L1=.38, L2=.42, cyc=.30, use=.88, q1d=550*DEG, q2d=700*DEG, q4d=2500*DEG)
    return TP.P().with_(base=(0., base), m_drum=mass, acc_scale=scale, acc4=320., **k)

def goal(s, k):
    r, a = slot(LAYP, s, k); return r*math.sin(a), r*math.cos(a), (0. if s == 7 else -a)

ELB = -1
G = np.linspace(0, 1, 61)
def s_curve(t, ramp, fraction=.15):
    """ASTRA 04 travel law: trapezoidal acceleration with rounded corners, symmetric. Returns position, speed, acceleration."""
    r = np.minimum(t, 1-t); w = ramp*fraction; k = 1/((1-ramp)*(ramp-w)*w)
    x, y, z = np.maximum(0, r-w), np.maximum(0, r-ramp+w), np.maximum(0, r-ramp)
    u = k*(r**3-x**3-y**3+z**3)/6
    return np.where(t > .5, 1-u, u), k*(r*r-x*x-y*y+z*z)/2, np.sign(.5-t)*k*(r-x-y+z)
SHAPES = [(r/100, *s_curve(G, r/100)) for r in range(20, 51, 3)]

# 120 ms is the least time for the 66 mm of J3 travel at 30 m/s2, which runs during the leg
def need(p, a, b):
    """(ms, ramp, joints a, joints b, what limits) of the shortest synchronous move between poses (x, y, world yaw)."""
    A = np.array([*R.ik(p, a[0], a[1], ELB), a[2]]); B = np.array([*R.ik(p, b[0], b[1], ELB), b[2]])
    A[0], B[0] = canon(A[0]), canon(B[0]); d = B - A; j4 = d[2] - d[0] - d[1]; res = None
    L1, L2 = R.limits(p); lim = R.tcp_acc(p)
    for ramp, u, du, ddu in SHAPES:
        q2 = A[1] + u*d[1]; v, c = du[:, None]*d, ddu[:, None]*d
        t1, t2 = R.torque(p, q2, v[:, 0], v[:, 1], c[:, 0], c[:, 1])                  # both scale with 1/T^2
        q1 = A[0] + u*d[0]; e = q1 + q2; w = d[0] + d[1]
        ax = -p.L1*(np.cos(q1)*v[:, 0]**2 + np.sin(q1)*c[:, 0]) - p.L2*(np.cos(e)*(w*du)**2 + np.sin(e)*w*ddu)
        ay = -p.L1*(np.sin(q1)*v[:, 0]**2 - np.cos(q1)*c[:, 0]) - p.L2*(np.sin(e)*(w*du)**2 - np.cos(e)*w*ddu)
        f = dict(T1=math.sqrt(abs(t1).max()/L1), T2=math.sqrt(abs(t2).max()/L2), TCP=math.sqrt(np.hypot(ax, ay).max()/lim), A4=math.sqrt(abs(ddu*j4).max()/(p.acc4*p.acc_scale)),
                 V1=abs(v[:, 0]).max()/(p.use*p.q1d), V2=abs(v[:, 1]).max()/(p.use*p.q2d), V4=abs(du*j4).max()/(p.use*p.q4d))
        k = max(f, key=f.get)
        if res is None or f[k] < res[0]: res = (f[k], ramp, A, B, k)
    return (max(120, math.ceil(1000*res[0])), *res[1:])
@lru_cache(None)
def leg(p, a, b): return need(p, a, b)[0]
def canon(a): return 155*DEG + (a - 155*DEG + math.pi) % (2*math.pi) - math.pi

@lru_cache(None)
def best(p, a, b):
    """Card faces are point symmetric, so the tool may arrive half a turn round. Returns (ms, yaw)."""
    return min((leg(p, a, (b[0], b[1], b[2] + h)), b[2] + h) for h in (0., math.pi, -math.pi))

def deal(p, seq, pick=PICK, machine=0, feed=None, seal=SEAL, vent=VENT, turn=TURN):
    """Clock of consecutive cards. machine: ms from pulling a card until the next one stands at the mouth. Returns a list of dicts, ms."""
    P0 = (*pick, -(FEED if feed is None else feed)*DEG); out = []; at = 0; s_prev = pick_prev = None
    for i, (s, k) in enumerate(seq):
        start = 0 if i == 0 else max(pick_prev + CLEAR, s_prev + PUSH + RETRACT + turn + GAP, s_prev + PUSH + machine)
        ready = start + PUSH + SETTLE; touch = max(at, ready) + 10; sealed = touch + seal; go = sealed + LEAD
        g = goal(s, k); T, w = best(p, P0, g); g = (g[0], g[1], w); land = go + T; rel = land + REST + vent; back = rel + leg(p, g, P0)
        out.append(dict(seat=s, k=k, start=start, ready=ready, touch=touch, sealed=sealed, go=go, land=land, release=rel, back=back, goal=g, wait=max(0, ready-at)))
        at, s_prev, pick_prev = back, start, sealed
    return out

def order(seats): return [(s, k) for k in (0, 1) for s in (*seats, 7)]
def masks(): return [m for n in range(1, 8) for m in combinations(range(7), n)]
def intervals(d): return np.diff([0] + [q["release"] for q in d])
def survey(p, **kw):
    w = [(int(intervals(deal(p, order(m), **kw)).max()), "".join(str(s+1) for s in m)) for m in masks()]
    d = deal(p, order(range(7)), **kw); ex = max(deal(p, [(s, k)], **{**kw})[0]["release"] for s in range(7) for k in (2, 3, 4))
    return dict(worst=max(w)[0], at=max(w)[1], over=sum(v >= 650 for v, _ in w), full=int(intervals(d).max()), deal16=d[15]["release"], extra=ex, waits=int(max(q["wait"] for q in d[1:])))
