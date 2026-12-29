"""Flat fan (every card of a hand on the same radius, 15 mm apart, each new card towards seat 7): room, deal clock, extra cards, split.
Usage: flat_motion.py <repo root>. Same robot model as engineering/tabletop/clock.py."""
import sys, math
from itertools import combinations
sys.path.insert(0, sys.argv[1] + '/engineering/tabletop')
import clock as c
from shapely.geometry import box
from shapely.affinity import rotate, translate
m = c.model; D = .120/.62; STEP = .015; old = c.target
def side(s, split, ch): return 1 if s == 0 or (s-1 in split and ch[s-1] == 1) else -1
def pos(s, h, k, sd=1):
    x, y, a = c.spot_card(s, 0); q = STEP*k
    x += q*math.cos(a); y += q*math.sin(a); d = D*h*sd
    return x*math.cos(d) + y*math.sin(d), -x*math.sin(d) + y*math.cos(d), a - d
def poly(s, h, n, sd=1):
    p = None
    for k in range(n):
        x, y, a = pos(s, h, k, sd); q = translate(rotate(box(-.0315, -.044, .0315, .044), a, use_radians=True), x, y); p = q if p is None else p.union(q)
    return p
b = box(.45-.065, .035-.080, .45+.065, .035+.080)
for n in (2, 3, 4):
    P = {(s, h, sd): poly(s, h, n, sd) for s in range(7) for h, sd in ((0, 1), (1, 1), (1, -1))}; gap = bx = 1
    for q in range(1, 8):
        for split in combinations(range(7), q):
            ch = {}
            for s in split: ch[s] = side(s, split, ch)
            hs = [P[s, 0, 1] for s in range(7)] + [P[s, 1, ch[s]] for s in split]
            g = min(a.distance(e) for a, e in combinations(hs, 2))
            if g < gap: gap, at = g, split
            bx = min([bx] + [a.distance(b) for a in hs])
    print(f'{n} cards per hand, 127 split combinations: smallest gap {gap*1000:.1f} mm (seats {[s+1 for s in at]}), to discard box {bx*1000:.1f} mm')
c.target = lambda s, k: old(s, k) if s == 7 else pos(s, 0, k)
for case in ((3, 380, 20, 10), (3, 400, 20, 10), (2.5, 380, 20, 10)):
    rows = list(c.scan(*case)); w = max(rows, key=lambda r: r[5]); print('deal', case, 'worst', w[5], 'seats', w[4], 'opening', rows[-1][6], 'over 650:', sum(r[5] >= 650 for r in rows))
    kg = case[0]; r = m.robot(kg, base=-.10); home = (*m.PICK, -m.FEED*m.DEG); L = lambda a, e: max(125, m.leg(r, a, e)); ov = 10+case[2]+m.LEAD+m.REST+case[3]
    opts = lambda g: [(*g[:2], g[2]+h) for h in (0, math.pi, -math.pi)]
    ex = [(10+case[2]+m.LEAD+max(125, m.best(r, home, pos(s, 0, k))[0])+m.REST+case[3], s+1, k+1) for s in range(7) for k in range(2, 6)]
    bb = [(L((*pos(s, 0, k-1)[:2], m.best(r, home, pos(s, 0, k-1))[1]), home) + ov + max(125, m.best(r, home, pos(s, 0, k))[0]), s+1, k+1) for s in range(7) for k in range(2, 6)]
    print('  extra cards 3-6, command to release, cup waiting at the pocket: worst', max(ex), '| without any pause at the same seat: worst', max(bb), 'over 650:', [q for q in bb if q[0] >= 650])
    for s in range(7):
        res = []
        for sd in ((1,) if s == 0 else (-1, 1)):
            for w0 in opts(pos(s, 1, 0, sd)):
                for w1 in opts(pos(s, 0, 1)):
                    for w2 in opts(pos(s, 1, 1, sd)):
                        x1 = L(w0, home)+ov+L(home, w1)                     # the arm, not the feeder, sets the pace
                        x2 = L(w1, home)+ov+L(home, w2); res.append((sd, max(x1, x2), x1, x2, w0))
        for sd in ((1,) if s == 0 else (-1, 1)):
            v = min(q[1:4] for q in res if q[0] == sd)
            # card move: cup starts at the pocket, takes the pair's top card to the second place
            g = pos(s, 0, 1); t, w = m.best(r, home, g); mv = max(125, t)+10+case[2]+m.LEAD+L((*g[:2], w), (*pos(s, 1, 0, sd)[:2], w - D*sd))+m.REST+case[3]
            print(f'  split seat {s+1} side {sd:+d}: moved {mv}, new cards {v[1]} / {v[2]} ms, total {mv+v[1]+v[2]}')
