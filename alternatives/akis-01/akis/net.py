"""Card paths, transport wheels, zones. Everything the planner and the physics share."""
import math
from functools import lru_cache
import numpy as np
from .params import P, DEG, ramp_shape

DS = 0.0005


class Path:
    """Poly-line of the card centre: position, tangent, tag. s = 0 at the start."""
    def __init__(self, pts, vmax):
        self.p = np.array(pts); d = np.diff(self.p, axis=0); L = np.linalg.norm(d, axis=1)
        k = np.concatenate([[True], L > 1e-9]); self.p = self.p[k]; self.vm = np.array(vmax)[k]
        d = np.diff(self.p, axis=0); L = np.linalg.norm(d, axis=1)
        self.s = np.concatenate([[0], np.cumsum(L)]); self.L = self.s[-1]
        t = d / L[:, None]; self.t = np.vstack([t, t[-1]])

    def at(self, s): return np.array([np.interp(s, self.s, self.p[:, k]) for k in range(3)])


def line(a, b, v):
    n = max(2, int(math.dist(a, b) / DS) + 1); u = np.linspace(0, 1, n)[:, None]
    return [np.array(a) + (np.array(b) - np.array(a)) * u, np.full(n, v)]


def arc(x, z, y, h, R, dang, v):
    """From (x, z) with heading h (0 = +x, up positive), turning by dang on radius R."""
    n = max(2, int(abs(dang) * R / DS) + 1); g = math.copysign(1, dang)
    cx, cz = x - g * R * math.sin(h), z + g * R * math.cos(h)
    a = h + np.linspace(0, dang, n)
    return [np.stack([cx + g * R * np.sin(a), np.full(n, y), cz - g * R * np.cos(a)], 1), np.full(n, v)]


def join(*parts, rev=False):
    p = np.vstack([a[0] for a in parts]); v = np.concatenate([a[1] for a in parts])
    return Path(p[::-1], v[::-1]) if rev else Path(p, v)


def ramp(p, xs, y):
    th, a, L, dx = ramp_shape(p)
    A = arc(xs, p.z0, y, 0, p.R, th, p.v_ramp)
    e = A[0][-1]
    B = arc(e[0], e[2], y, th, p.R, -(th - a), p.v_ramp)
    n = B[0][-1]
    C = line(n, (n[0] + 0.075 * math.cos(a), y, n[2] + 0.075 * math.sin(a)), p.v_ramp)
    return [A, B, C]


def loop(p, y):
    """Turning loop: leaves along -x, turns down and around in one sense, joins the dealer ramp from below. Ends at the ramp."""
    th = ramp_shape(p)[0]
    A = arc(p.x_loop, p.z0, y, math.pi, p.R_loop, math.pi + th, p.v_loop); e = A[0][-1]; L = p.loop_line
    return [A, line(e, (e[0] + L * math.cos(th), y, e[2] + L * math.sin(th)), p.v_loop)]


def rowy(p, row): return {'A': p.y_a, 'B': p.y_b, 'D': p.y_d}[row]


@lru_cache(None)
def paths(p: P):
    """Named legs. H = hub of a row, S = stop left of a split, N = path end with the card out on the belt."""
    o = {}; z, xh = p.z0, p.x_hub
    ys = dict(shoe=p.y_shoe, W=p.y_wait, D=p.y_d, B=p.y_b, A=p.y_a, disc=p.y_disc)
    for a in ys:
        for b in ys:
            if a != b: o[a, b] = join(line((xh, ys[a], z), (xh, ys[b], z), p.v_line))
    for row in 'AB':
        y = rowy(p, row)
        for s in range(7):
            j = s - 3; xs = xh + j * p.pitch
            up = [line((xs, y, z), (xs + p.split, y, z), p.v_line)] + ramp(p, xs + p.split, y)
            if j >= 0:
                q = [line((xh, y, z), (xs + p.split, y, z), p.v_line)] + ramp(p, xs + p.split, y)
                o[row, s, 'up'] = join(*q); o[row, s, 'down'] = join(*q, rev=True)
            else:
                o[row, s, 'over'] = join(line((xh, y, z), (xs, y, z), p.v_line))
                o[row, s, 'back'] = join(line((xs, y, z), (xh, y, z), p.v_line))
                o[row, s, 'up'] = join(*up); o[row, s, 'down'] = join(*up, rev=True)
    y = p.y_d; xs = xh + p.split; R = ramp(p, xs, y)
    o['D', 'up'] = join(line((xh, y, z), (xs, y, z), p.v_line), *R)
    o['D', 'down'] = join(line((xh, y, z), (xs, y, z), p.v_line), *R, rev=True)
    lp = loop(p, y)
    turn = [line((xh, y, z), (p.x_loop, y, z), p.v_loop), *lp, *R[1:]]
    o['D', 'turn'] = join(*turn)                                     # hub -> loop -> ramp: arrives face down
    down = join(line((p.x_loop, y, z), (xs, y, z), p.v_loop), *R, rev=True)
    o['D', 'reveal'] = Path(np.vstack([down.p] + [a[0] for a in turn[1:]]), np.concatenate([down.vm] + [a[1] for a in turn[1:]]))
    return o


