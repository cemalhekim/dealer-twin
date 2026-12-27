"""Shoe change: two magazines side by side on a linear slide. The empty one moves away from the feed throat, the full one takes its place.
Card stack as 16 slabs with friction in a magazine with 0.7 mm play per side; force-limited belt drive; then the first card is dealt."""
import json
import mujoco, numpy as np
from .params import P

SHIFT, T_LIFT, SETTLE = .115, .030, .0003      # bay distance, pick roller turned to its flat side, allowed offset of the bay at the first feed


def change(mu=.30, load=1.0, amax=12.0, vmax=0.75, play=.0007, F_max=160.0, rec=None):
    n = 16; h = .1248 * load / n; w, l = .0315, .044; mc = .749 * load / n
    slabs = ''.join(f'<body name="s{i}" pos="0 0 {h*(i+.5)+.0001*(i+1)}"><freejoint/><geom type="box" size="{w} {l} {h/2}" mass="{mc}" friction="{mu} 0.001 0.0001" condim="4"/></body>' for i in range(n))
    H = .070
    wall = lambda x, y, sx, sy: f'<geom type="box" size="{sx} {sy} {H}" pos="{x} {y} {H}" friction=".2 0 0"/>'
    xml = f'''<mujoco><option timestep=".0005" integrator="implicitfast" cone="elliptic" impratio="5"/><default><geom solref=".002 1"/></default><worldbody>
    <body name="car"><joint name="x" type="slide" axis="1 0 0" damping="6"/><geom type="box" size=".10 .05 .004" pos="{SHIFT/2} 0 -.004" mass="1.6" friction=".2 0 0"/>
    {wall(w+play+.0015, 0, .0015, l)}{wall(-w-play-.0015, 0, .0015, l)}{wall(0, l+play+.0015, w, .0015)}{wall(0, -l-play-.0015, w, .0015)}</body>{slabs}</worldbody>
    <actuator><motor joint="x"/></actuator></mujoco>'''
    m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
    for _ in range(400): d.qvel[0] = 0; d.qpos[0] = 0; mujoco.mj_step(m, d)
    M = 1.6 + .749 * load; T = 2 * max((SHIFT / amax * 5.77) ** .5 / 2, 1.875 * SHIFT / vmax / 2); x = []; t0 = d.time; tilt = 0; fm = 0
    while d.time - t0 < T + .25:                       # fifth order profile, position loop 25 Hz
        u = min(1, (d.time - t0) / T); r = SHIFT * (10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5); v = SHIFT / T * 30 * u * u * (1 - u) ** 2; a = SHIFT / T ** 2 * 60 * u * (1 - u) * (1 - 2 * u); w0 = 2 * np.pi * 25
        F = np.clip(M * (a + 1.4 * w0 * (v - d.qvel[0]) + w0 ** 2 * (r - d.qpos[0])) + 6 * v, -F_max, F_max); d.ctrl[0] = F; fm = max(fm, abs(F)); mujoco.mj_step(m, d)
        s = d.xpos[2:, 0] - d.qpos[0]; x.append((d.time - t0, d.qpos[0], np.ptp(s), abs(d.xpos[2, 0] - SHIFT))); tilt = max(tilt, np.ptp(s))
    x = np.array(x); bad = np.nonzero((np.abs(x[:, 1] - SHIFT) > SETTLE) | (np.abs(np.gradient(x[:, 1], x[:, 0])) > .02))[0]
    return dict(T_move=float(T), t_still=float(x[bad[-1] + 1, 0]), F=float(fm), shear=float(tilt * 1e3), off=float(x[-1, 3] * 1e3)), x


if __name__ == '__main__':
    R = {}
    for k, a in dict(normal={}, slippery=dict(mu=.15), rough=dict(mu=.5), halfload=dict(load=.5), weakmotor=dict(F_max=30.), loose=dict(play=.0012)).items(): R[k] = change(**a)[0]; print(k, R[k])
    json.dump(R, open('out/shoe.json', 'w'))
