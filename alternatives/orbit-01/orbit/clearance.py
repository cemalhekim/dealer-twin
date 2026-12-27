"""Do the machine parts hit each other? Plan view distance between every pair of parts that share a height band,
for every second recorded frame (100 per second). Part sizes are the ones drawn in the viewer.
Parts in different height bands are not compared; the smallest height gaps by design are 1 mm (lower shell under the shoe),
4 mm (shoe under the wrist plate) and 5 mm (carriage under the arm)."""
import base64, json, math, sys
import numpy as np
from shapely.geometry import box, Point, Polygon, LineString
from shapely.affinity import rotate, translate
from .params import P, DEG
from .model import LIP_L, LIP_RI, LIP_RO

p = P()
f32 = lambda s: np.frombuffer(base64.b64decode(s), '<f4')
rect = lambda t0, t1, r0, r1: box(t0, r0, t1, r1)
arc = lambda R, a0, a1: LineString([(R * math.sin(a0 + (a1 - a0) * k / 24), R * math.cos(a0 + (a1 - a0) * k / 24)) for k in range(25)]).buffer(.0015)
# name: (shape in the frame of the part, z from, z to)
HEAD = {'başlık gövdesi': (rect(-.074, .088, -.052, .052), .006, .078), 'başlık motorları': (rect(-.074, -.019, -.082, .082), .010, .072), 'okuyucu örtüsü': (rect(-.074, -.038, -.052, .052).union(rect(-.074, -.020, .0508, .052)), .078, .150), 'başlık üst bağlantısı': (rect(-.074, .030, -.052, .052), .150, .166)}
SHOE_P = rect(-.035, .095, -.047, .047).union(rect(-.045, -.020, -.0555, -.0535)).union(rect(-.022, -.020, -.055, -.047))
SHOE = {'hazne': (SHOE_P, .078, .146)}
FINGER = {'parmak': (rect(-.111, -.099, -.030, .030), 0, .127)}
LIPS = [arc(LIP_RO, math.asin(.118 / LIP_RO), math.asin((.118 + LIP_L) / LIP_RO)), arc(LIP_RI, math.asin(.118 / LIP_RI), math.asin(.118 / LIP_RI) + LIP_L / .53)]
BLADE = {'süpürge': (rect(.1165, .1195, .33, .71).union(LIPS[0]).union(LIPS[1]), 0, .025)}
RODS = {'süpürge kızağı': (Point(.118, .60).buffer(.0035).union(Point(.118, .69).buffer(.0035)), .025, .205)}
ARM = {'kol': (Polygon([(-.045, -.123), (.045, -.123), (.029, .803), (-.029, .803)]), .191, .243)}
FIX = {'ana motor': (Point(0, 0).buffer(.112), 0, .115)}
for n, a in zip('AB', p.dock_deg):
    g = rect(.005, .055, .300, .335), rect(.005, .055, .335, .447)
    FIX[f'yuva {n} direği'] = (rotate(g[0], -a, origin=(0, 0)), 0, .135); FIX[f'yuva {n} kolu'] = (rotate(g[1], -a, origin=(0, 0)), .085, .135)


def check(rec, step=1, finger=False):
    A = f32(rec['arm']).reshape(rec['n'], -1); best = {}
    shoes = [f32(rec[k]).reshape(-1, 7) for k in ('shoe', 'shoe2')] if 'shoe' in rec else None
    def put(k, d, t):
        if d < best.get(k, (9,))[0]: best[k] = (d, t)
    for i in range(0, rec['n'], step):
        phi, r, psi, zb = map(float, A[i, :4]); t = i / rec['fps']
        head = lambda s: rotate(translate(rotate(s, -psi, origin=(0, 0), use_radians=True), 0, r), 0)
        w = lambda s: rotate(s, -phi, origin=(0, 0), use_radians=True)
        H = {'araba': (w(translate(rect(-.035, .035, -.0425, .0425), 0, r)), .172, .186)} | {k: (w(head(s)), a, b) for k, (s, a, b) in {**HEAD, **(FINGER if finger else {})}.items()}
        S = {}
        if shoes:
            for n, q in zip(('hazne A', 'hazne B'), shoes):
                x, y = q[i, :2]; th = 2 * math.atan2(q[i, 6], q[i, 3])
                S[n] = (translate(rotate(translate(SHOE_P, -.030, 0), th, origin=(0, 0), use_radians=True), x, y), .078, .146)
        else: S['hazne A'] = (w(head(SHOE['hazne'][0])), .078, .146); 
        B = {k: (w(s), a + zb if k == 'süpürge' else a, b + zb) for k, (s, a, b) in {**BLADE, **RODS}.items()}
        L = {'kol': (w(ARM['kol'][0]), *ARM['kol'][1:])}
        groups = [(H, B), (H, FIX), (B, FIX), (S, B), (L, FIX), (S, FIX), (H, S)]
        for G1, G2 in groups:
            for a, (s, z0, z1) in G1.items():
                for b, (u, y0, y1) in G2.items():
                    if min(z1, y1) - max(z0, y0) <= 0: continue
                    if a.startswith('hazne') and b.endswith('kolu') and (not shoes or np.ptp(shoes[a.endswith('B')][max(0, i - 3):i + 4, :2], 0).max() < 1e-4 or s.distance(u) < .021): continue        # docking: the dovetail joins them
                    put((a, b), s.distance(u), t)
    return best


if __name__ == '__main__':
    out = {}
    for k in ('round', 'shoe', 'split', 'full'):
        try: rec = json.load(open(f'out/rec_{k}.json'))
        except FileNotFoundError: continue
        b = check(rec, 2, finger=k == 'split'); out[k] = [(a, c, round(d * 1e3, 1), round(t, 2)) for (a, c), (d, t) in sorted(b.items(), key=lambda x: x[1][0])[:8]]
        print(k, out[k])
    json.dump(out, open('out/clearance.json', 'w'), ensure_ascii=False)
