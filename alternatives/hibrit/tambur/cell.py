"""Runs the MuJoCo cell: 5 kHz torque loop for the robot, small servo loops for the pads, the platter, the cassette and the lid."""
import math
import numpy as np
import mujoco
from .params import P, DEG, NP, pad_ang
from .robot import torque, S5, S5d, S5dd
from .model import build, flex, ARM1


def trap(d, v, a):
    """Time to travel d from rest to rest, and the profile function."""
    d = abs(d)
    if d <= v * v / a: ta = math.sqrt(d / a); T = 2 * ta; vm = a * ta
    else: ta = v / a; T = d / v + ta; vm = v
    def f(t):
        if t <= 0: return 0.0, 0.0
        if t >= T: return d, 0.0
        if t < ta: return a*t*t/2, a*t
        if t < T - ta: return vm*(t - ta/2), vm
        return d - a*(T-t)**2/2, a*(T-t)
    return T, f


def reach_time(d, x, v, a):
    """When does a trapezoidal move of length d pass x?"""
    T, f = trap(d, v, a); lo, hi = 0.0, T
    for _ in range(40):
        m = (lo + hi) / 2
        if f(m)[0] < x: lo = m
        else: hi = m
    return hi


class Axis:
    """Rest-to-rest reference of a small servo axis."""
    def __init__(self, x=0.0): self.x0 = self.x1 = x; self.t0, self.T, self.f = 0.0, 1e-9, None
    def move(self, t, x1, T=None, trapez=None):
        self.x0, self.x1, self.t0 = self.ref(t)[0], x1, t
        if trapez: self.T, self.f = trap(x1 - self.x0, *trapez)
        else: self.T, self.f = max(T, 1e-6), None
    def ref(self, t):
        u = t - self.t0; d = self.x1 - self.x0
        if u >= self.T: return self.x1, 0.0, 0.0
        if self.f: s, v = self.f(u); g = math.copysign(1, d); return self.x0 + g*s, g*v, 0.0
        u /= self.T; return self.x0 + d*S5(u), d*S5d(u)/self.T, d*S5dd(u)/self.T**2


class Cam:
    """The cassette sinks while it turns, so that it stays below the table top. A cam on the same motor, no axis of its own."""
    def __init__(self, axis, depth): self.a, self.h = axis, depth
    def ref(self, t):
        q, v, a = self.a.ref(t); return -self.h * math.sin(q)**2, -self.h * math.sin(2*q) * v, -self.h * (2*math.cos(2*q)*v*v + math.sin(2*q)*a)


#        inertia, bandwidth rad/s, limit
SERVO = dict(pl=(.0125, 260., 9.), cas=(6e-5, 500., .6), casz=(.10, 400., 60.), lidA=(.12, 260., 30.), lidB=(.12, 260., 30.), bay=(1.6, 90., 120.))


