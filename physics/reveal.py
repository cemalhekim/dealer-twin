"""Use the exposed half of the upcard to turn the hole card on the felt."""

import numpy as np
import mujoco as mj
from .scene import FRICTION, CARD
from .slider import ramp


def reveal(advance=24, height=85, duration=170, overlap=31, dt=0.0001):
    m = mj.MjModel.from_xml_string(f"""<mujoco><option timestep="{dt}" integrator="implicitfast" cone="elliptic" impratio="10" noslip_iterations="2"/>
    <default><geom friction="{FRICTION["card"]} .0001 .00001" solref=".00045 1" solimp=".99 .999 .00005"/></default><worldbody>
    <geom type="plane" size="1 1 .01" friction="{FRICTION["felt"]} .0001 .00001" solref=".00021 1" priority="1"/>
    <body name="pad"><joint type="slide" axis="1 0 0" armature="10"/><joint type="slide" axis="0 0 1" armature="10"/><geom type="cylinder" size=".0125 .002"/></body>
    <body name="eight" pos=".0315 0 .00015"><freejoint/><geom type="box" size=".0315 .044 .00015" mass="{CARD["mass"]}"/></body>
    <body name="sixteen" pos="{(overlap - 31.5) * 0.001} 0 .00045" quat="0 0 1 0"><freejoint/><geom type="box" size=".0315 .044 .00015" mass="{CARD["mass"]}"/></body>
    </worldbody><equality><weld body1="pad" body2="eight" relpose="-.016 0 -.00215 1 0 0 0" active="false" solref=".0005 1" solimp=".99 .999 .0001" torquescale=".05"/></equality></mujoco>""")
    d = mj.MjData(m)
    d.qpos[:2] = [0.0475, 0.0023]
    a, b = d.body("eight"), d.body("sixteen")
    record = []
    for i in range(round(0.7 / dt)):
        u = i * dt * 1000 - 30
        if i == round(0.03 / dt):
            d.eq_active[0] = 1
        q = np.array(
            [
                0.0475
                + advance * 0.001 * ramp(u / duration)
                + 0.125 * ramp((u - duration) / 240),
                0.0023 + height * 0.001 * ramp(u / duration),
            ]
        )
        d.qvel[:2] = (q - d.qpos[:2]) / dt
        mj.mj_step(m, d)
        if i % round(0.01 / dt) == 0:
            record.append(np.r_[a.xpos, a.xquat, b.xpos, b.xquat, d.body("pad").xpos])
    return np.array(record)
