"""AKIS 01 design values. SI units, radians.

World: x along the seat row, +y toward the players and the main camera, belt and felt surface at z = 0.
All cards lie flat with their short side along x. Under the table every card travels in one plane, z = Z0.
"""
from dataclasses import dataclass, replace
import math

DEG = math.pi / 180


@dataclass(frozen=True)
class P:
    # card (same assumptions as ORBIT 01)
    card_w: float = 0.063          # along x
    card_l: float = 0.088          # along y
    card_t: float = 0.0003
    card_m: float = 0.0018
    card_E: float = 3.0e9          # assumed bending modulus
    card_damp: float = 2.0e-3      # s, bending damping / stiffness
    n_seg: int = 7
    # friction (assumed)
    mu_cc: float = 0.30
    mu_felt: float = 0.50          # card on belt cover and felt
    mu_guide: float = 0.20
    mu_roller: float = 0.90
    # layout
    z0: float = -0.050             # transport plane
    x_hub: float = -0.240          # trunk line
    pitch: float = 0.240           # seat pitch
    y_shoe: float = 0.150
    y_wait: float = 0.250
    y_d: float = 0.360             # dealer row
    y_b: float = 0.515             # split row
    y_a: float = 0.620             # main row
    y_disc: float = 0.757          # discard stack
    # ramp
    split: float = 0.039           # ramp starts this far right of a stop position
    R: float = 0.060
    exit_deg: float = 8.0
    z_nip: float = 0.0005          # path height at the exit nip
    R_loop: float = 0.060          # turning loop under the dealer row
    # guides
    gap: float = 0.0010            # half gap of the channels
    gap_loop: float = 0.0016       # same in the turning loop
    hold_z: float = 0.0050         # lower edge of the hold-down plate behind the dealer's exit, 32 mm after the nip
    # nips
    N_wheel: float = 2.5           # N per wheel of a transport nip
    c_wheel: float = 0.35          # N s/m, damping of the rubber
    k_wheel: float = 1500.0        # N/m, shear stiffness of a wheel
    preload: float = 8.0           # N on an exit nip
    wheel_scale: float = 1.0       # real / nominal wheel radius (wear)
    dead_nips: tuple = ()          # zones without grip, failure test
    # speeds
    v_line: float = 3.8
    v_ramp: float = 3.2
    v_loop: float = 2.5
    v_disc: float = 1.6
    acc: float = 75.0
    v_out: float = 0.18            # card and belt speed while the tail leaves the exit nip
    slow_in: float = 0.0060        # m, the card is at v_out this long before its tail is out
    run_on: float = 0.08           # s, the exit nip keeps turning behind the tail
    t_drop: float = 0.020          # s, belt starts this long after the tail is out
    home: float = .0275           # tail of the newest card in front of the exit nip, after the belt step
    bite: float = 0.0075           # the tail is this deep in the nip before the card speeds up
    bite_last: float = 0.0060      # extra depth for the last card of a hand, nothing follows it
    v_step: float = 0.25           # belt speed limit of a step
    v_bite: float = 0.18           # belt and nip speed while a tail is gripped
    t_nip: float = .022            # the exit nip changes from pulling to gripping speed before the next tail touches it
    acc_pull: float = 22.0         # while only the exit nip holds the card
    acc_belt: float = 2.5
    acc_belt_clear: float = 3.0
    acc_motor: float = 150.0       # limit of the wheel speed change
    tau_motor: float = 0.0015      # s, speed loop
    index: float = 0.020           # visible strip of an older card
    d_gap: float = 0.066           # extra belt travel before the hole card
    t_hub: float = 0.012           # nip change at a crossing
    t_gate: float = 0.012
    k_pos: float = 60.0            # 1/s, position loop on the edge sensors
    sensor_lat: float = 0.0005
    sensors: bool = True
    # sim
    dt: float = 0.0002
    card_sol: float = 0.0006
    impratio: float = 10.0
    air: bool = True               # squeeze film between a falling card and the felt
    z_felt: float = 0.0004         # air gap left in the pile of the felt

    @property
    def loop_line(self):
        """Straight part of the loop: from the arc to the middle of the dealer ramp."""
        th = ramp_shape(self)[0]; return (self.R * (1 - math.cos(th)) + self.R_loop * (1 + math.cos(th))) / math.sin(th)

    @property
    def x_loop(self):
        """The loop leaves the dealer line here, heading -x."""
        th = ramp_shape(self)[0]; return self.x_hub + self.split + self.R * math.sin(th) - self.loop_line * math.cos(th) - self.R_loop * math.sin(th)

    @property
    def nip_dx(self):
        """x distance from the split to the exit nip."""
        return ramp_shape(self)[3]

    def nip_x(self, seat):
        """Exit nip of seat 0..6 (rows A and B) or 7 (dealer)."""
        s = 0 if seat == 7 else seat - 3
        return self.x_hub + s * self.pitch + self.split + self.nip_dx

    def with_(self, **k): return replace(self, **k)


def ramp_shape(p):
    """Two arcs: up to pitch th, back to the exit angle. Returns th, a (exit angle), path length, dx."""
    a, H = p.exit_deg * DEG, p.z_nip - p.z0
    c = (1 + math.cos(a) - H / p.R) / 2
    th = math.acos(c)
    return th, a, p.R * (2 * th - a), p.R * (2 * math.sin(th) - math.sin(a))
