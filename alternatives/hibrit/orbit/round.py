"""One complete seven seat round in a single uninterrupted physics run."""
import json, math, sys, time
import numpy as np
from .params import P, DEG
from .motion import Path
from .cell import Cell

# Same shoe order as the earlier designs, so the times can be compared.
SHOE = "Ts 5h 6c Ad Kh 9d Qc 6d 8h 3d 5c Ks 7c Qs Jd Tc Jh Td 3s".split()
UP, HOLE = 7, 15


def slot(p, seat, k):
    """Card centre (radius, azimuth) for the k-th card of a hand. Seat 7 is the dealer."""
    if seat < 7:
        r = p.seat_r + k * p.fan_r
        return r, p.seat_deg[seat] * DEG + k * p.fan_t / p.seat_r
    s = p.dealer_s[0] if k == 0 else p.dealer_s[1] - max(0, k - 2) * 0.022
    return math.hypot(s, p.dealer_r), math.atan2(s, p.dealer_r)


def total(cards):
    v = [11 if c[0] == 'A' else 10 if c[0] in 'TJQK' else int(c[0]) for c in cards]
    s, a = sum(v), v.count(11)
    while s > 21 and a: s -= 10; a -= 1
    return s


def plan(p: P, react=0.7, sweep_T=2.6):
    """Builds the motion reference, the feed list and the event schedule."""
    lays, ev, ph = [], [], []
    wait_phi = lambda seat: slot(p, seat, 0)[1] - 30 * DEG
    pa = Path(p, wait_phi(0), p.seat_r - 0.02)
    pa.wait(0.5)
    ph.append((pa.t, 'deal', 'Dağıtım'))
    i = 0
    def lay(seat, k, up, req=None, kind='initial'):
        nonlocal i
        rc, f = slot(p, seat, k)
        v = p.v_lay if seat < 7 else p.v_lay_dealer
        # neighbouring seats: keep the arm at constant speed, no stop and no sprint
        tmin = 0.0
        if kind == 'initial' and 0 < seat < 7: tmin = (23 * DEG * rc - 0.046) / v
        tz = pa.lay(rc, f, up, v, tmin=tmin, theta=None if seat < 7 else 0.0)
        lays.append(dict(i=i, seat=seat, k=k, up=up, tz=tz, v=v, r=rc, phi=f, kind=kind, req=req, release=tz + 0.034 / v))
        i += 1
    t_start = pa.t
    for lap in range(2):
        for s in range(7): lay(s, lap, True, t_start if i == 0 else None)
        lay(7, lap, lap == 0)
    hands = {s: [s, s + 8] for s in range(7)}
    # players: seat 2 hits, seat 3 doubles
    for seat, k, what in ((1, 2, 'Kart ister'), (2, 2, 'İkiye katlar')):
        pa.goto(wait_phi(seat), p.park_r)
        pa.wait(react)
        ph.append((pa.t, 'hit', f'{seat+1}. oyuncu: {what}'))
        hands[seat].append(i)
        lay(seat, k, True, pa.t, 'demand')
    # reveal
    pa.goto(-48 * DEG, p.park_r)
    pa.wait(react)
    t_rev = pa.t
    ph.append((t_rev, 'reveal', 'Kapalı kart açılır'))
    ev.append((t_rev, 'reveal'))
    pa.wait(0.30)
    ph.append((pa.t, 'draw', 'Krupiye kart çeker'))
    lay(7, 2, True, pa.t, 'dealer')
    pa.goto(-60 * DEG, p.park_r)
    pa.wait(react)
    # clearing
    t_c = pa.t
    ph.append((t_c, 'clear', 'Masa toplanır'))
    pa.goto(-92 * DEG, p.park_r)
    ev.append((pa.t - 0.10, 'blade', -0.010))
    pa.wait(0.03)
    t_s = pa.t
    pa.goto((p.slot_deg + 2.0) * DEG, p.park_r, tmin=sweep_T)
    t_e = pa.t
    ph.append((t_e, 'empty', 'Kartlar kanalda'))
    pa.wait(0.15)
    ev.append((pa.t, 'blade', 0.035))
    pa.wait(0.12)
    pa.goto(wait_phi(0), p.seat_r - 0.02)
    pa.wait(0.2)
    return dict(path=pa, lays=lays, events=ev, phases=ph, hands=hands, t_start=t_start, t_reveal=t_rev, t_clear=t_c, t_sweep=t_s, t_end_sweep=t_e)


# Opaque panels around the card, head frame: (fixed axis, value, range of the next axis, range of the axis after that).
# Lower shell, the cover over the throat, and the opaque front of the shoe. The viewer draws the same parts.
PANELS = [(1, y, (.008, .078), (-.074, .088)) for y in (-.052, .052)] + [
    (1, .052, (.077, .150), (-.074, -.020)), (1, -.052, (.077, .150), (-.074, -.038)),      # cover; its dealer side stops short, the shoe leaves that way
    (1, -.0545, (.078, .150), (-.045, -.020)), (1, -.047, (.078, .146), (-.035, -.020)),     # flange and side of the shoe close the slit
    (0, -.074, (-.052, .052), (P().rear_edge, .150)), (0, .088, (-.052, .052), (.008, .078)), (0, -.020, (-.0545, .052), (.078, .150)),
    (2, .150, (-.074, -.020), (-.0545, .052)), (2, .078, (-.020, .088), (-.052, .052))]