class Cell:
    def __init__(self, p: P, n_cards=24, seed=0, j_err=1.0, comp=1.0):
        self.p, self.n = p, n_cards
        self.m = m = build(p, n_cards); self.d = d = mujoco.MjData(m)
        self.rng = np.random.default_rng(seed); self.j_err, self.comp = j_err, comp
        names = ['q1', 'f1', 'q2', 'f2', 'z3', 'q4', 'scoop', 'pl', 'cas', 'casz', 'lidA', 'lidB', 'bay', 'paddle'] + [f'pad{k}' for k in range(NP)]
        self.iq = {k: m.joint(k).qposadr[0] for k in names}; self.iv = {k: m.joint(k).dofadr[0] for k in names}
        self.cq = [m.joint(f'c{i}').qposadr[0] for i in range(n_cards)]; self.cv = [m.joint(f'c{i}').dofadr[0] for i in range(n_cards)]
        self.nvc = 6 + p.n_seg - 1
        self.cb = np.array([[m.body(f'c{i}' + (f'_{j}' if j else '')).id for j in range(p.n_seg)] for i in range(n_cards)])
        self.act = {m.actuator(i).name: i for i in range(m.nu)}
        self.ax = {k: Axis() for k in ('pl', 'cas', 'lidA', 'lidB', 'bay', *(f'pad{k}' for k in range(NP)))}
        self.ax['casz'] = Cam(self.ax['cas'], p.cas_dip)
        self.vac = {}                       # actuator -> (t0, from, to, T)
        self.sc_down = False
        self.feeds = {}                     # card -> (t0, r0, r1, profile)
        self.events, self.log, self.frames = [], [], []
        f = p.feed_deg * DEG; self.f = np.array([math.cos(f), math.sin(f), 0]); self.ld = np.array([*p.ld, 0.])
    # ---- cards
    def put(self, i, x, y, z, ang, up=True, wake=True):
        """Card centre at x, y, z; ang is the world direction of its long axis."""
        p, d, m = self.p, self.d, self.m; e = ang - math.pi / 2; l = p.card_w / p.n_seg
        c, s = math.cos(e), math.sin(e); g = 1 if up else -1
        R = np.array([[g*c, -s, 0], [g*s, c, 0], [0, 0, g]], float)
        q = np.zeros(4); mujoco.mju_mat2Quat(q, R.flatten()); a, v = self.cq[i], self.cv[i]
        d.qpos[a:a+3] = np.array([x, y, z]) - R[:, 0] * (p.card_w - l) / 2; d.qpos[a+3:a+7] = q; d.qpos[a+7:a+7+p.n_seg-1] = 0
        d.qvel[v:v+self.nvc] = 0; d.qacc_warmstart[v:v+self.nvc] = 0
        d.tree_awake[m.body_treeid[self.cb[i, 0]]] = 1

    def grip(self, k, i): self.hold(k, i, 'g', 'nest')

    def on_pad(self, i, k, up=True):
        b = self.m.body(f'pad{k}').id; mujoco.mj_kinematics(self.m, self.d); x = self.d.xpos[b]; Y = self.d.xmat[b].reshape(3, 3)[:, 1]
        self.put(i, x[0], x[1], x[2] - self.p.card_t/2 + 2e-5, math.atan2(Y[1], Y[0]), up); self.setvac(f'v{k}', 1, 1e-6, -1.0); self.hold(k, i)

    def in_nest(self, i, k, up=True):
        b = self.m.body(f'nest{k}').id; mujoco.mj_kinematics(self.m, self.d); x = self.d.xpos[b]; Y = self.d.xmat[b].reshape(3, 3)[:, 1]
        self.put(i, x[0], x[1], self.p.ld_z + self.p.card_t/2 - 1e-5, math.atan2(Y[1], Y[0]), up); self.setvac(f'n{k}', 1, 1e-6, -1.0); mujoco.mj_kinematics(self.m, self.d); self.grip(k, i)

    def in_shoe(self, i, r=None):
        x = self.ld + self.f * (r or self.p.f_shoe); self.put(i, x[0], x[1], self.p.ld_z + .0012 + self.p.card_t/2 + 1e-5, self.p.feed_deg * DEG, True)

    # ---- commands
    def hold(self, k, i, eq='h', base='pad'):
        """Suction keeps the place of the card on the pad. Contact friction alone drifts by a few mm/s on curved paths (time step error).
        The lateral force is logged and compared with friction times vacuum force."""
        m, d = self.m, self.d; e = m.equality(f'{eq}{k}').id
        if i is None: d.eq_active[e] = 0; return
        b1, b2 = m.body(f'{base}{k}').id, int(self.cb[i, self.p.n_seg//2]); qi, q, x = np.zeros(4), np.zeros(4), np.zeros(3)
        mujoco.mj_kinematics(m, d); mujoco.mju_negQuat(qi, d.xquat[b1]); mujoco.mju_rotVecQuat(x, d.xpos[b2] - d.xpos[b1], qi); mujoco.mju_mulQuat(q, qi, d.xquat[b2])
        m.eq_obj2id[e] = b2; m.eq_data[e, 0:3] = 0; m.eq_data[e, 3:6] = x; m.eq_data[e, 6:10] = q; d.eq_active[e] = 1
        d.tree_awake[m.body_treeid[b2]] = 1
    def at(self, t, fn, *a): self.events.append((t, len(self.events), fn, a))
    def setvac(self, n, to, T, t=None):
        t = self.d.time + (self.p.lag_off if to < .5 else 0) if t is None else t; self.vac[n] = (t, self.vaclev(n, t), to, T)
    def vaclev(self, n, t):
        if n not in self.vac: return 0.0
        t0, a, b, T = self.vac[n]; return a + (b - a) * min(1.0, max(0.0, (t - t0) / T))
    def pad(self, k, depth): self.ax[f'pad{k}'].move(self.d.time, -depth, trapez=(self.p.pad_v, self.p.pad_a))
    def move(self, n, x, T): self.ax[n].move(self.d.time, x, T)
    def lid(self, open_): [self.move(n, self.p.lid_s if open_ else 0.0, self.p.lid_T) for n in ('lidA', 'lidB')]
    def scoop(self, down): self.sc_down = down; self.scb = self.m.body('scoop').id; self.d.xfrc_applied[self.scb] = 0
    def feed(self, i, r1):
        r0 = float((self.d.xpos[self.cb[i]].mean(0) - self.ld) @ self.f); T, f = trap(r1 - r0, self.p.v_feed, self.p.a_feed); self.feeds[i] = (self.d.time, r0, r1, f)
    def drop(self, i): self.feeds.pop(i, None); self.d.xfrc_applied[self.cb[i, self.p.n_seg//2]] = 0

    def init(self, ref):
        d, p = self.d, self.p; self.ref = ref; r = ref[0]
        # the controller knows the nominal joint springs and leads the motors by the expected wind-up
        k1, k2, _ = flex(P(m_drum=p.m_drum)); u1, u2 = torque(p, ref[:, 1], ref[:, 4], ref[:, 5], ref[:, 8], ref[:, 9])
        w = np.stack([(u1 - ARM1*ref[:, 8]) / k1, (u2 - p.Ja2*ref[:, 9]) / k2], 1) * self.j_err * self.comp
        ker = np.array([1, 2, 3, 2, 1]) / 9; w = np.stack([np.convolve(np.pad(w[:, i], 2, 'edge'), ker, 'valid') for i in (0, 1)], 1)
        wd = np.gradient(w, .001, axis=0) if len(w) > 1 else w*0; self.wind = np.hstack([w, wd, np.gradient(wd, .001, axis=0) if len(w) > 1 else w*0])
        d.qpos[self.iq['q1']], d.qpos[self.iq['q2']], d.qpos[self.iq['z3']], d.qpos[self.iq['q4']] = r[0], r[1], r[3], r[2] - r[0] - r[1]
        mujoco.mj_forward(self.m, d)

    def run(self, T, rec=None, hook=None):
        m, d, p, iq, iv, A = self.m, self.d, self.p, self.iq, self.iv, self.act
        ns = int(round(.001 / p.dt)); ev = sorted(self.events, key=lambda e: (e[0], e[1])); k = 0; n0 = int(round(d.time / .001))
        w12, w3, w4 = 2*math.pi*14, 2*math.pi*25, 2*math.pi*32; mv = p.m_tool + 3.0; J4 = p.J_drum + .006
        padn = [(f'pad{j}', iq[f'pad{j}'], iv[f'pad{j}'], A[f'pad{j}']) for j in range(NP)]; mp = p.pad_m
        srv = [(n, iq[n], iv[n], A[n], *SERVO[n]) for n in SERVO]
        J1n, J2n = 4.5, 1.5
        for n in range(n0, int(round(T / .001))):
            t = n * .001
            while k < len(ev) and ev[k][0] <= t + 1e-9: ev[k][2](*ev[k][3]); k += 1
            r0, r1 = self.ref[min(n, len(self.ref)-1)], self.ref[min(n+1, len(self.ref)-1)]
            w0, w1 = self.wind[min(n, len(self.ref)-1)], self.wind[min(n+1, len(self.ref)-1)]
            if hook: hook(self, t)
            if rec and n % rec == 0: self.frames.append((t, d.qpos.copy()))
            for a in self.vac: d.ctrl[A[a]] = self.vaclev(a, t)
            for s in range(ns):
                ts = t + s * p.dt; rf = r0 + (r1 - r0) * (s / ns); wf = w0 + (w1 - w0) * (s / ns)
                u1, u2 = torque(p, rf[1], rf[4], rf[5], rf[8], rf[9])
                u1 = self.j_err*u1 + ARM1*wf[4] + J1n*(w12*w12*(rf[0]+wf[0]-d.qpos[iq['q1']]) + 1.6*w12*(rf[4]+wf[2]-d.qvel[iv['q1']]))
                u2 = self.j_err*u2 + p.Ja2*wf[5] + J2n*(w12*w12*(rf[1]+wf[1]-d.qpos[iq['q2']]) + 1.6*w12*(rf[5]+wf[3]-d.qvel[iv['q2']]))
                F3 = mv*(rf[11] + w3*w3*(rf[3]-d.qpos[iq['z3']]) + 1.6*w3*(rf[7]-d.qvel[iv['z3']]))
                q4, v4, a4 = rf[2]-rf[0]-rf[1], rf[6]-rf[4]-rf[5], rf[10]
                u4 = J4*(a4 + w4*w4*(q4-d.qpos[iq['q4']]) + 1.6*w4*(v4-d.qvel[iv['q4']]))
                d.ctrl[A['q1']], d.ctrl[A['q2']], d.ctrl[A['z3']], d.ctrl[A['q4']] = u1, u2, F3, u4
                for nm, iqk, ivk, ak in padn:
                    x, v, _ = self.ax[nm].ref(ts); d.ctrl[ak] = min(p.pad_f, max(-p.pad_f, mp*(700.**2*(x-d.qpos[iqk]) + 1.6*700.*(v-d.qvel[ivk]))))
                for nm, iqk, ivk, ak, J, w, lim in srv:
                    x, v, a = self.ax[nm].ref(ts); d.ctrl[ak] = min(lim, max(-lim, J*(a + w*w*(x-d.qpos[iqk]) + 1.6*w*(v-d.qvel[ivk]))))
                xs = d.qpos[iq['scoop']]
                d.ctrl[A['scoop']] = -p.sc_f if self.sc_down else min(40., max(-40., .324*(120.**2*(0-xs) - 1.6*120*d.qvel[iv['scoop']])))
                for i, (t0, a, b, f) in self.feeds.items():
                    s_, v_ = f(ts - t0); g = 1 if b > a else -1; vi = self.cv[i]
                    x = float((d.xpos[self.cb[i, p.n_seg//2]] - self.ld) @ self.f); v = float(d.qvel[vi:vi+3] @ self.f)
                    d.xfrc_applied[self.cb[i, p.n_seg//2], :3] = self.f * min(3., max(-3., p.card_m*(300.**2*(a+g*s_-x) + 2*300.*(g*v_-v)))); d.tree_awake[m.body_treeid[self.cb[i, 0]]] = 1
                mujoco.mj_step(m, d)
            if self.sc_down: b = self.scb; self.dv = np.zeros(6); mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, b, self.dv, 0); d.xfrc_applied[b, :2] = -.5*p.sc_f*np.tanh(self.dv[3:5]/.02)      # lip on felt
            self.log.append((t, u1, u2, u4, F3))
            if not np.isfinite(d.qpos[0]) or d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number: raise RuntimeError(f'unstable at {t}')
