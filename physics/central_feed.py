"""One ordered magazine, through-feed roller cage and a vacuum elevator.

Coordinates are metres. Times are integer controller ticks at 100 Hz.
Transport is commanded kinematics; no motor response is inferred from this.
"""

import math
from dataclasses import dataclass

import numpy as np

from .round_plan import HOLE, INITIAL
from .slider import ramp

DEPTH = 0.082
PITCH = 0.100
THICK = 0.00030
LIFT = 10
COLD = 15 + LIFT
TURN = 20
INLET = 12
OUTLET = 12
STROKE_TICKS = 6


@dataclass(frozen=True)
class Feed:
    start: int
    center: int
    depart: int
    lift: int
    ready: int
    flip: bool

    def state(self, step):
        # The inlet separates one card before the next one is admitted.
        if self.center == self.start:
            x = -2 * PITCH * (1 - ramp((step - self.start) / (self.lift - self.start)))
        else:
            x = PITCH * (
                -2
                + ramp((step - self.start) / INLET)
                + ramp((step - self.depart) / OUTLET)
            )
        angle = math.pi * ramp((step - self.center) / TURN) if self.flip else 0.0
        z = -DEPTH * (1 - ramp((step - self.lift) / LIFT))
        return x, z, angle


def schedule(i, robot_home, previous, last_pick):
    if previous is None or i >= INITIAL:
        # Even an unanticipated hit begins with an empty transfer pocket.
        return Feed(
            robot_home,
            robot_home,
            robot_home,
            robot_home + 15,
            robot_home + COLD,
            False,
        )
    start = previous.lift
    center = start + INLET
    # Keep one full card length between the lift and the rotating cage.
    depart = max(center + (TURN if i == HOLE else 0), last_pick + 2 + LIFT)
    lift = depart + OUTLET
    return Feed(start, center, depart, lift, lift + LIFT, i == HOLE)


def cage_pose(theta):
    # Pitch about local Y. The face normal reverses before the lift.
    c, s = math.cos(theta / 2), math.sin(theta / 2)
    return np.array([c, 0.0, s, 0.0])


def sightline(corners, origin):
    """Can any corner see a player eye through the lift aperture?"""
    for fit in (0.93, 1.0, 1.48, 2.64):
        eye = np.array([0, 0.35, 0.23]) + fit * np.array([0, 1.78, 0.95]) - origin
        t = -corners[:, 2] / (eye[2] - corners[:, 2])
        hits = corners + (eye - corners) * t[:, None]
        if not (np.all(t > 0) and np.all(hits[:, 0] < -0.046)):
            return False
    return True
