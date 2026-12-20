"""Passive card intake, length in mm for CAD. Convert to SI for the contact solver."""

import math
import xml.etree.ElementTree as ET

LEAD = 3.5
RISE = 1.1
RADIUS = (LEAD**2 + RISE**2) / (2 * RISE)
FLAT = 16.0 - LEAD


def profile(u):
    return RADIUS - math.sqrt(RADIUS**2 - max(0.0, LEAD - u) ** 2)


def retrofit(root, k, preload):
    rotor = root.find(".//body[@name='rotor']")
    rotor.remove(rotor.find("body[@name='finger_up']"))
    for n in ("finger_lo", "finger_lo_cham"):
        rotor.remove(rotor.find(f"geom[@name='{n}']"))
    acts = root.find("actuator")
    acts.remove(acts.find("position[@name='cam']"))
    for side, body, joint, flat, lip in [
        (1, "finger_up", "clamp", "finger_up_g", "finger_cham"),
        (-1, "finger_down", "lower", "finger_lo", "finger_lo_cham"),
    ]:
        jaw = ET.SubElement(rotor, "body", name=body, gravcomp="1")
        ET.SubElement(
            jaw,
            "joint",
            name=joint,
            type="slide",
            axis=f"0 0 {side}",
            range="0 .0012",
            stiffness=str(k),
            springref=str(-preload / k),
            damping="4",
            solreflimit=".0005 1",
            solimplimit=".999 .9999 .00005",
        )
        ET.SubElement(
            jaw,
            "geom",
            {
                "name": flat,
                "class": "fingerc",
                "type": "box",
                "pos": f"0 {(LEAD - 24) * 0.0005} {side * 0.0006}",
                "size": f".011 {FLAT * 0.0005} .0006",
                "mass": ".0015",
            },
        )
        pts = []
        for i in range(17):
            u = i * LEAD / 16
            for x in [-11, 11]:
                pts.extend([x, u - 20, side * profile(u)])
        for x in [-11, 11]:
            pts.extend([x, -20, side * (RISE + 1.2), x, LEAD - 20, side * 1.2])
        ET.SubElement(
            root.find("asset"),
            "mesh",
            name=lip,
            vertex=" ".join(map(str, pts)),
            scale=".001 .001 .001",
        )
        ET.SubElement(
            jaw,
            "geom",
            {
                "name": lip,
                "class": "fingerc",
                "type": "mesh",
                "mesh": lip,
                "mass": ".0005",
            },
        )
