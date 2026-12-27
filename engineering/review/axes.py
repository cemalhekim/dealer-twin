"""Offline TS2-80 joint and payload audit. Run from repository root.

.venv/bin/python engineering/review/axes.py [--folder out/h02]
No replay is generated. H01 is re-solved from its original XY and yaw.
"""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import numpy as np
import mujoco as mj

ROOT = Path(__file__).resolve().parents[2]
HYBRID = ROOT / "alternatives/hibrit"
sys.path.insert(0, str(HYBRID))
from hibrit import cell
from orbit.model import SHOE_T, SHOE_Z

LINKS = (.380, .420)
BASE = complex(0, -.130)
ZERO = np.deg2rad(155)
SPEED = np.array([550, 700, 2100, 2500])
CASES = ("round", "full", "shoe", "split")


def flange_mass(finger=True):
    """Use MuJoCo principal inertias in the assembled, centred posture."""
    model = cell.build(cell.P(), 1, spare=True, finger=finger)
    d = mj.MjData(model)
    j = model.joint("shoe").qposadr[0]
    d.qpos[j:j+3] = [SHOE_T, 0, SHOE_Z]
    mj.mj_forward(model, d)
    origin = d.xpos[model.body("head").id]
    groups = {}
    for i in range(1, model.nbody):
        node = model.body(i)
        if node.name in ("shoe", "carriage"):
            name = node.name
        else:
            ancestor = i
            while ancestor and ancestor != model.body("head").id:
                ancestor = model.body_parentid[ancestor]
            if not ancestor:
                continue
            name = node.name if node.name in ("blade", "finger", "head") else "rollers"
        offset = d.xipos[i] - origin
        mass = node.mass[0]
        rot = d.ximat[i].reshape(3, 3)
        inertia = (rot[2]**2 @ node.inertia) + mass*(offset[:2] @ offset[:2])
        groups.setdefault(name, np.zeros(5))
        groups[name] += np.r_[mass, inertia, mass*offset]
    return groups


def fk(q1, q2, links):
    return BASE + np.exp(1j*q1) * (links[0] + links[1]*np.exp(1j*q2))


def ik(xy):
    a, b = LINKS
    r = abs(xy-BASE)
    cosine = (r*r - a*a - b*b)/(2*a*b)
    if np.any(abs(cosine) > 1+1e-8):
        raise ValueError(f"Outside physical links: {r.min()}..{r.max()} m")
    q2 = -np.arccos(np.clip(cosine, -1, 1))
    q1 = np.unwrap(np.angle((xy-BASE) / (a + b*np.exp(1j*q2))*np.exp(-1j*ZERO))) + ZERO
    assert np.max(abs(fk(q1, q2, LINKS) - xy)) < 1e-8
    return q1, q2


def torque(q1, q2, fps, payload, reference=False):
    """Independent 2R point load proxy. Not a Stäubli torque rating."""
    a, b = LINKS
    m = payload + 1.0  # shaft
    A, B, C = 1.03 + (9+m)*a*a, .45 + m*b*b, (9*.18+m*b)*a
    at = lambda q: (q[2:]-q[:-2]) * fps/2
    # The reference code takes centred gradients twice. Its 2 ms stencil
    # must not silently replace the native 5 ms spacing in the replay.
    def acc(q):
        if reference:
            return np.gradient(np.gradient(q)*fps)[1:-1]*fps
        return np.diff(q, n=2)*fps**2
    v, w = at(q1), at(q2)
    u, z = acc(q1), acc(q2)
    c, h = C*np.cos(q2[1:-1]), C*np.sin(q2[1:-1])
    t1 = (A+B+2*c)*u + (B+c)*z - h*w*(2*v+w)
    t2 = (B+c)*u + (B+.35)*z + h*v*v
    return np.c_[t1, t2]


def proxy():
    # Reconstruct the reference load envelope using a 2 kg, 150 ms half-cycle.
    t = np.linspace(0, 1, 151)
    s = .3*(t**3*(10 - 15*t + 6*t*t) - .5)
    loads = [torque(*ik(BASE + 1j*r + s*direction), 1000, 2., True)[2:-2]
             for r in (.40, .475, .55) for direction in (1, 1j)]
    return .8*np.max(abs(np.concatenate(loads)), axis=0)