@lru_cache(None)
def wheels(p: P):
    """Transport nips: position, direction, zone, crossing (or -1) and crossing mode. Two wheels each, 52 mm apart."""
    W = []
    z, xh = p.z0, p.x_hub
    def add(x, y, zz, t, zone, hub=None, mode=None): W.append(dict(x=x, y=y, z=zz, t=t, zone=zone, hub=hub, mode=mode))
    th, a, L, dx = ramp_shape(p)
    def ramp_nip(row, s, xs):
        q = join(*ramp(p, xs, rowy(p, row))); c = q.at(0.052); k = np.searchsorted(q.s, 0.052)
        add(c[0], c[1], c[2], tuple(q.t[k]), ('R', row, s))
    for row in 'AB':
        y = rowy(p, row)
        for j in range(-3, 4):
            for off in (-0.108, -0.060, -0.012, 0.036, 0.084):
                if j == 3 and off > 0.05: continue
                if j == -3 and off < -0.07: continue
                hub = j == 0 and off == -0.012
                add(xh + j * p.pitch + off, y, z, (1, 0, 0), (row, j), row if hub else None, 'x' if hub else None)
            ramp_nip(row, j + 3, xh + j * p.pitch + p.split)
    y = p.y_d
    for off, zn in ((p.x_loop - xh + .004, 'Dl'), (-0.012, 'Dh'), (0.036, 'Dh')):
        hub = off == -0.012; add(xh + off, y, z, (1, 0, 0), ('D', zn), 'D' if hub else None, 'x' if hub else None)
    ramp_nip('D', 7, xh + p.split)
    lp = join(*loop(p, y)); n = round(lp.L / .051)
    for i in range(1, n):
        f = i * lp.L / n - .004; c = lp.at(f); k = np.searchsorted(lp.s, f); add(c[0], y, c[2], tuple(lp.t[k]), ('D', 'loop'))
    for yy, zn, hub in ((.170, 'T0', None), (.205, 'T1', None), (.262, 'T1', None), (.312, 'T2', None), (p.y_d - .020, 'T2', 'D'), (p.y_d + .020, 'T2', 'D'), (.437, 'T2', None),
                        (p.y_b - .020, 'T3', 'B'), (p.y_b + .020, 'T3', 'B'), (p.y_a - .020, 'T4', 'A'), (p.y_a + .020, 'T4', 'A'), (.692, 'T5', None)):
        add(xh, yy, z, (0, 1, 0), ('T', zn), hub, 'y' if hub else None)
    return W


@lru_cache(None)
def exits(p: P):
    """Exit nips: (row, seat, x, y)."""
    return [(r, s, p.nip_x(s), rowy(p, r)) for r in 'AB' for s in range(7)] + [('D', 7, p.nip_x(7), p.y_d)]


