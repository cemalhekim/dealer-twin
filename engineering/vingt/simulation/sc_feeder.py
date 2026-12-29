
"""Replay the recorded cleanup motion on layouts with split hands (MuJoCo). Usage: split_cleanup.py <repo> <case> [seed]
case: base | comma list of split seats, optional /n = cards per split hand (default 2)"""
import sys, math, json, time, os
import numpy as np
sys.path.insert(0, sys.argv[1]); case = sys.argv[2]; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
import physics.round_plan as rp
seats = {s: [2] for s in range(7)}; seats[1] = [3]; seats[2] = [3]
for s in range(7):
    if case != 'base' and str(s+1) in case.split('/')[0].split(','): seats[s] = [int((case+'/2').split('/')[1])]*2
for q in os.environ.get('HITS', '').split(): seats[int(q[0])-1][0] = int(q[2])      # e.g. HITS='1:6 7:5'
NDEAL = int(os.environ.get('DEALER', 3)); n = sum(map(sum, seats.values())) + NDEAL
rp.N_CARDS = n; rp.SHOE_ORDER = (rp.SHOE_ORDER*3)[:n]
import physics.scene as sc
import physics.run_scenario as rs
import os
FAN = os.environ.get('FAN', 'all'); STEP = float(os.environ.get('STEP', '.015'))
D = 0.120/0.62
ch = {}
for s in range(7): ch[s] = 0 if len(seats[s]) == 1 else 1 if s == 0 or ch[s-1] == 1 else -1
def pos(s, hand, k):
    if FAN == 'all' or FAN == 'split' and len(seats[s]) > 1:          # flat fan: every card on the same radius
        x, y, a = sc.spot_card(s, 0); q = STEP*k
        x += q*math.cos(a); y += q*math.sin(a)
        d = D*hand*ch[s]; return x*math.cos(d) + y*math.sin(d), -x*math.sin(d) + y*math.cos(d), a - d
    x, y, a = sc.spot_card(s, min(k, 1))
    if k > 1: x += .020*(k-1)*math.cos(a); y += .020*(k-1)*math.sin(a)
    d = D*hand*ch[s]; return x*math.cos(d) + y*math.sin(d), -x*math.sin(d) + y*math.cos(d), a - d
rng = np.random.default_rng(seed); j = (lambda s: rng.normal(0, s)) if seed else (lambda s: 0.)
cards = []
for s, hands in seats.items():
    for h, cnt in enumerate(hands):
        for k in range(cnt): x, y, a = pos(s, h, k); cards.append((x+j(.0015), y+j(.0015), .0003*(k+.5)+.0002*k, a+j(.02), True))
ROW = [.0508065-.033*k for k in range(NDEAL)]
if os.environ.get('DROW') == 'reveal': ROW = ([.1099, .040, -.0302] + [-.0302-.033*k for k in range(1, 9)])[:NDEAL]     # where the cards lie after the on-felt reveal
for k in range(NDEAL): cards.append((ROW[k]+j(.0015), .41955+j(.0015), .0003*(k+.5)+.0002*k, j(.02), True))      # dealer row of the current layout
names = [q[0] for q in sc.shoe_cards()]; assert len(names) == len(cards) == n, (len(names), n)
st = rs.lip_to_tool((.18, .42), 0.)
S = rs.Script((st[0], st[1], .20, 0.)); S.set('scoop', .87); S.set('pad', rs.P_UP); S.wait(.4)
import os
rs.ARC_R = float(os.environ.get('ARCR', '.62'))
import inspect                                   # the dealer pass: where it ends, and how early the scoop tilts back before braking
code = inspect.getsource(rs.build_cleanup)
for a, b in (('0.180, -0.250', "0.180, " + os.environ.get('XEND', f'{-.300-.033*max(0, NDEAL-3):.3f}')), ('t1 + t_dec - 0.04)', 't1 + t_dec - ' + os.environ.get('LEAD', '0.08') + ')')):
    assert code.count(a) == 1; code = code.replace(a, b)
if os.environ.get('GSTOP', '1') == '1':            # hold-down roller rests while the arm brakes and crosses over: its back side can lift a seated card out
    k = 'S.set("scoop", 0.0, 0.10, at=S.t - 0.10)'; q = [l for l in code.splitlines() if 'S.set("scoop", TILT, 0.10, at=t1' in l][0]; assert code.count(k) == 1
    code = code.replace(k, k + '; S.set("guide", -250.0, 0.06, at=S.t - 0.06)').replace(q, q + '; S.set("guide", 0.0, 0.04, at=t1 + t_dec + ' + os.environ.get('GAT', '0.0') + ')')
