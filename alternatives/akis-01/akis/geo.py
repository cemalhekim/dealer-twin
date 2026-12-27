"""Machine geometry for the viewer, from the same functions as the physics model."""
import json
import numpy as np
from .params import P
from . import net


def geometry(p=P()):
    W = net.wheels(p); Z = []
    for w in W:
        if w['zone'] not in Z: Z.append(w['zone'])
    r = net.join(*net.ramp(p, 0, 0)); l = net.join(*net.loop(p, 0)); k = r.s < r.L - .080
    f = lambda q, m: [[round(float(a), 5), round(float(b), 5), round(float(c), 4), round(float(d), 4)] for a, b, c, d in np.column_stack([q.p[m][:, (0, 2)], q.t[m][:, (0, 2)]])[::6]]
    return dict(wheels=[[round(float(w['x']), 5), w['y'], round(float(w['z']), 5), *[round(float(a), 4) for a in w['t']], Z.index(w['zone']), 'DBA'.index(w['hub']) if w['hub'] else -1, w['mode']] for w in W],
                exits=[[a, s, round(float(x), 5), y, Z.index(('R', a, s))] for a, s, x, y in net.exits(p)], zones=[list(map(str, z)) for z in Z], ramp=f(r, k), loop=f(l, l.s > -1),
                xh=p.x_hub, pitch=p.pitch, split=p.split, z0=p.z0, ya=p.y_a, yb=p.y_b, yd=p.y_d, ydisc=p.y_disc, yshoe=p.y_shoe, x_loop=float(p.x_loop), gap=p.gap, gapl=p.gap_loop)


if __name__ == '__main__': json.dump(geometry(), open('out/geo.json', 'w'))
