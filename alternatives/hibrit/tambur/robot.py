"""Two-link SCARA: kinematics, dynamics, torque limits from the catalogue cycle, and the reference generator."""
import math
from functools import lru_cache
import numpy as np
from .params import P, DEG

DT = 0.001
S5 = lambda u: u**3 * (10 - 15*u + 6*u*u)
S5d = lambda u: 30 * u*u * (1 - u)**2
S5dd = lambda u: 60 * u * (1 - 3*u + 2*u*u)


def ik(p, x, y, elbow=-1):
    dx, dy = x - p.base[0], y - p.base[1]
    c = (dx*dx + dy*dy - p.L1**2 - p.L2**2) / (2 * p.L1 * p.L2)
    q2 = elbow * np.arccos(np.clip(c, -1, 1))
    q1 = np.arctan2(dy, dx) - np.arctan2(p.L2 * np.sin(q2), p.L1 + p.L2 * np.cos(q2))
    return q1, q2


def fk(p, q1, q2):
    return p.base[0] + p.L1*np.cos(q1) + p.L2*np.cos(q1+q2), p.base[1] + p.L1*np.sin(q1) + p.L2*np.sin(q1+q2)


def torque(p, q2, v1, v2, a1, a2, m=None):
    m = p.m_tool if m is None else m
    A = p.I1 + (p.m2 + m) * p.L1**2; B = p.I2 + m * p.L2**2; C = (p.m2 * p.c2 + m * p.L2) * p.L1
    c, h = np.cos(q2), C * np.sin(q2)
    return (A + B + 2*C*c) * a1 + (B + C*c) * a2 - h * (2*v1*v2 + v2*v2), (B + C*c) * a1 + (B + p.Ja2) * a2 + h * v1*v1


@lru_cache(maxsize=64)
def limits(p):
    """Peak joint torques of the catalogue cycle: 300 mm in half of 0.30 s, 2 kg, straight line, three radii of the work area.
    The whole half cycle is granted to the horizontal move, which underestimates the robot (the lifts overlap in reality)."""
    n = 151; t = np.linspace(0, 1, n); T = p.cyc / 2; t1 = t2 = 0
    for r in (0.40, 0.475, 0.55):
        for ang in (0, 90):
            s = (S5(t) - .5) * .3; d = np.array([math.cos(ang*DEG), math.sin(ang*DEG)])
            q1, q2 = ik(p, p.base[0] + s*d[0], p.base[1] + r + s*d[1]); h = T / (n - 1)
            v1, v2 = np.gradient(q1, h), np.gradient(q2, h); a1, a2 = np.gradient(v1, h), np.gradient(v2, h)
            u1, u2 = torque(p, q2, v1, v2, a1, a2, p.m_quill + 2.0)
            t1, t2 = max(t1, abs(u1[3:-3]).max()), max(t2, abs(u2[3:-3]).max())
    return t1 * p.acc_scale, t2 * p.acc_scale


def tcp_acc(p):
    """Peak wrist acceleration of the same cycle; the planner never exceeds it either."""
    return 10 / 3**.5 * .3 / (p.cyc / 2)**2 * p.acc_scale


class Path:
    """Rows of the 1 kHz reference: q1 q2 yaw z, their speeds, their accelerations. yaw is the world angle of the drum."""
    def __init__(self, p, x, y, yaw, z=0.0):
        self.p = p; q = ik(p, x, y)
        self.rows = [np.array([*q, yaw, z] + [0.]*8)]

    @property
    def t(self): return (len(self.rows) - 1) * DT
    @property
    def q(self): return self.rows[-1][:4]
    @property
    def yaw(self): return self.rows[-1][2]
    @property
    def xy(self): return fk(self.p, *self.q[:2])

    def wait(self, T):
        r = self.rows[-1].copy(); r[4:] = 0
        self.rows += [r] * int(round(T / DT))

    def until(self, t):
        if t > self.t + 1e-9: self.wait(t - self.t)

    def goto(self, x, y, yaw=None, z=None, tmin=0.0):
        """Shortest synchronous quintic within torque, joint speed and J4/J3 limits. Returns its duration."""
        p = self.p; a = self.q.copy()
        b = np.array([*ik(p, x, y), a[2] if yaw is None else yaw, a[3] if z is None else z]); d = b - a
        if np.abs(d).max() < 1e-9: self.wait(tmin); return tmin
        L1, L2 = limits(p); lim = tcp_acc(p); u = np.linspace(0, 1, 41)
        def ok(T):
            v = np.outer(S5d(u) / T, d); ac = np.outer(S5dd(u) / T**2, d); q2 = a[1] + S5(u) * d[1]
            t1, t2 = torque(p, q2, v[:, 0], v[:, 1], ac[:, 0], ac[:, 1]); q4a = ac[:, 2] - ac[:, 0] - ac[:, 1]; q4v = v[:, 2] - v[:, 0] - v[:, 1]
            x, y = fk(p, a[0] + S5(u)*d[0], q2); h = T / 40; tcp = np.hypot(np.diff(x, 2), np.diff(y, 2)).max() / h**2
            return (tcp <= lim and abs(t1).max() <= L1 and abs(t2).max() <= L2 and abs(v[:, 0]).max() <= p.use*p.q1d and abs(v[:, 1]).max() <= p.use*p.q2d
                    and abs(q4v).max() <= p.use*p.q4d and abs(q4a).max() <= p.acc4*p.acc_scale and abs(v[:, 3]).max() <= p.use*p.z3d and abs(ac[:, 3]).max() <= p.acc3*p.acc_scale)
        n = max(20, int(math.ceil(tmin / DT)))
        while not ok(n * DT): n += 1
        T = n * DT; u = np.arange(1, n + 1) / n
        self.rows += list(np.hstack([a + np.outer(S5(u), d), np.outer(S5d(u) / T, d), np.outer(S5dd(u) / T**2, d)]))
        return T

    def curve(self, f, T):
        """Follow f(s) -> x, y, yaw, z with a quintic time law, s from 0 to 1."""
        n = int(math.ceil(T / DT)); u = np.arange(-2, n + 3) / n; s = S5(np.clip(u, 0, 1))
        x, y, w, z = f(s); q = np.stack([*ik(self.p, x, y), w, z], 1); q[:, 0] = np.unwrap(q[:, 0])
        q[:, 0] += 2*math.pi * round((self.q[0] - q[2, 0]) / (2*math.pi))
        v = np.gradient(q, DT, axis=0); a = np.gradient(v, DT, axis=0)
        self.rows += list(np.hstack([q, v, a])[3:n + 3])
        r = self.rows[-1].copy(); r[4:] = 0; self.rows[-1] = r

    def array(self): return np.array(self.rows)
    def torques(self):
        r = self.array(); return torque(self.p, r[:, 1], r[:, 4], r[:, 5], r[:, 8], r[:, 9])