@lru_cache(None)
def marks(p: P, key):
    """Where a path meets nips, crossings and gates: list of (resource, state, s_in, s_out) for the card centre."""
    q = paths(p)[key]; out = []
    trunk = isinstance(key[1], str) and key[0] in ('shoe', 'W', 'D', 'B', 'A') and key[1] in ('shoe', 'W', 'D', 'B', 'A', 'disc') and not (key[0] == 'D' and key[1] in ('up', 'down'))
    half = (p.card_l if trunk else p.card_w) / 2 + 0.002
    nips = [(np.array([w['x'], w['y'], w['z']]), np.array(w['t']), w['zone']) for w in wheels(p)]
    nips += [(np.array([x, y, p.z_nip]), np.array([math.cos(p.exit_deg * DEG), 0, math.sin(p.exit_deg * DEG)]), ('R', r, s)) for r, s, x, y in exits(p)]
    for c, t, zone in nips:
        # path may start or end inside the nip, so extend the test to the card length beyond both ends
        d = np.linalg.norm(q.p - c, axis=1); near = d < 0.0012
        cand = []
        if near.any():
            idx = np.nonzero(near)[0]; cuts = np.split(idx, np.nonzero(np.diff(idx) > 40)[0] + 1)
            for g in cuts: k = g[np.argmin(d[g])]; cand.append((q.s[k], q.t[k] @ t))
        for e, sg in ((0, -1), (-1, 1)):
            v = c - q.p[e]; al = v @ (q.t[e] * sg)
            if 0.0012 < al < half and np.linalg.norm(v - al * q.t[e] * sg) < 0.0012: cand.append((q.s[e] + sg * al, q.t[e] @ t))
        for s, g in cand:
            if abs(g) > 0.9: out.append((zone, 1.0 if g > 0 else -1.0, s - half, s + half))
    if trunk:
        lo, hi = sorted((q.p[0, 1], q.p[-1, 1]))
        for r in 'DBA':
            y = rowy(p, r); c = abs(y - q.p[0, 1]) * (1 if (q.p[-1, 1] - q.p[0, 1]) * (y - q.p[0, 1]) >= 0 else -1); out.append((('H', r), 'y', c - half - .046, c + half + .046))
    else:
        r = key[0]; h = 0.034 + half
        if key[1:] == ('reveal',) or key[1:] == ('turn',):
            c = [q.s[k] for k in np.nonzero(np.abs(q.p[:, 0] - p.x_hub) < .0003)[0] if abs(q.p[k, 2] - p.z0) < .001]
        else: c = [q.s[np.argmin(np.abs(q.p[:, 0] - p.x_hub) + 10 * np.abs(q.p[:, 2] - p.z0))]] if np.abs(q.p[:, 0] - p.x_hub).min() < .001 else []
        for s in c: out.append((('H', r), 'x', s - h, s + h))
        if r != 'D':
            for s in range(7):
                xs = p.x_hub + (s - 3) * p.pitch + p.split + .0125
                on = np.nonzero((np.abs(q.p[:, 0] - xs) < .0125 + half) & (q.p[:, 2] < p.z0 + .012 + half))[0]
                if not len(on): continue
                goes = s == key[1] and key[2] in ('up', 'down')
                lo, hi = (q.s[on[0]], q.s[on[-1]])
                out.append((('G', r, s), 'ramp' if goes else 'flat', lo, hi))
        else:
            sm = p.R * ramp_shape(p)[0]; g0 = .032                          # merge of loop and ramp: a flap in the lower ramp wall
            if key[1] in ('up', 'down', 'reveal'):
                c = (xs_ := p.split) + sm if key[1] == 'up' else (join(*ramp(p, 0, 0)).L - sm); e = 1 if key[1] == 'up' else -1
                lo, hi = sorted((c, c - e * g0)); out.append((('G', 'D', 7), 'ramp', lo - half, hi + half))
            if key[1] in ('turn', 'reveal'):
                c = q.L - (join(*ramp(p, 0, 0)).L - sm); out.append((('G', 'D', 7), 'chute', c - g0 - half, c + half))
    return out


def profile(p, path, v0=0.0, v1=0.0, acc=None, vcap=None):
    """Fastest speed over the path. Returns arrays s, v, t."""
    acc = acc or p.acc
    s = np.arange(0, path.L, DS); s = np.append(s, path.L) if path.L - s[-1] > 1e-6 else s
    v = np.interp(s, path.s, path.vm)
    if vcap is not None: v = np.minimum(v, vcap(s))
    v[0] = min(v[0], v0); v[-1] = min(v[-1], v1); ds = np.diff(s)
    # soft start: finite slope through the first and last cells is handled by v^2 = 2 a s
    for k in range(1, len(s)): v[k] = min(v[k], math.sqrt(v[k - 1] ** 2 + 2 * acc * ds[k - 1]))
    for k in range(len(s) - 2, -1, -1): v[k] = min(v[k], math.sqrt(v[k + 1] ** 2 + 2 * acc * ds[k]))
    t = np.concatenate([[0], np.cumsum(2 * ds / np.maximum(v[1:] + v[:-1], 1e-9))])
    return s, v, t