CAMS = np.array([(R * math.sin(a), R * math.cos(a), z) for a in np.radians([-80, -69, -46, -23, 0, 23, 46, 69, 80]) for R, z in ((1.25, .30), (1.35, .50), (1.5, .80), (1.8, 1.4))] + [(0, .5, 1.6)])


def exposed(c, i, shell=True):
    """Can any player or studio camera see a face-side point of card i?"""
    d = c.d
    H, Rh = d.xpos[c.head], d.xmat[c.head].reshape(3, 3)
    for b in c.cb[i]:
        Rb = d.xmat[b].reshape(3, 3); n = Rb[:, 2]
        for y in (-.036, 0, .036):                                   # index corners and centre
            x = d.xpos[b] + Rb[:, 1] * y
            v = CAMS - x
            v = v[(v @ n) / np.linalg.norm(v, axis=1) > 0.02]
            if not len(v): continue
            if not shell: return True
            o, w = (x - H) @ Rh, v @ Rh
            hit = np.zeros(len(v), bool)
            for ax, val, r1, r2 in PANELS:
                with np.errstate(divide='ignore', invalid='ignore'): s = (val - o[ax]) / w[:, ax]
                q = o + w * np.where(np.isfinite(s), s, -1)[:, None]
                a, e = (ax + 1) % 3, (ax + 2) % 3
                hit |= (s > 0) & (s < 1) & (q[:, a] >= r1[0]) & (q[:, a] <= r1[1]) & (q[:, e] >= r2[0]) & (q[:, e] <= r2[1])
            if (~hit).any(): return True
    return False