def inspect(path, original=False):
    data = path.read_bytes()
    rec = json.loads(data)
    fps = rec["fps"]
    q = np.frombuffer(base64.b64decode(rec["arm"]), "<f4").astype(float)
    q = q.reshape(rec["n"], rec["armw"])
    assert np.isfinite(q).all() and fps == 200 and q.shape[1] >= 7
    a, b, cw, z = q[:, :4].T
    if np.max(abs(np.diff(q[:, :3], axis=0))) > np.pi:
        raise ValueError(f"Playback interpolates a jump over 180 degrees in {path}")
    xy = fk(a, b, (.45, .40) if original else LINKS)
    q1, q2 = ik(xy)
    if not original:
        np.testing.assert_allclose(q1, a, atol=1e-7)
        np.testing.assert_allclose(q2, b, atol=1e-7)
    wrist = np.unwrap(-cw - q1 - q2)
    axes = np.c_[np.rad2deg(q1-ZERO), np.rad2deg(q2), z*1000, np.rad2deg(wrist)]
    v = abs(np.diff(axes, axis=0))*fps
    r = abs(xy-BASE)*1000
    speeds = v.max(axis=0)
    # Position checks require centred attachment of the 200 mm linear stroke.
    # +/-500 for J4 is conditional. Also check a conservative +/-180 window.
    position = (r.min() >= 178 and r.max() <= 800 and abs(axes[:,0]).max() <= 180
                and abs(axes[:,1]).max() <= 155 and np.ptp(axes[:,2]) <= 200
                and abs(axes[:,3]).max() <= 180)
    limits = proxy()
    ratios = [np.max(abs(torque(q1,q2,fps,m)),axis=0)/limits for m in (2.562, 2.9, 3.162)]
    # Recompute after 2:1 decimation, neither is a measured shaft torque.
    coarse = np.max(abs(torque(q1[::2],q2[::2],fps/2,2.9)),axis=0)/limits
    print("2.9 kg, 100 Hz proxy", coarse.round(4))
    print(path.name, len(q), hashlib.sha256(data).hexdigest()[:12])
    print("r [mm]", round(r.min(),3), round(r.max(),3), "J1/J2/J3/J4 min,max",
          axes.min(0).round(3), axes.max(0).round(3))
    print("speeds", speeds.round(3), "peak times [s]", v.argmax(0)/fps)
    print("ratio at 2.562/2.9/3.162 kg", np.array(ratios).round(4).tolist(),
          "peak samples [s]", (abs(torque(q1,q2,fps,2.9)).argmax(0)+1)/fps)
    print("position", bool(position), "catalog speed", bool(np.all(speeds <= SPEED)),
          "design 90%", bool(np.all(speeds <= .9*SPEED)))
    # Ring outer radius in the viewer (186.5+2.4 mm), compare with actual box corners.
    radius = max(.1889, np.hypot(.1885, .1865*np.tan(np.deg2rad(105)/20)+.0003))
    # Circular bound covering the original 190 mm square base, including its rear projection.
    clearance = r.min()-1000*(radius+np.hypot(.095,.095))
    print("minimum XY disk clearance to viewer base [mm]", round(clearance,3))
    print("J4 drift [deg]", round(axes[-1,3]-axes[0,3],4))
    return bool(position and clearance > 0 and np.all(speeds <= SPEED)), bool(
        np.all(speeds <= .9*SPEED) and np.all(ratios[1] <= 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT/"out/h02")
    parser.add_argument("--strict", action="store_true", help="Also fail on 90% speed or 80% reference torque envelope exceedance at 2.9 kg.")
    options = parser.parse_args()
    masses = flange_mass()
    for part, v in masses.items():
        print(part, v[:2].round(7))
    for include in (False, True):
        total = sum(v for k,v in masses.items() if include or k != "carriage")
        print("carriage", include, "kg, kg m², COM [mm]", total[:2], total[2:]*1000/total[0])
        if total[0] > 8.4 or total[1] > .1:
            sys.exit("Model mass or inertia exceeds catalogue bounds")
    print("derived reference [Nm]", proxy())
    ok = []
    for original, folder in [(True, HYBRID/"out"), (False, options.folder)]:
        print("H01 cartesian replay → TS2" if original else "H02 TS2")
        for case in CASES:
            ok.append(inspect(folder/f"rec_{case}.json", original))
    if not all(k for k, _ in ok):
        sys.exit("A sampled position, estimated base clearance or catalogue speed bound failed")
    if options.strict and not all(s for _,s in ok):
        sys.exit("Internal speed or torque screen failed")
