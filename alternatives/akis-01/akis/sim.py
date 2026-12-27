"""Runs the time table on the MuJoCo cell: limited zone motors, Coulomb traction of the wheels, edge sensors, gates and belts."""
import math
import numpy as np
import mujoco
from numba import njit
from .params import P, DEG
from . import net
from .model import build, R_LOW, R_UP
from .plan import belt_v


@njit(cache=True)
def traction(body, xpos, xmat, cvel, com, root, xfrc, wp, wt, wv, wn, hx, hy, c, kn, dn, air_c, h0, z, kt, dt):
    """Force of every closed wheel on the card strip under it, and the squeeze film above the felt.
    Rubber: tangential spring kt with damping c, limited by the Coulomb force. z is the spring of each wheel."""
    seen = np.zeros(wp.shape[0], np.uint8)
    for a in range(body.shape[0]):
        x0 = xpos[body[a, 3]]
        for j in range(body.shape[1]):
            b = body[a, j]; xb = xpos[b]; R = xmat[b]
            f0 = f1 = f2 = m0 = m1 = m2 = 0.0
            r = com[root[b]]
            for w in range(wp.shape[0]):
                if wn[w] <= 0: continue
                d0, d1, d2 = wp[w, 0] - xb[0], wp[w, 1] - xb[1], wp[w, 2] - xb[2]
                if abs(d0) > .05 or abs(d1) > .05 or abs(d2) > .01: continue
                lx = R[0] * d0 + R[3] * d1 + R[6] * d2; ly = R[1] * d0 + R[4] * d1 + R[7] * d2; lz = R[2] * d0 + R[5] * d1 + R[8] * d2
                if abs(lx) > hx or abs(ly) > hy or abs(lz) > .0025: continue
                q0, q1, q2 = wp[w, 0] - r[0], wp[w, 1] - r[1], wp[w, 2] - r[2]
                w0, w1, w2 = cvel[b, 0], cvel[b, 1], cvel[b, 2]
                v0 = cvel[b, 3] + w1 * q2 - w2 * q1 - wt[w, 0] * wv[w]; v1 = cvel[b, 4] + w2 * q0 - w0 * q2 - wt[w, 1] * wv[w]; v2 = cvel[b, 5] + w0 * q1 - w1 * q0 - wt[w, 2] * wv[w]
                n0, n1, n2 = R[2], R[5], R[8]; vn = v0 * n0 + v1 * n1 + v2 * n2
                v0 -= vn * n0; v1 -= vn * n1; v2 -= vn * n2
                if seen[w]: continue
                seen[w] = 1
                z[w, 0] += v0 * dt; z[w, 1] += v1 * dt; z[w, 2] += v2 * dt
                zn = z[w, 0] * n0 + z[w, 1] * n1 + z[w, 2] * n2; z[w, 0] -= zn * n0; z[w, 1] -= zn * n1; z[w, 2] -= zn * n2
                T0, T1, T2 = -kt * z[w, 0] - c * v0, -kt * z[w, 1] - c * v1, -kt * z[w, 2] - c * v2
                s = math.sqrt(T0 * T0 + T1 * T1 + T2 * T2)
                if s > wn[w]:
                    q = wn[w] / s; T0 *= q; T1 *= q; T2 *= q; z[w, 0] = -(T0 + c * v0) / kt; z[w, 1] = -(T1 + c * v1) / kt; z[w, 2] = -(T2 + c * v2) / kt
                g = kn * lz - dn * vn                      # sprung wheel pair pulls the card to the path
                F0, F1, F2 = T0 + g * n0, T1 + g * n1, T2 + g * n2
                f0 += F0; f1 += F1; f2 += F2; m0 += d1 * F2 - d2 * F1; m1 += d2 * F0 - d0 * F2; m2 += d0 * F1 - d1 * F0
            if air_c > 0 and xb[2] > -.002:
                vz = cvel[b, 5] + cvel[b, 0] * (xb[1] - r[1]) - cvel[b, 1] * (xb[0] - r[0])
                f2 -= air_c / (max(xb[2] - .00015, 0.0) + h0) ** 3 * vz
            xfrc[b, 0] = f0; xfrc[b, 1] = f1; xfrc[b, 2] = f2; xfrc[b, 3] = m0; xfrc[b, 4] = m1; xfrc[b, 5] = m2
    for w in range(wp.shape[0]):
        if not seen[w]: z[w, 0] = z[w, 1] = z[w, 2] = 0.0


