"""Smallest distance between the wrist tool (with the folded or working scoop) and the feeder over the whole round. Stores it in the recording as meta.gaps. Usage: clearance.py <dealer-twin checkout> <round.json>"""
import json, math, sys
import mujoco, numpy as np
sys.path.insert(0, sys.argv[1])
import physics.scene as sc
A = math.radians(38); U = (math.sin(A), math.cos(A)); O = (.020-.136*U[0], .250-.136*U[1])
FX = dict(base=(0,0,4,389,93,8), magazine=(-140,0,102,101,78,188), hood=(1,0,47,186,92,82), pocket=(138,0,21,94,72,42))          # the covers as drawn in the viewer
g = ''.join(f'<geom name="{n}" class="hard" type="box" pos="{O[0]+x/1000*U[0]-y/1000*U[1]:.5f} {O[1]+x/1000*U[1]+y/1000*U[0]:.5f} {z/1000}" size="{a/2000} {b/2000} {c/2000}" euler="0 0 {math.radians(52)}"/>' for n, (x,y,z,a,b,c) in FX.items())
M = mujoco.MjModel.from_xml_string(sc.build_mjcf().replace('</worldbody>', g + '</worldbody>', 1)); d = mujoco.MjData(M); mujoco.mj_forward(M, d)
D = json.load(open(sys.argv[2])); tr = D["meta"]["tracked"]; parts = [p for p in ("tool", "pad", "scoop", "roller", "guide", "feeder", "presser", "trapdoor") if p in tr]
ids = [(p, i) for p in parts for i in range(M.ngeom) if M.body(M.geom_bodyid[i]).name == p]; fd = {n: M.geom(n).id for n in FX}
loc = {i: (M.geom_pos[i].copy(), M.geom_quat[i].copy()) for _, i in ids}; best = {}
R, S, q = np.zeros(9), np.zeros(9), np.zeros(4)
for f in D["frames"][::2]:
    for p, i in ids:
        b = np.array(f["b"][tr.index(p)]); mujoco.mju_quat2Mat(R, b[3:]); mujoco.mju_mulQuat(q, b[3:], loc[i][1]); mujoco.mju_quat2Mat(S, q)
        d.geom_xpos[i] = b[:3] + R.reshape(3, 3) @ loc[i][0]; d.geom_xmat[i] = S
        for n, k in fd.items():
            if p == "pad" and n == "pocket": continue                                                                                 # the cup picks the card there
            v = mujoco.mj_geomDistance(M, d, k, i, .3, None)
            if v < best.get(n, (9,))[0]: best[n] = (round(v, 4), M.geom(i).name or p, f["t"], [round(float(x), 3) for x in d.geom_xpos[i]])
for n, v in best.items(): print(n, v)
D["meta"]["gaps"] = {n: v[0] for n, v in best.items()}
open(sys.argv[2], "w").write(json.dumps(D, separators=(",", ":")))
