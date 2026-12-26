"""Inverse dynamics on sampled card poses. This is a load check, not a seal model."""

import math
from itertools import product

import mujoco as mj
import numpy as np

from .scene import CARD


def verify(data):
    meta, frames = data["meta"], data["frames"]
    marks = meta["marks"]
    dims = np.array([CARD["w"], CARD["l"], CARD["t"]]) / 2
    model = mj.MjModel.from_xml_string(f"""<mujoco><worldbody><body><freejoint/>
    <geom type="box" size="{" ".join(map(str, dims))}" mass="{CARD["mass"]}"/>
    </body></worldbody></mujoco>""")
    d = mj.MjData(model)
    h = 1 / meta["fps"]
    peaks = np.zeros(4)
    bin_count = 0
    corners = np.array(list(product((-1, 1), repeat=3))) * dims
    # Screening assumptions: 20 kPa, 25 mm nominal cup, 25% effective
    # seal area, coefficient 0.4. Disc friction torque uses a 2r/3 arm.
    radius = 0.0125
    vacuum = 20000 * math.pi * radius**2 * 0.25
    ratio = 0.0
    for i, card in enumerate(meta["cards"]):
        idx = meta["tracked"].index(card)
        a = round(marks["stage"][i] / h) - 1
        b = round(meta["release"][i] / h)
        poses = np.array([f["b"][idx] for f in frames[a:b]])
        poses[:, 3:] /= np.linalg.norm(poses[:, 3:], axis=1)[:, None]
        v = np.zeros((len(poses) + 1, 6))
        for j in range(len(poses) - 1):
            mj.mj_differentiatePos(model, v[j + 1], h, poses[j], poses[j + 1])
        for j, p in enumerate(poses):
            d.qpos[:] = p
            d.qvel[:] = (v[j + 1] + v[j]) * 0.5
            d.qacc[:] = (v[j + 1] - v[j]) / h
            mj.mj_inverse(model, d)
            wrench = d.qfrc_inverse
            if a + j + 1 < round(marks["picks"][i] / h):
                peaks[3] = max(peaks[3], np.linalg.norm(wrench[:3]))
                continue
            shear = np.linalg.norm(wrench[:2])
            pull = max(0.0, wrench[2])
            torque = abs(wrench[5])
            peaks[:3] = np.maximum(peaks[:3], [shear, pull, torque])
            ratio = max(ratio, (pull + (shear + 1.5 * torque / radius) / 0.4) / vacuum)
        bin_info = meta["bin"]
        inside = True
        for frame in (frames[math.ceil(marks["dump"] / h) - 1], frames[-1]):
            p = np.array(frame["b"][idx])
            rot = np.empty(9)
            mj.mju_quat2Mat(rot, p[3:] / np.linalg.norm(p[3:]))
            pts = corners @ rot.reshape(3, 3).T + p[:3]
            inside &= np.all(
                abs(pts[:, :2] - bin_info["pos"])
                <= np.array(bin_info["inner"]) / 2 + 0.00005
            )
            inside &= np.all(
                (pts[:, 2] >= bin_info["floor"] - 0.00005)
                & (pts[:, 2] <= bin_info["top"])
            )
        bin_count += int(inside)
    return {
        "ok": bool(ratio < 1),
        "shear_N": float(peaks[0]),
        "pull_N": float(peaks[1]),
        "torque_Nm": float(peaks[2]),
        "feed_N": float(peaks[3]),
        "assumed_vacuum_N": vacuum,
        "utilization": float(ratio),
        "bin_count": bin_count,
    }
