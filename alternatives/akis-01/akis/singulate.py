"""Taking the bottom card out of the lying 416 card stack. x: stack direction (up in the table), -z: feed direction.
The weight of the stack (up to 7.4 N) and of the follower (3 N) is the force on the bottom card. Rigid cards, real contact."""
import itertools, math
import numpy as np, mujoco
from multiprocessing import Pool


def bench(mu_cc=.30, mu_roll=.9, force=10.4, slit=.00040, t=.0003, n=6, feeds=4, v=1.6, dt=.00005, relief=1.0, zsol=.0001):
    R = .010; H = .0315; L = .044
    cards = ''.join(f'<body name="c{i}" pos="{(i+.5)*t} 0 {H}"><joint name="x{i}" type="slide" axis="1 0 0"/><joint name="z{i}" type="slide" axis="0 0 1"/><joint name="p{i}" type="hinge" axis="0 1 0"/>'
                    f'<geom class="card" size="{t/2} {L} {H}" mass=".0018"/></body>' for i in range(n))
    T = 410 * .0003
    xml = f'''<mujoco><option timestep="{dt}" integrator="implicitfast" cone="elliptic" impratio="5"/><default><geom solref="0.0004 1" solimp=".97 .995 .0001"/>
    <default class="card"><geom type="box" friction="{mu_cc} 0 0" contype="1" conaffinity="1"/></default></default><worldbody>
    <geom name="plate" type="box" size=".002 .05 .04" pos="-.002 0 .035" friction=".2 0 0" priority="1" contype="2" conaffinity="1"/>
    <geom name="floor" solref="{zsol} 1" solimp=".99 .999 .00005" type="box" size=".08 .05 .003" pos="{slit+.08} 0 -.003" friction=".2 0 0" priority="1" contype="2" conaffinity="1"/>
    <body name="roller" pos="{-R+.00005} 0 .018"><joint name="roll" type="hinge" axis="0 1 0" armature="1e-5"/><geom type="cylinder" size="{R} .02" zaxis="0 1 0" mass=".02" friction="{mu_roll} 0 0" priority="2" contype="2" conaffinity="1"/></body>
    <body name="block" pos="{n*t+T/2} 0 {H}"><joint name="bx" type="slide" axis="1 0 0" damping="2"/><geom class="card" size="{T/2} {L} {H}" mass=".74"/></body>
    {cards}</worldbody><actuator><velocity joint="roll" kv=".02" forcerange="-.3 .3"/><motor joint="bx"/></actuator></mujoco>'''
    m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m)
    m.opt.gravity[:] = 0, 0, 0
    z = [m.joint(f'z{i}').qposadr[0] for i in range(n)]; vz = [m.joint(f'z{i}').dofadr[0] for i in range(n)]
    d.ctrl[1] = -force
    out = []; gr = m.body_geomadr[m.body('roller').id]
    for _ in range(300): mujoco.mj_step(m, d)
    ok = True; t18 = []
    for k in range(feeds):
        m.geom_contype[gr] = 2; m.geom_conaffinity[gr] = 1
        z0 = d.qpos[z].copy(); t0 = d.time; t_18 = None
        while d.time - t0 < .4:
            s = -(d.qpos[z[k]] - z0[k])
            if s < .018: d.ctrl[0] = v / R
            else:
                d.ctrl[1] = -force * relief          # follower eases off once the nip holds the card
                if t_18 is None: t_18 = d.time - t0
                d.ctrl[0] = 0; m.geom_contype[gr] = 0; m.geom_conaffinity[gr] = 0      # half-moon pick roller: its flat side now faces the stack
                d.qfrc_applied[vz[k]] = np.clip(20 * (-v - d.qvel[vz[k]]), -10, 10)
            mujoco.mj_step(m, d)
            if s > .075: break
        second = float(np.max(-(d.qpos[z][k + 1:] - z0[k + 1:]))) * 1e3 if k + 1 < n else 0
        out.append(dict(t18=t_18, second=second, done=bool(s > .075)))
        d.qfrc_applied[:] = 0
        # card has left: park it far below without contact
        g = m.body_geomadr[m.body(f'c{k}').id]; m.geom_contype[g] = 0; m.geom_conaffinity[g] = 0
        d.qvel[vz[k]] = 0; m.dof_damping[vz[k]] = 1e3
        d.ctrl[0] = 0; d.ctrl[1] = -force
        for _ in range(150): mujoco.mj_step(m, d)
    return dict(single=all(o['done'] and o['second'] < 1.5 for o in out), t18=max((o['t18'] or 9) for o in out) * 1e3, drag=max(o['second'] for o in out), runs=out)


def job(k): return k, bench(**k)


if __name__ == '__main__':
    ks = [dict(mu_cc=a, mu_roll=b, force=f, slit=s) for a in (.2, .3, .45) for b in (.6, .9) for f in (3.2, 10.4) for s in (.00036, .00040, .00045)] + [dict(slit=.00055)]
    import json
    with Pool(2) as p: r = p.map(job, ks, chunksize=1)
    for k, x in r: print(k, x['single'], round(x['t18'], 1), round(x['drag'], 2))
    print('single', sum(x['single'] for _, x in r), '/', len(r))
    json.dump([(k, {a: b for a, b in x.items() if a != 'runs'}) for k, x in r], open('out/singulate.json', 'w'))
