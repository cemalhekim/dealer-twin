"""Can tumbling or a sloped funnel turn loose cards into one squared, face-up deck? Rigid cards, MuJoCo.
drum: closed rectangular drum (inside 120 x 110 mm, 110 mm long) turns about its long axis, then stops on a flat side.
chute: shaken 40 deg funnel, 440 mm wide at the top, with a lid; it ends in a 95 x 70 mm pocket (chute) or a 68 x 95 mm pocket (chute68). Cards enter face up at random angles."""
import sys, json, math, time
from pathlib import Path
from multiprocessing import Pool
import numpy as np, mujoco as mj
W, L, T, M = .063, .088, .0003, .0018
CARD = '<body name="c{i}" pos="{p}" quat="{q}"><freejoint/><geom type="box" size=".0315 .044 .00015" mass="0.0018" friction="{mu} .0001 .00001"/></body>'
HEAD = '<mujoco><option timestep=".0005" integrator="implicitfast" cone="elliptic" impratio="3"/><size memory="200M"/><default><geom solref=".002 1" solimp=".95 .99 .0002" friction="{mu} .0001 .00001"/></default><worldbody>'
f = lambda *v: " ".join(f"{x:.6f}" for x in v)

def drum(mu, n, rng):
    a, b, l, w = .060, .055, .055, .004
    s = '<body name="d"><joint name="d" type="hinge" axis="0 1 0" armature="1"/>'
    for sx in (-1, 1): s += f'<geom type="box" size="{w} {l} {b+2*w}" pos="{f(sx*(a+w),0,0)}"/><geom type="box" size="{a+2*w} {l} {w}" pos="{f(0,0,sx*(b+w))}"/><geom type="box" size="{a+2*w} {w} {b+2*w}" pos="{f(0,sx*(l+w),0)}"/>'
    s += '</body>'
    for i in range(n): s += CARD.format(i=i, mu=mu, p=f(rng.uniform(-.002, .002), 0, -.05 + i*.0008), q=f(*(lambda a: (math.cos(a/2), 0, 0, math.sin(a/2)))(rng.uniform(-math.pi/2, math.pi/2))))
    return HEAD.format(mu=mu) + s + '</worldbody><actuator><velocity name="d" joint="d" kv="200"/></actuator></mujoco>'

def chute(mu, n, rng, half=.0475, dep=.070):
    # slope frame: +x down the slope. Built flat, gravity is tilted by 40 deg.
    s = '<body name="d"><joint name="d" type="slide" axis="0 1 0" armature="5"/><geom type="box" size=".30 .25 .005" pos="0 0 -.005"/>'
    x0, x1, h0, h1 = -.12, .14, .220, half
    for sy in (-1, 1):
        dx, dy = x1-x0, h1-h0; ln = math.hypot(dx, dy); an = math.atan2(sy*dy, dx)
        s += f'<geom type="box" size="{ln/2+.002} .003 .02" pos="{f((x0+x1)/2, sy*((h0+h1)/2+.0035), .02)}" euler="0 0 {an}" friction=".15 .0001 .00001"/><geom type="box" size=".05 .003 .02" pos="{f(x1+.05, sy*(h1+.003), .02)}" friction=".15 .0001 .00001"/><geom type="box" size=".08 .003 .02" pos="{f(x0-.08, sy*(h0+.003), .02)}"/>'
    s += f'<geom type="box" size=".003 .06 .02" pos="{f(x1+dep+.003, 0, .02)}"/><geom type="box" size=".32 .25 .002" pos="0 0 .024"/></body>'
    for i in range(n): s += CARD.format(i=i, mu=mu, p=f(rng.uniform(-.22, -.13), rng.uniform(-.15, .15), .002 + i*.0006), q=f(*(lambda a: (math.cos(a/2), 0, 0, math.sin(a/2)))(rng.uniform(-math.pi/2, math.pi/2))))
    g = f(9.81*math.sin(math.radians(40)), 0, -9.81*math.cos(math.radians(40)))
    return HEAD.format(mu=mu).replace('<option ', f'<option gravity="{g}" ') + s + '</worldbody><actuator><position name="d" joint="d" kp="60000" kv="1200"/></actuator></mujoco>'

KIND = dict(drum=drum, chute=chute, chute68=lambda mu, n, rng: chute(mu, n, rng, .034, .095))
def run(a):
    kind, n, mu, seed = a; rng = np.random.default_rng(seed); m = mj.MjModel.from_xml_string(KIND[kind](mu, n, rng)); d = mj.MjData(m)
    T_, stop = (5.5, 4.0) if kind == "drum" else (4.0, 3.5); t0 = time.time(); turns = 4
    for k in range(int(T_/.0005)):
        t = d.time
        if kind == "drum": d.ctrl[0] = 2*math.pi*turns/stop if t < stop else 0.
        else: d.ctrl[0] = .003*math.sin(2*math.pi*15*t) if t < stop else 0.
        mj.mj_step(m, d)
    B = [m.body(f"c{i}").id for i in range(n)]; R = d.xmat[B].reshape(n, 3, 3); X = d.xpos[B]
    nz = R[:, 2, 2]; ax = R[:, :, 1]; o = dict(kind=kind, n=n, mu=mu, seed=seed, face_down=int((nz < -.5).sum()), standing=int((abs(nz) < .5).sum()), wall=round(time.time()-t0, 1))
    if kind == "drum":
        ang = np.degrees(np.arctan2(ax[:, 1], ax[:, 0])) % 180; dev = abs(ang - 90)
        o["aligned"] = int(((dev < 5) & (abs(nz) > .95)).sum())
    else:
        ang = np.degrees(np.arctan2(ax[:, 1], ax[:, 0])) % 180; half, dep, lng = (.034, .095, .044) if kind == "chute68" else (.0475, .070, .0315)
        dev = np.minimum(ang, 180 - ang) if kind == "chute68" else abs(ang - 90)          # which side leads
        inp = (X[:, 0] > .14 + dep - lng - .010) & (abs(X[:, 1]) < .01); o["in_pocket"] = int((inp & (dev < 5)).sum()); o["aligned"] = o["in_pocket"]; o["past_mouth"] = int((X[:, 0] > .14).sum()); o["x_mm"] = [round(float(v*1e3)) for v in np.percentile(X[:, 0], (0, 50, 100))]
    o["deck"] = o["aligned"] == n and o["face_down"] in (0, n)
    return o

if __name__ == "__main__":
    J = [(k, n, mu, s) for k in ("drum", "chute", "chute68") for n in (19, 33) for mu in (.2, .3) for s in (1, 2, 3)]
    with Pool(4) as p: R = p.map(run, J, chunksize=1)
    for r in R: print(r)
    out = Path(__file__).resolve().parents[1] / "out"; out.mkdir(exist_ok=True); (out / "tumble.json").write_text(json.dumps(R, indent=1))