def run(p: P, rec=None, verbose=True, react=0.7, sweep_T=2.6, **ck):
    pl = plan(p, react, sweep_T)
    pa = pl['path']
    c = Cell(p, 19, **ck)
    c.init(pa.array())
    c.at(0.05, c.prime, 0)
    for l in pl['lays']:
        l['t0'] = c.feed(l['i'], l['tz'], l['v'], l['up'])
        if l['i'] < 18: c.at(l['t0'] + 0.066 / l['v'] + 0.030, c.prime, l['i'] + 1)
    A = c.act
    def setc(n, v): c.d.ctrl[A[n]] = v
    for e in pl['events']:
        if e[1] == 'blade': c.at(e[0], setc, 'blade', e[2])
        if e[1] == 'reveal':
            t = e[0]
            c.at(t, setc, 'vac', 1.0)
            n = 240
            for q in range(n + 1):
                x = q / n; c.at(t + 0.015 + q * .001, setc, 'paddle', math.pi * (10*x**3 - 15*x**4 + 6*x**5))
            c.at(t + 0.300, setc, 'vac', 0.0)
            for q in range(181):
                x = q / 180; c.at(t + 0.315 + q * .001, setc, 'paddle', math.pi * (1 - (10*x**3 - 15*x**4 + 6*x**5)))
    N = 19
    tr = []
    owner = np.full(c.m.ngeom, -1)
    for i in range(N):
        for b in c.cb[i]: owner[c.m.body_geomadr[b]] = i
    tool = np.array([c.m.body_rootid[c.m.geom_bodyid[g]] == c.m.body('rotor').id for g in range(c.m.ngeom)])
    rel_t = np.array([l['release'] for l in pl['lays']])
    b = pl['lays'][HOLE - 1]; t_prime = b['t0'] + 0.066 / b['v'] + 0.031
    touched, seen, bare = set(), [], []
    def hook(c, t):
        if t < pl['t_clear'] and c.d.ncon:
            g = c.d.contact.geom
            for a, b in ((0, 1), (1, 0)):
                k = owner[g[:, b]]
                bad = tool[g[:, a]] & (k >= 0) & (t > rel_t[k] + .03)
                touched.update(k[bad].tolist())
        h = pl['lays'][HOLE]
        if t_prime < t < h['release'] + .15 or (h['release'] < t < pl['t_reveal'] and int(round(t * 1000)) % 10 == 0):      # from leaving the shoe until the reveal
            if exposed(c, HOLE): seen.append(t)
            if exposed(c, HOLE, shell=False): bare.append(t)          # control: the same check with the shell taken off
        if int(round(t * 1000)) % 2 == 0: tr.append((t, c.d.xpos[c.cb].astype(np.float32).copy(), c.d.xmat[c.cb[:, 3], 8].copy()))
    w = time.time()
    c.run(pa.t, rec=rec, hook=hook)
    wall = time.time() - w
    T = np.array([a[0] for a in tr]); X = np.array([a[1] for a in tr]); NZ = np.array([a[2] for a in tr])      # time, card, segment, xyz
    log = np.array(c.log)
    at = lambda t: int(np.searchsorted(T, t))
    # pose just before the sweep starts
    out = []
    snap = {}
    for l in pl['lays']:
        i = l['i']
        nxt = min([m['t0'] for m in pl['lays'] if m['seat'] == l['seat'] and m['k'] == l['k'] + 1] + [pl['t_reveal'] if i == HOLE else 1e9, pl['t_clear']])
        a, b = at(l['t0']), at(nxt) - 1
        fin = X[b, i]
        far = np.abs(X[a:b, i] - fin).reshape(b - a, -1).max(1) > 1e-3
        l['rest'] = float(T[a + (np.nonzero(far)[0][-1] + 1 if far.any() else 0)])
        e2 = at(pl['t_clear']) - 1
        fin = X[e2, i]
        ctr = fin.mean(0); d = fin[-1] - fin[0]
        rc, f = l['r'], l['phi']
        if i == HOLE: f = math.atan2(-p.dealer_s[1], p.dealer_r)
        er, et = np.array([math.sin(f), math.cos(f)]), np.array([math.cos(f), -math.sin(f)])
        tgt = rc * er if i != HOLE else np.array([-p.dealer_s[1], p.dealer_r])
        if l['seat'] == 7: er, et = np.array([0, 1.]), np.array([1., 0])
        l['err_t'], l['err_r'] = float((ctr[:2] - tgt) @ et * 1e3), float((ctr[:2] - tgt) @ er * 1e3)
        ang = math.degrees(math.atan2(d[:2] @ er, d[:2] @ et))
        l['yaw'] = float((ang + 90) % 180 - 90)
        l['z'] = float(ctr[2] * 1e3)
        k2 = at(pl['t_reveal']) - 1 if i == HOLE else e2
        l['nz'] = float(NZ[k2, i])
        l['slip'] = float(c.slip.get(i, 0))
    pl['faces_ok'] = all((l['nz'] > .99) if l['i'] != HOLE else (l['nz'] < -.99) for l in pl['lays']) and bool(NZ[at(pl['t_clear']) - 1, HOLE] > .99)
    # sweep: when is every card below the table
    low = X[:, :, :, 2].max((1, 2)) < -0.005
    k = at(pl['t_sweep'])
    good = np.nonzero(low[k:])[0]
    t_clear = float(T[k + good[0]]) if len(good) else None
    left = int((X[-1, :, :, 2].max(1) > -0.005).sum())
    rel = [l['release'] for l in pl['lays']]; rest = [l['rest'] for l in pl['lays']]
    m = dict(first=rest[0] - pl['t_start'], gaps_release=np.diff(rel[:16]).tolist(), gaps_rest=np.diff(rest[:16]).tolist(),
             deal16=rest[15] - pl['t_start'], demand=[l['rest'] - l['req'] for l in pl['lays'][16:]],
             reveal=None, clear=(t_clear - pl['t_clear']) if t_clear else None, cycle_ready=pa.t - 0.2 - pl['t_clear'], left=left,
             tau_max=float(np.abs(log[:, 1]).max()), tau_rms=float(np.sqrt((log[:, 1] ** 2).mean())), f_max=float(np.abs(log[:, 2]).max()),
             track_t=float(np.abs((log[:, 3] - log[:, 4]) * log[:, 5]).max() * 1e3), om_max=float(np.abs(log[:, 7]).max()),
             v_head=float(np.abs(log[:, 7] * log[:, 5]).max()), v_tip=float(np.abs(log[:, 7]).max() * 0.803), psi_tau=float(np.abs(log[:, 11]).max()), wall=wall, T=pa.t,
             err=[max(abs(l['err_t']), abs(l['err_r'])) for l in pl['lays']], yaw=[l['yaw'] for l in pl['lays']])
    hz = X[at(pl['t_reveal']):, HOLE]
    kk = at(pl['t_reveal'])
    fin = X[at(pl['t_clear']) - 1, HOLE]
    far = np.abs(X[kk:at(pl['t_clear']) - 1, HOLE] - fin).reshape(at(pl['t_clear']) - 1 - kk, -1).max(1) > 1e-3
    m['touched'], m['hole_seen'], m['hole_seen_bare'] = sorted(touched), len(seen), len(bare)
    m['reveal'] = float(T[kk + (np.nonzero(far)[0][-1] + 1 if far.any() else 0)] - pl['t_reveal'])
    if verbose:
        for l in pl['lays']: print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in l.items()})
        for a, b in m.items(): print(a, np.round(b, 3) if b is not None else None)
        print(pl['phases'])
    return c, pl, m, (T, X)


if __name__ == '__main__':
    import pickle
    c, pl, m, tr = run(P())
    pickle.dump((c.p, {k: v for k, v in pl.items() if k != 'path'}, m, tr, np.array(c.log)), open('/tmp/run.pkl', 'wb'))
