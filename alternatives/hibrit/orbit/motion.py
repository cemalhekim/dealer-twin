"""Off-line reference for the two arm axes. Every join is C2 (quintic), so motor torque has no steps."""
import math
import numpy as np
from .params import P, DEG

DT = 0.001


def quintic(a, b, T):
    """Coefficients for (x, v, acc) -> (x, v, acc) in time T."""
    x0, v0, a0 = a; x1, v1, a1 = b
    c0, c1, c2 = x0, v0, a0 / 2
    M = np.array([[T**3, T**4, T**5], [3*T**2, 4*T**3, 5*T**4], [6*T, 12*T**2, 20*T**3]])
    y = np.array([x1 - c0 - c1*T - c2*T*T, v1 - c1 - 2*c2*T, a1 - 2*c2])
    return np.array([c0, c1, c2, *np.linalg.solve(M, y)])


def ev(c, t):
    p = np.vander(np.atleast_1d(t), 6, increasing=True)
    x = p @ c
    v = p[:, :5] @ (c[1:] * np.arange(1, 6))
    a = p[:, :4] @ (c[2:] * np.arange(2, 6) * np.arange(1, 5))
    return x, v, a


class Path:
    def __init__(self, p: P, phi0, r0, psi0=0.0):
        self.p = p
        self.rows = [(phi0, 0., 0., r0, 0., 0., psi0, 0., 0.)]

    @property
    def t(self): return (len(self.rows) - 1) * DT

    def _ext(self, *ax):
        for q in zip(*[c for a in ax for c in a]):
            self.rows.append(tuple(float(x) for x in q))

    def join(self, b, tmin=0.0):
        """Shortest quintic (on a 1 ms grid) from the current state to b within acceleration and speed limits."""
        p, a = self.p, self.rows[-1]
        if np.allclose(a, b, atol=1e-12) and tmin == 0: return
        n = max(4, int(math.ceil(tmin / DT)))
        def ok(n):
            t = np.linspace(0, n * DT, 60)
            x, v, ac = ev(quintic(a[:3], b[:3], n * DT), t)
            y, w, ar = ev(quintic(a[3:6], b[3:6], n * DT), t)
            z, u, aw = ev(quintic(a[6:], b[6:], n * DT), t)
            return (abs(ac).max() <= p.acc_phi + 1e-6 and abs(v).max() <= p.om_max and abs(ar).max() <= p.acc_r + 1e-6 and abs(aw).max() <= p.acc_psi
                    and y.min() > 0.26 and y.max() < 0.75)
        while not ok(n):
            n += 1
            if n > 6000: raise RuntimeError(f'no join {a} -> {b}')
        t = np.arange(1, n + 1) * DT
        self._ext(ev(quintic(a[:3], b[:3], n * DT), t), ev(quintic(a[3:6], b[3:6], n * DT), t), ev(quintic(a[6:], b[6:], n * DT), t))

    def goto(self, phi, r, tmin=0.0, psi=0.0): self.join((phi, 0., 0., r, 0., 0., psi, 0., 0.), tmin)

    def wait(self, T):
        a = self.rows[-1]
        for _ in range(int(round(T / DT))): self.rows.append((a[0], 0., 0., a[3], 0., 0., a[6], 0., 0.))

    def until(self, t):
        if t > self.t: self.wait(t - self.t)

    # ---- laying a card: the head only translates, along the short side of the card
    def ik(self, rc, phic, s, tn, th):
        x = s - tn                      # wrist axis on the feed line
        px = rc * math.sin(phic) + x * math.cos(th)
        py = rc * math.cos(phic) - x * math.sin(th)
        b = math.atan2(px, py)
        return b, math.hypot(px, py), th - b

    def line_state(self, rc, phic, s, v, tn, th):
        h = 2e-4
        q = np.array([self.ik(rc, phic, s + k * h * v, tn, th) for k in (-1, 0, 1)])
        d1 = (q[2] - q[0]) / (2 * h); d2 = (q[2] - 2 * q[1] + q[0]) / h**2
        return tuple(x for i in range(3) for x in (q[1, i], d1[i], d2[i]))

    def lay(self, rc, phic, face_up=True, v=None, s_a=-0.012, s_b=0.034, tmin=0.0, theta=None):
        """Returns the time at which the nip passes s = 0 on the card line."""
        p = self.p
        v = v or p.v_lay
        rc = rc + p.bias_r
        th = phic if theta is None else theta
        sg = 1 if face_up else -1
        tn = p.t_rear if face_up else p.t_front
        self.join(self.line_state(rc, phic, sg * s_a, sg * v, tn, th), tmin)
        t0 = self.t
        n = int(math.ceil((s_b - s_a) / v / DT))
        for k in range(1, n + 1):
            self.rows.append(self.line_state(rc, phic, sg * (s_a + k * DT * v), sg * v, tn, th))
        return t0 - s_a / v

    def array(self): return np.array(self.rows)
