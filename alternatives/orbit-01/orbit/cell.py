"""Runs the MuJoCo cell against a motion reference and an event list."""
import math
import numpy as np
import mujoco
from .params import P, DEG
from .model import build, SHOE_T, SHOE_Z, R_ROLL, R_LOW



class Cell:
    def __init__(self, p: P, n_cards=19, spare=False, finger=False, seed=0, j_err=1.0, enc_noise=0.0):
        self.p = p
        self.m = m = build(p, n_cards, spare, finger)
        self.d = mujoco.MjData(m)
        self.n = n_cards
        self.rng = np.random.default_rng(seed)
        self.j_err, self.enc_noise = j_err, enc_noise
        J = lambda n: m.joint(n)
        self.iq = {k: J(k).qposadr[0] for k in ('phi', 'flex', 'r', 'psi', 'blade', 'paddle')}
        self.iv = {k: J(k).dofadr[0] for k in ('phi', 'flex', 'r', 'psi', 'blade', 'paddle')}
        self.cq = [J(f'c{i}').qposadr[0] for i in range(n_cards)]
        self.cv = [J(f'c{i}').dofadr[0] for i in range(n_cards)]
        self.nv_card = 6 + p.n_seg - 1
        self.cb = np.array([[m.body(f'c{i}' + (f'_{j}' if j else '')).id for j in range(p.n_seg)] for i in range(n_cards)])
        self.head = m.body('head').id
        self.act = {m.actuator(i).name: i for i in range(m.nu)}
        self.events = []
        self.feeds = []
        self.log, self.frames = [], []
        gs = [g for g in range(m.ngeom) if m.geom_bodyid[g] == self.head and m.geom_type[g] == mujoco.mjtGeom.mjGEOM_BOX and abs(m.geom_size[g][1] - 0.046) < 1e-9]
        self.rear, self.front = gs[4:24], gs[24:44]
        self.set_exit(True)
        self.bump, self.slip = {}, {}
        self.shoe_on = True
        if finger: self.d.qpos[m.joint('finger').qposadr[0]] = 0.035; self.d.ctrl[self.act['finger']] = 0.035

    def set_exit(self, face_up):
        for g in self.rear: self.m.geom_contype[g] = 4 if face_up else 0; self.m.geom_conaffinity[g] = 1 if face_up else 0
        for g in self.front: self.m.geom_contype[g] = 0 if face_up else 4; self.m.geom_conaffinity[g] = 0 if face_up else 1

    def init(self, ref):
        self.ref = ref
        d = self.d
        d.qpos[self.iq['phi']], d.qpos[self.iq['r']] = ref[0, 0], ref[0, 3]
        d.qpos[self.iq['psi']] = ref[0, 6]
        d.qpos[self.iq['blade']] = 0.035
        self.blade_cmd = 0.035; d.ctrl[self.act['blade']] = 0.035
        mujoco.mj_forward(self.m, d)
        a = self.m.joint('shoe').qposadr[0]
        R = d.xmat[self.head].reshape(3, 3)
        d.qpos[a:a + 3] = d.xpos[self.head] + R @ [SHOE_T, 0, SHOE_Z]
        q = np.zeros(4); mujoco.mju_mat2Quat(q, R.flatten()); d.qpos[a + 3:a + 7] = q
        mujoco.mj_forward(self.m, d)

    def prime(self, i):
        """Card i leaves the shoe and waits in the throat nip."""
        m, d, p = self.m, self.d, self.p
        R = d.xmat[self.head].reshape(3, 3)
        l = p.card_w / p.n_seg
        pos = d.xpos[self.head] + R @ [p.t_throat, 0, p.z_primed + l / 2]
        Rc = R @ np.array([[0, 0, -1.], [0, 1, 0], [1, 0, 0]])
        q = np.zeros(4); mujoco.mju_mat2Quat(q, Rc.flatten())
        a, v = self.cq[i], self.cv[i]
        d.qpos[a:a + 3], d.qpos[a + 3:a + 7] = pos, q
        d.qpos[a + 7:a + 7 + p.n_seg - 1] = 0
        d.qvel[v:v + self.nv_card] = 0
        vel = np.zeros(6)
        mujoco.mj_objectVelocity(m, d, mujoco.mjtObj.mjOBJ_BODY, self.head, vel, 0)
        w = vel[:3]
        d.qvel[v:v + 3] = vel[3:] + np.cross(w, pos - d.xpos[self.head])
        d.qvel[v + 3:v + 6] = Rc.T @ w
        d.qacc_warmstart[v:v + self.nv_card] = 0
        if hasattr(m, 'body_treeid'):
            d.tree_awake[m.body_treeid[self.cb[i, 0]]] = 1
        mujoco.mj_forward(m, d)

    def attach(self, eq, body):
        """Weld a shoe to the head or to the world (dock) exactly where it is now."""
        m, d = self.m, self.d
        e = m.equality(eq).id
        b1, b2 = (0 if body == 'world' else m.body(body).id), m.body(eq).id
        q1i, q = np.zeros(4), np.zeros(4); x = np.zeros(3)
        mujoco.mju_negQuat(q1i, d.xquat[b1]); mujoco.mju_rotVecQuat(x, d.xpos[b2] - d.xpos[b1], q1i); mujoco.mju_mulQuat(q, q1i, d.xquat[b2])
        m.eq_obj1id[e] = b1
        m.eq_data[e, 0:3] = 0; m.eq_data[e, 3:6] = x; m.eq_data[e, 6:10] = q
        d.eq_active[e] = 1

    def card_pose(self, i):
        d = self.d
        x = d.xpos[self.cb[i]].mean(0)
        R = d.xmat[self.cb[i]].reshape(-1, 3, 3).mean(0)
        return x, R

    def at(self, t, fn, *a): self.events.append((t, len(self.events), fn, a))

    def feed(self, i, t_zero, v, face_up=True, bias=0.0):
        """Schedule the feed so the card centre lands where the nip is at t_zero."""
        p = self.p
        lead = p.u_touch + p.card_w / 2 - p.nip_ahead - p.bias_t + bias
        vf = v * p.feed_ratio
        t0 = t_zero - lead / v - vf / (2 * p.acc_feed)
        self.feeds.append((t0, i, vf, face_up))
        self.at(t0 - 0.030, self.set_exit, face_up)
        return t0

    def feed_speed(self, t):
        p = self.p
        for t0, i, v, up in self.feeds:
            if t0 <= t:
                run = 0.135 / v + v / p.acc_feed
                if t < t0 + run:
                    if p.sync and i not in self.slip: self._edge(t, t0, i, v, up)
                    x = min(v, (t - t0) * p.acc_feed)
                    if i in self.bump:
                        ts, e = self.bump[i]
                        T = 2 * math.sqrt(abs(e) / p.acc_sync)
                        q = min(t - ts, ts + T - t)
                        if q > 0: x += math.copysign(q * p.acc_sync, e)
                    # the throat nip pushes until the card has really travelled 66 mm: commanded travel less the slip seen by the barrier
                    gone = v * (t - t0) - v * v / (2 * p.acc_feed) - max(0.0, self.slip.get(i, 0.0)) * 1e-3
                    return (x if gone < 0.066 or (p.sync and i not in self.slip) else 0.0), x, up
        return 0.0, 0.0, True

    def _edge(self, t, t0, i, v, up):
        """Light barrier 2 mm behind the exit nip: measured against expected feed travel."""
        p, d = self.p, self.d
        b = self.cb[i, 0]
        tip = d.xpos[b] - d.xmat[b].reshape(3, 3)[:, 0] * p.card_w / p.n_seg / 2
        x = (d.xmat[self.head].reshape(3, 3).T @ (tip - d.xpos[self.head]))[0]
        tn = (p.t_rear if up else p.t_front) - p.t_throat
        over = abs(x - p.t_throat) - abs(tn) - 0.002
        if over < 0: return
        real = p.u_touch - p.nip[1] / math.sin(p.exit_a) + (over + 0.002) / math.cos(p.exit_a)
        cmd = v * (t - t0) - v * v / (2 * p.acc_feed)
        e = min(max(cmd - real, 0.0), 0.025)
        self.slip[i] = (cmd - real) * 1e3
        if e > 1e-4: self.bump[i] = (t + p.sync_lat, e)

    def run(self, T, rec=None, hook=None):
        """1 kHz reference, drive loop at every physics step (5 kHz)."""
        m, d, p = self.m, self.d, self.p
        dtc = 0.001
        ns = int(round(dtc / p.dt))
        ev = sorted(self.events, key=lambda e: (e[0], e[1])); k = 0
        n0 = int(round(d.time / dtc))
        wr = 2 * math.pi * 20
        jb = p.m_beam * p.l_beam ** 2 / 3 + p.m_blade * 0.52 ** 2 + p.j_rotor + p.j_hub
        jw = 0.004 + 0.0115
        iq, iv, A = self.iq, self.iv, self.act
        hist = [None] * (p.ctrl_delay + 1)
        read = lambda: (d.qpos[iq['phi']] + self.enc_noise * self.rng.normal(), d.qvel[iv['phi']], d.qpos[iq['r']], d.qvel[iv['r']])
        for n in range(n0, int(round(T / dtc))):
            t = n * dtc
            while k < len(ev) and ev[k][0] <= t + 1e-9:
                ev[k][2](*ev[k][3]); k += 1
            r0, r1 = self.ref[min(n, len(self.ref) - 1)], self.ref[min(n + 1, len(self.ref) - 1)]
            vt, v, up = self.feed_speed(t)
            d.ctrl[A['tn']] = -vt / R_ROLL
            d.ctrl[A['rn']] = -v / R_LOW if up else 0
            d.ctrl[A['fn']] = 0 if up else v / R_LOW
            d.ctrl[A['tnu']] = vt / R_ROLL
            d.ctrl[A['rnu']] = v / R_ROLL if up else 0
            d.ctrl[A['fnu']] = 0 if up else -v / R_ROLL
            if hook: hook(self, t)
            if rec and n % rec == 0: self.frames.append((t, d.qpos.copy(), v, up))
            for s in range(ns):
                rf = r0 + (r1 - r0) * (s / ns)
                hist = hist[1:] + [read()]; q = hist[0] or hist[-1]
                mh = p.m_head + p.m_carriage + 0.2 + (p.m_shoe if self.shoe_on else 0.0)
                J = (jb + mh * (rf[3] ** 2 + 0.002)) * self.j_err
                tau = J * rf[2] + 2 * mh * self.j_err * rf[3] * rf[4] * rf[1] + 0.15 * rf[1] + p.kd * (p.wp * (rf[0] - q[0]) + rf[1] - q[1])
                F = mh * self.j_err * (rf[5] - rf[3] * rf[1] ** 2) + mh * (wr ** 2 * (rf[3] - q[2]) + 1.6 * wr * (rf[4] - q[3])) + 4 * rf[4]
                d.ctrl[A['phi']], d.ctrl[A['r']] = np.clip(tau, -p.tau_max, p.tau_max), np.clip(F, -p.f_max, p.f_max)
                tw = jw * (rf[8] + 110 ** 2 * (rf[6] - d.qpos[iq['psi']]) + 1.6 * 110 * (rf[7] - d.qvel[iv['psi']]))
                d.ctrl[A['psi']] = np.clip(tw, -p.psi_max, p.psi_max)
                d.qfrc_applied[iv['phi']] = -p.blade_drag * 0.52 * math.tanh(d.qvel[iv['phi']] / 0.02) if d.qpos[iq['blade']] < 0.001 else 0.0
                mujoco.mj_step(m, d)
            self.log.append((t, tau, F, rf[0], d.qpos[iq['phi']] + d.qpos[iq['flex']], rf[3], d.qpos[iq['r']], rf[1], rf[2], rf[6], d.qpos[iq['psi']], tw))
            if not np.isfinite(d.qpos[0]) or d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number: raise RuntimeError(f'unstable at {t}')
