"""Taking the top card off the 416 card stack. x: into the stack (gravity acts along +x), z: feed direction. Rigid cards, real contact.
The lifting plate carries the stack weight and adds the pick force; it relaxes once the next roller holds the card."""
import json
import numpy as np, mujoco
from multiprocessing import Pool


def bench(mu_cc=.30, mu_roll=.9, force=4.0, slit=.00042, t=.0003, n=6, feeds=4, v=1.5, dt=.00005, relief=.2, cards_left=410):
    R, L, W = .010, .044, .0315; T = cards_left * .0003; M = .0018 * cards_left
    cards = ''.join(f'<body name="c{i}" pos="{(i+.5)*t} 0 {L}"><joint name="x{i}" type="slide" axis="1 0 0"/><joint name="z{i}" type="slide" axis="0 0 1"/><joint name="p{i}" type="hinge" axis="0 1 0"/>'
                    f'<geom class="card" size="{t/2} {W} {L}" mass=".0018"/></body>' for i in range(n))
    m = mujoco.MjModel.from_xml_string(f'''<mujoco><option timestep="{dt}" integrator="implicitfast" cone="elliptic" impratio="5" gravity="9.81 0 0"/><default><geom solref="0.0004 1" solimp=".97 .995 .0001"/>
    <default class="card"><geom type="box" friction="{mu_cc} 0 0" contype="1" conaffinity="1"/></default></default><worldbody>
    <geom type="box" size=".002 .05 .05" pos="-.002 0 .049" friction=".2 0 0" priority="1" contype="2" conaffinity="1"/>
    <geom type="box" solref=".0001 1" solimp=".99 .999 .00005" size=".08 .05 .003" pos="{slit+.08} 0 -.003" friction=".2 0 0" priority="1" contype="2" conaffinity="1"/>
    <body pos="{-R+.00005} 0 .022"><joint name="roll" type="hinge" axis="0 1 0" armature="1e-5"/><geom type="cylinder" size="{R} .02" zaxis="0 1 0" mass=".02" friction="{mu_roll} 0 0" priority="2" contype="2" conaffinity="1"/></body>
    <body pos="{n*t+T/2} 0 {L}"><joint name="bx" type="slide" axis="1 0 0" damping="2"/><geom class="card" size="{T/2} {W} {L}" mass="{M}"/></body>
    {cards}</worldbody><actuator><velocity joint="roll" kv=".02" forcerange="-.3 .3"/><motor joint="bx"/></actuator></mujoco>''')
    d = mujoco.MjData(m); z = [m.joint(f'z{i}').qposadr[0] for i in range(n)]; vz = [m.joint(f'z{i}').dofadr[0] for i in range(n)]; W0 = (M + n * .0018) * 9.81
    d.ctrl[1] = -force - W0; out = []
    for _ in range(400): mujoco.mj_step(m, d)
    for k in range(feeds):
        z0 = d.qpos[z].copy(); t0 = d.time; t18 = None; d.ctrl[1] = -force - W0
        while d.time - t0 < .4:
            s = -(d.qpos[z[k]] - z0[k])
            if s < .018: d.ctrl[0] = v / R
            else:
                if t18 is None: t18 = d.time - t0
                d.ctrl[1] = -force * relief - W0; d.ctrl[0] = 0; d.qvel[m.joint('roll').dofadr[0]] = v / R
                d.qfrc_applied[vz[k]] = np.clip(20 * (-v - d.qvel[vz[k]]), -10, 10)
            mujoco.mj_step(m, d)
            if s > .092: break
        second = float(np.max(-(d.qpos[z][k+1:] - z0[k+1:]))) * 1e3; out.append(dict(t18=t18, second=second, done=bool(s > .092)))
        d.qfrc_applied[:] = 0; g = m.body_geomadr[m.body(f'c{k}').id]; m.geom_contype[g] = m.geom_conaffinity[g] = 0; d.qvel[vz[k]] = 0; m.dof_damping[vz[k]] = 1e3; m.dof_damping[m.joint(f'x{k}').dofadr[0]] = 1e3
        d.ctrl[0] = 0; d.ctrl[1] = -force - W0
        for _ in range(200): mujoco.mj_step(m, d)
    return dict(single=all(o['done'] and o['second'] < 1.5 for o in out), t18=max(o['t18'] or 9 for o in out) * 1e3, drag=max(o['second'] for o in out))


def job(k): return k, bench(**k)


if __name__ == '__main__':
    ks = [dict(mu_cc=a, mu_roll=b, force=f, slit=s) for a in (.2, .3, .45) for b in (.6, .9) for f in (2.5, 4.) for s in (.00036, .00042, .00048)] + [dict(cards_left=c) for c in (200, 40)] + [dict(relief=1.0), dict(slit=.00062)]
    with Pool(4) as po: r = po.map(job, ks, chunksize=1)
    for k, x in r: print(k, x)
    print('single', sum(x['single'] for _, x in r), '/', len(r)); json.dump(r, open('out/singulate.json', 'w'))
