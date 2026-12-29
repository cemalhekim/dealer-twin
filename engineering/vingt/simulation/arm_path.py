"""Can the TS2-80 (base of the current layout, 3 kg tool) follow the recorded cleanup path? Usage: arm_path.py <repo root>"""
import sys, math, numpy as np
root = sys.argv[1]; sys.path[:0] = [root, root+'/engineering/tabletop']
import clock as c, physics.run_scenario as rs
m = c.model; R = m.R; p = m.robot(3, base=-.10)
rs.ARC_R = .62; rs.RUN_OUT = .40
st = rs.lip_to_tool((.18, .42), 0.); S = rs.Script((st[0], st[1], .20, 0.)); S.wait(.4)
marks = dict(release=[], flips=[], cleanup_start=S.t)
import inspect; code = inspect.getsource(rs.build_cleanup).replace('0.180, -0.250', '0.180, -0.300').replace('t1 + t_dec - 0.04)', 't1 + t_dec - 0.08)'); exec(code, rs.__dict__)
rs.build_cleanup(S, marks)
h = .004; T = np.arange(marks['cleanup_start']+.33, marks['dump'], h); X = np.array([S.tool_at(t)[:4] for t in T])
reach = np.hypot(X[:, 0], X[:, 1]+.10); print('reach max %.3f min %.3f m (limit .80)' % (reach.max(), reach.min()))
for e in (-1, 1):
    q = np.unwrap(np.array([R.ik(p, x, y, e) for x, y in X[:, :2]]), axis=0); w = np.unwrap(X[:, 3]); q4 = w-q[:, 0]-q[:, 1]
    k = np.ones(9)/9; D = lambda a: np.gradient(np.convolve(np.pad(a, 4, 'edge'), k, 'valid'), h)
    v1, v2, v4 = D(q[:, 0]), D(q[:, 1]), D(q4); a1, a2, a4 = D(v1), D(v2), D(v4); t1, t2 = R.torque(p, q[:, 1], v1, v2, a1, a2); L1, L2 = R.limits(p)
    f = dict(T1=abs(t1)/L1, T2=abs(t2)/L2, A4=abs(a4)/(p.acc4*p.acc_scale), V1=abs(v1)/(p.use*p.q1d), V2=abs(v2)/(p.use*p.q2d), V4=abs(v4)/(p.use*p.q4d))
    print('elbow', e, {n: (round(float(a[5:-5].max()), 2), 'at %.2f s' % (T[5+a[5:-5].argmax()]-marks['cleanup_start'])) for n, a in f.items()}, 'q1 %.0f..%.0f q2 %.0f..%.0f' % tuple(np.degrees([q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()])))
print({k: round(v-marks['cleanup_start'], 2) for k, v in marks.items() if isinstance(v, float)}, 'arc', [round(v-marks['cleanup_start'], 2) for v in marks['arc']])
