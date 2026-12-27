"""Turns a card game into robot motion and a time-stamped command list. The same planner serves the physics runs and the Monte Carlo rounds."""
import math
import numpy as np
from .params import P, DEG, NP, pad_ang, slot_pose
from .robot import Path, S5, ik
from .cell import trap, reach_time

TAU = 2 * math.pi
J3_PICK = 0.019           # share of the pick depth that the robot axis takes, the pads do the rest


class Plan:
    def __init__(self, p, xy=None, yaw=0.0, first_card=0, loaded=True):
        self.p = p; x, y = xy or p.ld
        self.path = Path(p, x, y, yaw); self.cmd = []; self.phases = []; self.lays = []; self.picks = []
        self.next_pad = 0; self.on = [None] * NP; self.nest = [None] * NP; self.next_card = first_card
        self.free = 0.0            # time from which the platter is free
        self.pl = yaw; self.nest_ready = [0.0] * NP; self.cas_i = None; self.shoe_i = None
        if loaded:
            for k in range(NP): self.on[k] = self.take()
            for k in range(NP): self.nest[k] = self.take()
        self.start = (list(self.on), list(self.nest))

    def take(self): self.next_card += 1; return self.next_card - 1
    def do(self, t, name, *a): self.cmd.append((t, name, a))
    def phase(self, key, text, t=None): self.phases.append((self.path.t if t is None else t, key, text))
    @property
    def t(self): return self.path.t

    def near(self, yaw, xy):
        """Equivalent drum angle closest to the present one, kept inside a 997 deg window of J4 (catalogue range 1000 deg)."""
        y0 = self.path.yaw; y = yaw + TAU * round((y0 - yaw) / TAU); return self.window(y, xy)
    def window(self, y, xy):
        q = ik(self.p, *xy); q4 = y - q[0] - q[1]
        return y - TAU * (1 if q4 > 8.8 else -1 if q4 < -8.6 else 0)

    def lower(self, i, x, y, a, h):
        """Drum to pad position (x, y, pad direction a), pad i down to stack height h. Returns (contact time, pad stroke)."""
        p, pa = self.p, self.path; t_prev = pa.t; pa.goto(x, y, self.near(a - pad_ang(i), (x, y)))
        full = p.z_carry - h + p.press; dn = reach_time(full, p.z_carry - h, p.pad_v, p.pad_a)
        t_c = max(pa.t + p.settle, t_prev + dn + p.t_valve)
        self.do(t_c - dn, 'pad', i, full)
        return t_c

    def let_go(self, i, t_c):
        p = self.p; t_r = t_c + p.dwell; t_up = t_r + p.t_off + p.rel_wait                          # valve switches to blow-off, then the pad goes up
        self.do(t_r, 'setvac', f'v{i}', 0.0, p.t_off); self.do(t_r, 'hold', i, None); self.do(t_up, 'pad', i, 0.0)
        self.path.until(t_up + .002); self.on[i] = None
        return t_up

    def pose(self, X):
        x, y, a = X; r = self.p.ring_r
        return x - r * math.sin(a), y - r * math.cos(a), math.pi / 2 - a

    def place(self, seat, k, req=None, kind='initial', height=None, X=None, pad=None):
        """Lay the card of the next pad as card k of a hand. One robot move, one short pad stroke."""
        p = self.p; i = self.next_pad if pad is None else pad; card = self.on[i]; assert card is not None
        X = X or slot_pose(p, seat, k); h = (k if height is None else height) * p.card_t
        t_c = self.lower(i, *self.pose(X), h); t_up = self.let_go(i, t_c)
        if pad is None: self.next_pad = (i + 1) % NP
        self.lays.append(dict(i=card, pad=i, seat=seat, k=k, tc=t_c, tr=t_up, x=X[0], y=X[1], az=X[2], kind=kind, req=req, up=not (seat == 7 and k == 1)))
        return t_c

    def lift(self, card, X, k):
        """Take a card back from the table with the pad that was emptied last."""
        p = self.p; i = (self.next_pad - 1) % NP; assert self.on[i] is None
        t_c = self.lower(i, *self.pose(X), k * p.card_t); self.do(t_c, 'setvac', f'v{i}', 1.0, p.t_on); t = t_c + p.t_on
        self.do(t, 'hold', i, card); self.do(t, 'pad', i, 0.0); self.path.until(t + .012); self.on[i] = card
        return i

    def drop_all(self, x, y, h=0.0):
        """Put every remaining card down at once, for the scoop to clear."""
        p, pa = self.p, self.path; pa.goto(x, y); full = p.z_carry - h - .002; T, _ = trap(full, p.pad_v, p.pad_a); t = pa.t
        for i in range(NP):
            if self.on[i] is None: continue
            self.do(t, 'pad', i, full); self.do(t + T, 'setvac', f'v{i}', 0.0, p.t_off); self.do(t + T, 'hold', i, None); self.do(t + T + p.t_off + .02, 'pad', i, 0.0); self.on[i] = None
        pa.until(t + T + p.t_off + .045)

    def pick(self, refill=0, fast=True):
        """Take every card the platter can give to an empty pad, in one stroke."""
        p, pa = self.p, self.path
        ks = [k for k in range(NP) if self.on[k] is None and self.nest[k] is not None and self.nest_ready[k] <= 1e8]
        ready = max([self.nest_ready[k] for k in ks] + [self.free])
        # the lid parts along the feed line; the platter stands so that this line falls between two cards
        y0 = pa.yaw; c = p.feed_deg * DEG + math.pi / 8; yaw = c + math.pi / 4 * round((y0 + 57 * DEG - c) / (math.pi / 4))
        yaw = self.window(yaw, p.ld)
        T = pa.goto(*p.ld, yaw, z=-J3_PICK)
        self._late_z(T)
        pa.until(ready)
        # platter turns to meet the drum
        d = (yaw - self.pl + math.pi) % TAU - math.pi; Tp = max(.03, math.sqrt(10/3**.5 * abs(d) / p.acc_pl)); Tp = max(Tp, min(.25, pa.t - self.free - .01)); self.pl += d
        depth = p.z_carry + p.card_t - J3_PICK - (p.ld_z + p.card_t); full = depth + p.press; dn = reach_time(full, depth, p.pad_v, p.pad_a)
        lid_gap = reach_time(full, p.z_carry - J3_PICK + p.card_t, p.pad_v, p.pad_a)
        tp0 = max(self.free, pa.t - max(Tp, .30)); 
        t_c = max(pa.t + .002, tp0 + Tp + .005, pa.t - p.lid_lead + p.lid_T + dn - lid_gap)
        self.do(tp0, 'move', 'pl', self.pl, Tp)
        t_open = t_c - dn + lid_gap                                       # the lid has to be open here
        self.do(t_open - p.lid_T, 'lid', True)
        t_l = t_c + p.t_on
        for k in ks:
            self.do(t_c - dn, 'pad', k, full); self.do(t_c, 'setvac', f'v{k}', 1.0, p.t_on); self.do(t_c + p.t_on * .6, 'setvac', f'n{k}', 0.0, .004); self.do(t_c + p.t_on * .6, 'grip', k, None); self.do(t_l, 'pad', k, 0.0)
            self.do(t_l, 'hold', k, self.nest[k]); self.on[k] = self.nest[k]; self.nest[k] = None
        pa.until(t_l)
        self.picks.append(dict(t0=t_c - dn, tc=t_c, tl=t_l, open=t_open - p.lid_T))
        self.do(t_l + .055, 'lid', False)
        self.free = t_l + .035
        pa.until(t_l + .035)                                               # pads are up again, only then the drum moves away
        if refill: self.refill(refill)
        return t_l

    def _late_z(self, T, Tz=.075):
        """J3 goes down only in the last part of the move just planned."""
        rows = self.path.rows; n = int(round(T / .001)); m = min(n, int(Tz / .001)); z1 = rows[-1][3]; z0 = 0.0
        self._z(rows, len(rows) - n, n, n - m, m, z0, z1)
    @staticmethod
    def _z(rows, i0, n, a, m, z0, z1):
        from .robot import S5d, S5dd
        for j in range(n):
            u = min(1.0, max(0.0, (j + 1 - a) / m)); T = m * .001; r = rows[i0 + j] = rows[i0 + j].copy()
            r[3], r[7], r[11] = z0 + (z1-z0)*S5(u), (z1-z0)*S5d(u)/T, (z1-z0)*S5dd(u)/T**2

    def after_pick(self, seat, k, **kw):
        n = len(self.path.rows)
        # J3 is still low: plan the XY move with the final height, then let J3 finish early
        t = self.path.rows[-1].copy(); t[3] = 0.0; self.path.rows[-1] = t
        r = self.place(seat, k, **kw)
        self._z(self.path.rows, n, 90, 15, 75, -J3_PICK, 0.0); self.path.rows[n - 1][3] = -J3_PICK
        return r
    def park_after_pick(self, x, y, yaw=None):
        n = len(self.path.rows); t = self.path.rows[-1].copy(); t[3] = 0.0; self.path.rows[-1] = t
        self.path.goto(x, y, yaw, tmin=.095); self._z(self.path.rows, n, 90, 15, 75, -J3_PICK, 0.0); self.path.rows[n - 1][3] = -J3_PICK

    def refill(self, count, flip_at=None, t=None):
        """Shoe -> turning cassette -> nest, two cards on the move at once."""
        p = self.p; t = max(self.free, t or 0.0); f = p.feed_deg * DEG
        T1 = trap(p.f_cas - p.ring_r, p.v_feed, p.a_feed)[0] + .006; T2 = trap(p.f_shoe - p.f_cas, p.v_feed, p.a_feed)[0] + .006
        ring = [(self.next_pad + j) % NP for j in range(NP)]; order = [k for k in sorted(ring, key=lambda k: self.on[k] is not None) if self.nest[k] is None][:count]      # empty pads need their card first
        if self.cas_i is None:
            i = self.take(); self.do(t, 'in_shoe', i); self.do(t + .01, 'feed', i, p.f_cas); self.cas_i = i; t += .01 + T2
        if self.shoe_i is None: self.shoe_i = self.take(); self.do(t, 'in_shoe', self.shoe_i)
        for n, k in enumerate(order):
            want = f - pad_ang(k); d = (want - self.pl + math.pi) % TAU - math.pi
            Ti = math.sqrt(10/3**.5 * abs(d) / p.acc_pl) if abs(d) > 1e-6 else 0
            if Ti: self.do(t, 'move', 'pl', self.pl + d, Ti); self.pl += d
            if flip_at == n:                                               # the hole card is turned over inside the closed cassette
                self.do(t, 'flip', p.flip_T); Ti = max(Ti, p.flip_T + .006)
            t += Ti + .004
            i, last = self.cas_i, n == len(order) - 1
            self.do(t, 'feed', i, p.ring_r); self.do(t + T1 - .006, 'setvac', f'n{k}', 1.0, .008); self.do(t + T1 + .004, 'drop', i); self.do(t + T1 + .005, 'grip', k, i)
            self.nest[k] = i; self.nest_ready[k] = t + T1 + .008
            self.do(t + .012, 'feed', self.shoe_i, p.f_cas); self.cas_i = self.shoe_i
            t2 = t + .012 + T2; self.shoe_i = None
            if not last or True: self.shoe_i = self.take(); self.do(t2 + .02, 'in_shoe', self.shoe_i)
            t = max(t + T1 + .006, t2)
        self.free = t
        return t

    def reveal(self):
        """The turning plate in the felt shows the hole card."""
        t = self.path.t; self.do(t, 'reveal'); return t

    def sweep(self, T=None, first=-69.0):
        """Half ring scoop: one pass over all hands and across the discard opening."""
        p, pa = self.p, self.path; R = 0.520; f0, f1 = first * DEG, 90 * DEG; yl = -0.245
        opening = math.pi / 8 + math.pi                                    # local direction in which the scoop is open
        yaw_at = lambda az: -az - opening
        y0 = self.near(yaw_at(f0), (R*math.sin(f0), R*math.cos(f0))); off = y0 - yaw_at(f0)
        pa.goto(R*math.sin(f0), R*math.cos(f0), y0, z=p.z_sweep); t_d = pa.t - .045; self.do(t_d, 'scoop', True); pa.wait(.040)
        La, Lb = R * (f1 - f0), -yl; Ls = La + Lb; c = 1 / Ls
        def f(s):
            d = s * Ls; az = np.minimum(f0 + d / R, f1); ex = np.maximum(0, d - La)
            return R*np.sin(az), R*np.cos(az) - ex, off - az - opening, np.full_like(s, p.z_sweep)
        t0 = pa.t; pa.curve(f, T or 1.875 * Ls / p.v_sweep); t1 = pa.t
        pa.wait(.03); self.do(pa.t, 'scoop', False); pa.wait(.05)
        self.sw = (t0, t1); return t0, t1
