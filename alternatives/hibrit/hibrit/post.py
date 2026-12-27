"""Clearance of the dock post, its two beams and the shoe holders to the moving ring and head, in every recording."""
import json, base64
import numpy as np
D = np.pi/180; C = np.array([-.126, -.168])
def rect(c, t, w, h, n=25):
    a, b = np.meshgrid(np.linspace(-w/2, w/2, n), np.linspace(-h/2, h/2, n)); a, b = a.ravel(), b.ravel(); return np.c_[c[0]+a*np.cos(t)-b*np.sin(t), c[1]+a*np.sin(t)+b*np.cos(t)]
parts = [('kolon', rect(C, 0, .028, .034), True)]
for a in (-128, -154):
    t = -a*D; w = lambda x, y: np.array([x*np.cos(t)-y*np.sin(t), x*np.sin(t)+y*np.cos(t)]); e = w(.030, .362); d = e - C
    parts += [(f'kol {a}', rect((e+C)/2, np.arctan2(d[1], d[0]), np.hypot(*d), .024, 60), False), (f'tutucu {a}', rect(w(.030, .372), t, .040, .063), False)]
for n in ('shoe', 'round', 'full', 'split'):
    r = json.load(open(f'out/rec_{n}.json')); A = np.frombuffer(base64.b64decode(r['arm']), '<f4').reshape(-1, r['armw']); q1, q2, yaw = A[:, 0], A[:, 1], A[:, 2]; X = .45*np.cos(q1)+.4*np.cos(q1+q2); Y = -.13+.45*np.sin(q1)+.4*np.sin(q1+q2)
    for name, W, full in parts:
        m = 9
        for i in range(len(A)):
            d = W - [X[i], Y[i]]; c, s = np.cos(yaw[i]), np.sin(yaw[i]); x = d[:, 0]*c-d[:, 1]*s; y = d[:, 0]*s+d[:, 1]*c
            x1 = .078 if 'tutucu' not in name else -.037      # beside the holder is only the shoe itself, which it grips
            g = [np.hypot(np.maximum(np.maximum(-.078-x, x-x1), 0), np.maximum(abs(y)-.05, 0))] + [np.hypot(x-a, y-b)-.0065 for a, b in ((-.092, .045), (-.092, -.045), (-.05, .098), (-.05, -.098))]
            if full: R = np.hypot(x, y); ang = abs(np.arctan2(y, -x)); g += [np.where(ang <= 105*D, abs(R-.1865), 9), np.where(x <= 0, np.maximum(R-.1865, 0), 9)]
            m = min(m, np.min(g))
        print(n, name, round(m*1e3, 1), 'mm', flush=True)
