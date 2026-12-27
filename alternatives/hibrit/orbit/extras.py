"""Shoe change and split, both in the torque driven physics model."""
import math, json
import numpy as np, mujoco
from .params import P, DEG
from .motion import Path
from .cell import Cell
from .model import SHOE_T, SHOE_Z
from .round import slot


def shoe_change(p: P = P(), rec=None, latch=0.20, verify=0.25):
    a, b = (x * DEG for x in p.dock_deg); r_on, r_off = p.dock_r
    pa = Path(p, 85 * DEG, 0.40); pa.wait(0.2)
    t0 = pa.t
    pa.goto(a, r_on + p.dock_pull); pa.goto(a, r_on); pa.wait(0.05); t_a = pa.t
    pa.wait(latch); pa.goto(a, r_off); pa.goto(b, r_off); pa.goto(b, r_on)
    pa.wait(0.05); t_b = pa.t
    pa.wait(latch); pa.wait(verify)
    pa.goto(b, r_on + p.dock_pull)
    t_p = pa.t
    # first card of the new shoe is fed and laid as proof at the discard side
    f = -99 * DEG
    pa.goto(b + 5 * DEG, 0.62)
    tz = pa.lay(p.seat_r, slot(p, 0, 0)[1], True)
    pa.goto(slot(p, 0, 0)[1] + 25 * DEG, 0.62); pa.wait(0.2)
    c = Cell(p, 1, spare=True)
    c.m.opt.enableflags &= ~int(mujoco.mjtEnableBit.mjENBL_SLEEP)
    c.init(pa.array())
    j = c.m.joint('shoe2').qposadr[0]
    e_r, e_t = np.array([math.sin(b), math.cos(b)]), np.array([math.cos(b), -math.sin(b)])
    xy = r_on * e_r + SHOE_T * e_t
    c.d.qpos[j:j + 3] = [*xy, SHOE_Z]; c.d.qpos[j + 3:j + 7] = [math.cos(-b / 2), 0, 0, math.sin(-b / 2)]
    mujoco.mj_forward(c.m, c.d)
    c.attach('shoe2', 'world')
    gap = {}
    def rel(eq):
        R = c.d.xmat[c.head].reshape(3, 3); x = R.T @ (c.d.xpos[c.m.body(eq).id] - c.d.xpos[c.head]) - [SHOE_T, 0, SHOE_Z]
        return float(np.linalg.norm(x) * 1e3)
    def drop(): c.attach('shoe', 'world'); c.shoe_on = False
    def take(): gap['dock'] = rel('shoe2'); c.attach('shoe2', 'head'); c.shoe_on = True
    c.at(t_a + latch * .7, drop); c.at(t_b + latch * .7, take)
    c.at(t_p, c.prime, 0); tf = c.feed(0, tz, p.v_lay)
    c.run(pa.t, rec=rec)
    x, R = c.card_pose(0)
    rc, fi = slot(p, 0, 0)
    err = float(np.linalg.norm(x[:2] - rc * np.array([math.sin(fi), math.cos(fi)])) * 1e3)
    return c, dict(total=t_p + 0.10 - t0, first_card=tz + 0.10 - t0, dock_error=gap['dock'], card_err=err, face=float(R[2, 2]),
                   left_shoe=rel('shoe') > 100, tau=float(max(abs(l[1]) for l in c.log)), t0=t0, t_a=t_a, t_b=t_b, t_p=t_p)


def split(p: P = P(), seat=3, rec=None, dx=0.092):
    pa = Path(p, slot(p, seat, 0)[1] - 30 * DEG, p.seat_r - .02); pa.wait(.1)
    c = Cell(p, 4, finger=True)
    c.at(.02, c.prime, 0)
    L = []
    def lay(i, r, f, tmin=0.0):
        tz = pa.lay(r, f, True, tmin=tmin); L.append((i, tz, r, f))
        t0 = c.feed(i, tz, p.v_lay)
        if i < 3: c.at(t0 + .066 / p.v_lay + .030, c.prime, i + 1)
        return tz
    r0, f0 = slot(p, seat, 0); r1, f1 = slot(p, seat, 1)
    lay(0, r0, f0); pa.goto(f0 - 25 * DEG, r0 - .02); lay(1, r1, f1)
    pa.goto(f1 - 25 * DEG, p.park_r); pa.wait(.4)
    t_req = pa.t
    w = pa.ik(r1, f1, 0.0, -0.105, f1)
    pa.goto(w[0], w[1], psi=w[2])
    A = c.act
    def fin(v): c.d.ctrl[A['finger']] = v
    c.at(pa.t - .05, fin, -.002); pa.wait(.06)
    df = dx / r0
    pa.goto(w[0] + df, w[1], psi=w[2], tmin=.28)
    pa.wait(.02); c.at(pa.t, fin, .035); pa.wait(.05); t_done = pa.t
    # move the second hand to the first-card radius is not needed: each hand gets its next card on top
    fb = f1 + df
    pa.goto(f0 - 20 * DEG, r0 - .02)
    lay(2, r0 + p.fan_r, f0 + p.fan_t / r0); 
    lay(3, r1 + p.fan_r, fb + p.fan_t / r0)
    pa.goto(fb + 30 * DEG, r0 - .02); pa.wait(.3)
    c.init(pa.array())
    c.d.qpos[c.m.joint('finger').qposadr[0]] = .035; mujoco.mj_forward(c.m, c.d)
    snap = {}
    c.run(pa.t, rec=rec, hook=lambda c, t: snap.__setitem__('m', [c.card_pose(k)[0].copy() for k in (0, 1)]) if abs(t - t_done) < 6e-4 else None)
    tgt = [(r0, f0), (r1, fb), (r0 + p.fan_r, f0 + p.fan_t / r0), (r1 + p.fan_r, fb + p.fan_t / r0)]
    err = []; yaw = []
    for i, (r, f) in enumerate(tgt):
        x, R = c.card_pose(i); err.append(float(np.linalg.norm(x[:2] - r * np.array([math.sin(f), math.cos(f)])) * 1e3))
        yaw.append(math.degrees(math.atan2(R[1, 0], R[0, 0]) + f))
    return c, dict(separate=t_done - t_req, both_dealt=L[3][1] + .1 - t_req, err=err, yaw=yaw, faces=[float(c.card_pose(i)[1][2, 2]) for i in range(4)], t_req=t_req, t_done=t_done)


if __name__ == '__main__':
    r = {'shoe': shoe_change()[1], 'split': split()[1]}
    print(json.dumps(r, indent=1)); json.dump(r, open('out/extras.json', 'w'), indent=1)