class Zone:
    def __init__(self): self.v = 0.0; self.r = []; self.k = 0


class Sim:
    def __init__(self, p: P, game, n_cards, seed=0, noise=0.0):
        self.p, self.g, self.n = p, game, n_cards; self.rng = np.random.default_rng(seed); self.noise = noise
        self.m = m = build(p, n_cards); self.d = d = mujoco.MjData(m)
        self.cq = [m.joint(f'c{i}').qposadr[0] for i in range(n_cards)]; self.cv = [m.joint(f'c{i}').dofadr[0] for i in range(n_cards)]
        self.cb = np.array([[m.body(f'c{i}' + (f'_{j}' if j else '')).id for j in range(p.n_seg)] for i in range(n_cards)])
        tb = game.tb; W = net.wheels(p); ex = net.exits(p)
        self.zones = {}
        for w in W: self.zones.setdefault(w['zone'], Zone())
        zi = {z: k for k, z in enumerate(self.zones)}; self.zi = zi
        pos, tan, zid, hub = [], [], [], []
        for w in W:
            for o in (-1, 1):
                off = np.array([0, .026 * o, 0]) if abs(w['t'][1]) < .5 else np.array([.018 * o, 0, 0])
                pos.append(np.array([w['x'], w['y'], w['z']]) + off); tan.append(w['t']); zid.append(zi[w['zone']]); hub.append((w['hub'], w['mode']))
        ne = len(pos); t8 = (math.cos(p.exit_deg * DEG), 0.0, math.sin(p.exit_deg * DEG))
        for r, s, x, y in ex:                          # rubber of the exit nips: half of the grip here, half in the contact of the turning cylinders
            for o in (-1, 1): pos.append(np.array([x, y + .026 * o, p.z_nip])); tan.append(t8); zid.append(zi['R', r, s]); hub.append((None, None))
        self.wp, self.wt, self.wz, self.wh = np.array(pos), np.array(tan, float), np.array(zid), hub
        dead = np.array([k < ne and str(W[k // 2]['zone']) in p.dead_nips for k in range(len(pos))]); self.N0 = np.where(dead, 0.0, np.where(np.arange(len(pos)) < ne, 2 * p.N_wheel, .5 * p.preload) * p.mu_roller)   # both sides of the card
        for z, Z in self.zones.items():
            Z.r = sorted((i, o, a, b, c) for c, a, b, i, o in tb.res.get(z, ()))
        self.hubs = {h: dict(r=sorted((i, o, a, c) for c, a, b, i, o in tb.res.get(('H', h), ())), e=dict(x=1.0, y=0.0), mode='x') for h in 'DBA'}
        gates = {}
        for k in range(m.ngeom):
            nm = m.geom(k).name
            if nm.startswith('G_'): _, a, st = nm.split('_'); st = st.rstrip('0123456789').rstrip('ul') if st != 'flat' else st; gates.setdefault(a, {}).setdefault(st, []).append(k)
        self.gates = {a: dict(g=v, state=None, r=sorted((i, o, s) for c, s, _, i, o in tb.res.get(('G', a[0], int(a[1])), ()))) for a, v in gates.items()}
        for G in self.gates.values(): self._gate(G, next(iter(G['g'])))
        self.ex = [(f'{r}{s}', (r, s), m.joint(f'low_{r}{s}').dofadr[0], m.joint(f'up_{r}{s}').dofadr[0], m.joint(f'belt_{r}{s}').dofadr[0], m.joint(f'belt_{r}{s}').qposadr[0], m.body(f'belt_{r}{s}').id, m.body(f'low_{r}{s}').id, m.body(f'up_{r}{s}').id) for r, s, x, y in ex]
        self.bt = {k: tb.belts.get(k, []) for _, k, *_ in self.ex}
        # per card: list of legs with sensor positions
        self.tr = {c: dict(legs=L, est=None, e=0.0, k=-1) for c, L in tb.cards.items()}
        self.lead = p.tau_motor; self.creep = 0.0; self.zt = np.zeros((len(self.wp), 3)); self.slip = {}; self.frames, self.zlog = [], []; self.log = []
        l = p.card_w / p.n_seg; self.hx = l / 2; self.air_c = 1.8e-5 * p.card_l * p.card_w ** 3 * .6 / p.n_seg if p.air else 0.0
        mujoco.mj_forward(m, d); self.fq, self.fv = m.joint('box_floor').qposadr[0], m.joint('box_floor').dofadr[0]; self.dropped = 0
        first = {c: L[0][0] for c, L in tb.cards.items()}; self.spawn = sorted((max(0.0, t - .025), c) for c, t in first.items())
        self.touch = m.geom_contype.copy()

    def _gate(self, G, st):
        if G['state'] == st: return
        G['state'] = st
        for s, gs in G['g'].items():
            for k in gs: self.m.geom_contype[k] = 4 if s == st else 0; self.m.geom_conaffinity[k] = 1 if s == st else 0

    def _rouse(self, nm, bb, moving):
        """The solver puts a resting card to sleep, and a moving belt does not wake it. A force of 1e-9 N does; it is taken away when the belt stops."""
        L = self.__dict__.setdefault('_roused', {})
        if moving and nm not in L:
            q = self.d.xpos[self.cb].mean(1) - self.d.xpos[bb]; L[nm] = self.cb[(abs(q[:, 1]) < .02) & (q[:, 0] > -.06) & (q[:, 0] < .32) & (abs(q[:, 2]) < .03), 0]
        if nm in L:
            for b in L[nm]:
                f = self.d.xfrc_applied[b]
                if moving and not f.any(): f[2] = -1e-9
                elif not moving and f[2] == -1e-9 and not f[[0, 1, 3, 4, 5]].any(): f[2] = 0
            if not moving: del L[nm]

    def wake(self, body):
        if hasattr(self.m, 'body_treeid') and self.m.body_treeid[body] >= 0: self.d.tree_awake[self.m.body_treeid[body]] = 1

    def put(self, i, pos, face=1):
        d, a, v = self.d, self.cq[i], self.cv[i]
        off = -(self.p.card_w - self.p.card_w / self.p.n_seg) / 2
        d.qpos[a:a + 3] = [pos[0] + off, pos[1], pos[2]]; d.qpos[a + 3:a + 7] = [1, 0, 0, 0]; d.qpos[a + 7:a + 6 + self.p.n_seg] = 0; d.qvel[v:v + 5 + self.p.n_seg] = 0; d.qacc_warmstart[v:v + 5 + self.p.n_seg] = 0
        self.wake(self.cb[i, 0]); mujoco.mj_forward(self.m, d)

    def center(self, i): return self.d.xpos[self.cb[i]].mean(0)

    def track(self, c, t):
        """Reference speed of a card and the correction from the edge sensors."""
        T = self.tr[c]; L = T['legs']; k = T['k']
        while k + 1 < len(L) and t >= L[k + 1][0] - 1e-9:
            k += 1; g = L[k][1]; s0 = g['s'][0]; q = net.paths(self.p)[g['key']]
            if T['k'] >= 0:
                go = L[T['k']][1]; to = net.paths(self.p)[go['key']].t[-1]; al = float(to @ q.t[0]); T['est'] = s0 - T['e'] * al if abs(al) > .9 else s0
            else: T['est'] = s0
            # sensors: beside every nip of this path; s at which the leading edge arrives
            half = (self.p.card_l if abs(q.t[0][1]) > .5 else self.p.card_w) / 2
            T['sens'] = sorted({round(m[3] - (half + .002) + e * half, 4) for m in net.marks(self.p, g['key']) if isinstance(m[1], float) for e in (-1, 1)}); T['k'] = k; T['last'] = None
        if k < 0: return 0.0, 0.0
        t0, g = L[k]; u = t - t0
        if u >= g['T']: vr, sr = (g['v'][-1] if g['v'][-1] > 0 else 0.0), g['s'][-1] + g['v'][-1] * (u - g['T'])
        else: vr, sr = np.interp(u, g['t'], g['v']), np.interp(u, g['t'], g['s'])
        T['e'] = sr - T['est']; T['sr'] = sr
        T['a'] = (np.interp(u + .001, g['t'], g['v']) - np.interp(u - .001, g['t'], g['v'])) / .002 if 0 < u < g['T'] else 0.0; vr += T['a'] * self.lead     # known motor lag and wheel creep
        return vr, float(np.clip(self.p.k_pos * T['e'], -.5, .5))

    def true_s(self, c):
        T = self.tr[c]; g = T['legs'][T['k']][1]; q = net.paths(self.p)[g['key']]; x = self.center(c)
        w = np.nonzero(np.abs(q.s - T['sr']) < .03)[0]
        if not len(w): return None
        w = w[np.argmin(np.linalg.norm(q.p[w] - x, axis=1))]; return q.s[w] + (x - q.p[w]) @ q.t[w]

    def run(self, T_end, rec=None, hook=None):
        m, d, p = self.m, self.d, self.p; dtc = .001; ns = round(dtc / p.dt); acts = []; zs = list(self.zones.values()); zn = list(self.zones)
        zv0 = np.zeros(len(zs)); zv = np.zeros(len(zs)); hubk = [(k, h, mo) for k, (h, mo) in enumerate(self.wh) if h]
        a0 = 1 - math.exp(-dtc / p.tau_motor)
        for n in range(int(round(T_end / dtc))):
            t = n * dtc
            while self.spawn and self.spawn[0][0] <= t: self.put(self.spawn.pop(0)[1], (p.x_hub, p.y_shoe, p.z0))
            ref = {}
            for c, T in self.tr.items():
                L = T['legs']
                if L[0][0] - .02 <= t <= L[-1][0] + L[-1][1]['T'] + .09: ref[c] = self.track(c, t)
            # zone motors
            for k, Z in enumerate(zs):
                R = Z.r
                while Z.k < len(R) and R[Z.k][1] < t: Z.k += 1
                tgt = None; ff = 0.0
                if Z.k < len(R):
                    i, o, a, b, c = R[Z.k]
                    if i <= t:
                        if c in ref:
                            vr, co = ref[c]; sg = self._dir(zn[k], c)
                            bite = zn[k][0] == 'R' and any(z == zn[k] and x0 <= t < x1 for z, x0, x1 in self.g.pulls)
                            tgt = -p.v_bite if bite else sg * (vr + co)
                        else: tgt = -p.v_bite if zn[k][0] == 'R' and any(z == zn[k] and x0 <= t < x1 for z, x0, x1 in self.g.pulls) else 0.0
                    elif t > i - abs(a - Z.v) / p.acc_motor - .006: tgt = a
                if tgt is None: tgt = 0.0 if Z.k >= len(R) or R[Z.k][0] > t + .05 else Z.v
                zv0[k] = Z.v; Z.v += float(np.clip((tgt - Z.v) * a0, -p.acc_motor * dtc, p.acc_motor * dtc)); zv[k] = Z.v
            for h, H in self.hubs.items():
                for i, o, md, c in H['r']:
                    if i <= t + .008 <= o: H['mode'] = md
                for md in 'xy': H['e'][md] = min(1, max(0, H['e'][md] + (1 if H['mode'] == md else -1) * dtc / .006))
            for G in self.gates.values():
                for i, o, s in G['r']:
                    if i <= t + .006 <= o: self._gate(G, s)
            N = self.N0.copy()
            for k, h, mo in hubk: N[k] *= self.hubs[h]['e'][mo]
            acts = np.array([c for c, T in self.tr.items() if T['legs'][0][0] - .03 <= t <= T['legs'][-1][0] + T['legs'][-1][1]['T'] + .25], int)
            body = self.cb[acts] if len(acts) else np.zeros((0, p.n_seg), int)
            # sensors and odometry
            for c in ref:
                TT = self.tr[c]
                if TT['k'] < 0: continue
                TT['est'] += (self._odo(c, zv0, zv) - TT['a'] * self.creep) * dtc
                if p.sensors:
                    s = self.true_s(c)
                    if s is not None:
                        if TT['last'] is not None and any(TT['last'] < q <= s for q in TT['sens']): TT['est'] = s + (s - TT['last']) + self.noise * self.rng.normal()
                        TT['last'] = s
            bel = [(belt_v(self.bt[e[1]], t), belt_v(self.bt[e[1]], t + dtc)) for e in self.ex]
            for (nm, key, lo, up, bv, bq, bb, lb, ub), (v0, v1) in zip(self.ex, bel):
                if v0 or v1: self.wake(bb)
                self._rouse(nm, bb, bool(v0 or v1))
                zr = self.zi['R', key[0], key[1]]
                if zv0[zr] or zv[zr]: self.wake(lb); self.wake(ub)
            if hook: hook(self, t)
            if rec and n % rec == 0:
                self.frames.append((t, d.qpos.copy())); self.zlog.append((zv.copy(), [b[0] for b in bel], [self.hubs[h]['mode'] for h in 'DBA'], [G['state'] for G in self.gates.values()], self.dropped))
            for s in range(ns):
                u = s / ns; wv = (zv0 + (zv - zv0) * u) * p.wheel_scale
                for (nm, key, lo, up, bv, bq, bb, lb, ub), (v0, v1) in zip(self.ex, bel):
                    v = wv[self.zi['R', key[0], key[1]]]
                    d.qvel[lo] = v / R_LOW; d.qvel[up] = -v / R_UP; d.qvel[bv] = v0 + (v1 - v0) * u; d.qpos[bq] = 0
                if len(acts): traction(body, d.xpos, d.xmat, d.cvel, d.subtree_com, m.body_rootid, d.xfrc_applied, self.wp, self.wt, wv[self.wz], N, self.hx, p.card_l / 2, p.c_wheel, 300.0, .15, self.air_c, p.z_felt, self.zt, p.k_wheel, p.dt)
                d.qpos[self.fq] += np.clip(-self.dropped * p.card_t - d.qpos[self.fq], -.05 * p.dt, .05 * p.dt); d.qvel[self.fv] = 0      # the floor sinks with the stack
                mujoco.mj_step(m, d)
            gone = [c for c in getattr(self, 'old', []) if c not in acts]
            for c in gone: d.xfrc_applied[self.cb[c]] = 0
            self.old = list(acts)
            for c, T in self.tr.items():
                g = T['legs'][-1]
                if g[1]['key'][1] == 'disc' and not T.get('in') and t > g[0] + g[1]['T'] + .06: T['in'] = True; self.dropped += 1; self.wake(m.body('box_floor').id)
            if d.warning[mujoco.mjtWarning.mjWARN_BADQACC].number: raise RuntimeError(f'unstable at {t}')

    def _dir(self, zone, c):
        """Turning direction of a zone for the card that holds it, from the card's place on its path."""
        T = self.tr[c]; g = T['legs'][max(T['k'], 0)][1]; s = T.get('sr', 0.0); best = (9, 1.0)
        for z, sg, a, b in self._mk(g['key']):
            if z == zone: best = min(best, (max(a - s, s - b, 0), sg))
        return best[1]

    def _odo(self, c, zv0, zv):
        """Encoder speed of the zone that holds the card centre."""
        T = self.tr[c]; g = T['legs'][T['k']][1]; s = T['est']; best = None
        for z, sg, a, b in self._mk(g['key']):
            if a <= s <= b: q = abs(s - (a + b) / 2); best = min(best or (9, 0), (q, sg * (zv0[self.zi[z]] + zv[self.zi[z]]) / 2))
        return best[1] if best else np.interp(s, g['s'], g['v'])

    def _mk(self, key):
        c = self.__dict__.setdefault('_mc', {})
        if key not in c: c[key] = [(r, st, a, b) for r, st, a, b in net.marks(self.p, key) if isinstance(st, float)]
        return c[key]