exec(code, rs.__dict__)
rs.RUN_OUT = float(os.environ.get('RUNOUT', '.40'))        # m of straight run-out at sweep speed before braking
marks = dict(release=[], flips=[], cleanup_start=S.t); rs.build_cleanup(S, marks)
MODE = os.environ.get('MODE', '')
t4 = marks['arc'][1]; go = marks['gate_open']
def retime(name, pred, new):
    q = S.ctrl[name]; k = next(k for k, v in enumerate(q) if pred(v)); q[k] = new(q[k]); q.sort(key=lambda v: v[0])
if 'K' in MODE:      # rollers keep turning until just before the gate opens
    for mot in ('roller', 'guide', 'feeder'): retime(mot, lambda v: v[3] == 0. and v[0] > t4 - .01, lambda v: (go-.10, go-.02, *v[2:]))
if 'L' in MODE:      # plate lifts while the scoop is still tilted back, so late cards slide down onto the seat
    retime('press_lift', lambda v: v[3] == .012, lambda v: (t4+.10, t4+.14, *v[2:]))
if 'T' in MODE:      # stay tilted while the gate opens
    q = S.ctrl['scoop']; q[:] = [v for v in q if not (t4 < v[0] < go and v[3] == 0.)]
# tabletop feeder as solid boxes, sizes from engineering/tabletop/views.js (local x runs towards the players, pocket at x = 136 mm)
FX = [(0,0,4,389,93,8), (-140,0,102,101,78,188), (45,0,42,274,79,84), (161,0,23,46,72,42)]     # base, magazine, buffer and turn cassette with cover, pickup bed
A = math.radians(38); U = (math.sin(A), math.cos(A)); O = (.020-.136*U[0], .250-.136*U[1])
g = ''.join(f'<geom name="fd{i}" class="hard" type="box" pos="{O[0]+x/1000*U[0]-y/1000*U[1]:.5f} {O[1]+x/1000*U[1]+y/1000*U[0]:.5f} {z/1000}" size="{a/2000} {b/2000} {c/2000}" euler="0 0 {math.radians(52)}"/>' for i, (x,y,z,a,b,c) in enumerate(FX))
build = rs.build_mjcf; rs.build_mjcf = lambda: build().replace('</worldbody>', g + '</worldbody>', 1)
import mujoco
near = {}; tick = [0]
def probe(M, d, s):
    tick[0] += 1
    if tick[0] % 20: return
    if not near.get('ids'):
        root = M.body('tool').id
        def under(b):
            while b and b != root: b = M.body_parentid[b]
            return b == root
        near['ids'] = ([M.geom(f'fd{i}').id for i in range(len(FX))], [q for q in range(M.ngeom) if under(M.geom_bodyid[q])]); near['min'] = {}
    F, T = near['ids']
    for f in F:
        for q in T:
            v = mujoco.mj_geomDistance(M, d, f, q, .3, None)
            if v < near['min'].get(f, (9,))[0]: near['min'][f] = (round(v, 4), M.geom(q).name, round(d.time-marks['cleanup_start'], 2), [round(float(e), 3) for e in d.geom_xpos[q]])
t0 = time.time(); stop = marks['dump'] + .25
r = rs.run(script=(S, marks), init_cards=dict(zip(names, cards)), t_stop=stop, fps=50, probe=probe)
bx, by = sc.BIN['pos']; w, l = sc.BIN['inner']
def inside(p): return abs(p[0]-bx) < w/2 and abs(p[1]-by) < l/2 and p[2] < sc.BIN['top']
idx = [i for i, _ in enumerate(cards)]
off = len(r['frames'][0]['b']) - n
cnt = [(f['t'], sum(inside(f['b'][off+i]) for i in idx)) for f in r['frames']]
last = next((t for t, c in cnt if c == n), None)
missing = [(names[i], [round(v, 3) for v in r['frames'][-1]['b'][off+i][:3]]) for i in idx if not inside(r['frames'][-1]['b'][off+i])]
print(json.dumps(dict(case=case, seed=seed, cards=n, in_box=cnt[-1][1], all_in_s=last and round(last-marks['cleanup_start'], 2), dump_s=round(marks['dump']-marks['cleanup_start'], 2), missing=missing, wall=round(time.time()-t0))))
print('  feeder clearance (m, tool part, s after start, where):', list(near['min'].values()))
