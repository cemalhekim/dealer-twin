"""TAMBUR 8 design values. SI units, radians unless the name says otherwise.

World: origin at the centre of the players' arc, +y toward the players, felt surface at z = 0.
Seat azimuth is 0 along +y and grows toward +x (seat 1 at -69 deg, seat 7 at +69 deg).
The drum is the tool of the SCARA: eight vacuum pads on a ring, each with its own short stroke.
"""
from dataclasses import dataclass, replace
import math

DEG = math.pi / 180
NP = 8


@dataclass(frozen=True)
class P:
    # card (stiffness and friction are assumed, and varied in the robustness runs)
    card_w: float = 0.063
    card_l: float = 0.088
    card_t: float = 0.0003
    card_m: float = 0.0018
    card_E: float = 3.0e9
    n_seg: int = 7
    mu_cc: float = 0.30
    mu_felt: float = 0.50
    mu_guide: float = 0.20
    mu_pad: float = 0.70
    mu_blade: float = 0.30
    # table
    seat_deg: tuple = (-69, -46, -23, 0, 23, 46, 69)
    seat_r: float = 0.640
    fan_r: float = -0.022
    fan_t: float = 0.014
    dealer_y: float = 0.400
    up_x: float = 0.178
    hole_x: float = 0.035
    flip_x: float = 0.0715          # hinge line of the turning plate in the felt
    draw_dx: float = -0.022
    slot: tuple = (0.330, 0.710, -0.150, 0.0)    # discard opening x0, x1, y0, y1
    # robot: Staubli TS2-80 catalogue values
    base: tuple = (0.0, -0.250)
    L1: float = 0.400
    L2: float = 0.400
    q1d: float = 550 * DEG
    q2d: float = 700 * DEG
    q4d: float = 2500 * DEG
    z3d: float = 2.1
    use: float = 0.90               # share of the catalogue joint speeds that the planner may use
    cyc: float = 0.30               # catalogue cycle 25-300-25 mm with 2 kg
    acc_scale: float = 1.0          # scales the torque limits that follow from the catalogue cycle
    # robot: estimated inertias; the torque limits are derived from them and the catalogue cycle
    I1: float = 1.03                # link 1 and reflected rotor about J1
    m2: float = 9.0                 # link 2 with the J3/J4 drives
    c2: float = 0.18
    I2: float = 0.45                # link 2 about J2
    Ja2: float = 0.35               # reflected rotor of J2
    m_quill: float = 1.0
    f_flex: float = 30.0            # Hz, first mode of the loaded arm
    z_flex: float = 0.04
    acc4: float = 320.0             # rad/s^2, assumed
    acc3: float = 40.0              # m/s^2, assumed
    # drum
    ring_r: float = 0.126           # pad centre radius
    m_drum: float = 1.95            # estimate, without cards
    J_drum: float = 0.028
    z_carry: float = 0.024          # underside of a carried card above the felt while dealing
    drum_R: float = 0.1845          # opaque rim
    pad_m: float = 0.045            # moving mass of one pad
    pad_v: float = 0.50             # m/s, catalogue maximum of the SMC ZCUK cylinder
    pad_a: float = 50.0
    pad_f: float = 20.0             # N
    press: float = 0.0010           # commanded pad travel past the card surface (foam lip)
    vac: float = 4.0                # N holding force of one pad
    t_valve: float = 0.006          # s, valve delay, known to the controller
    t_off: float = 0.012            # s, vacuum decay with blow-off
    t_on: float = 0.020             # s, vacuum build-up
    dwell: float = 0.006            # s, contact before release
    rel_wait: float = 0.015         # s, the pad stays down this much longer, so a late release cannot drag the card
    settle: float = 0.004           # s, arm stands still before the card touches the felt
    # scoop: half ring around the drum
    sc_R: float = 0.1865
    sc_half: float = 95.0           # deg, half opening of the wall
    sc_f: float = 9.0               # N on the felt
    lip: float = -0.0003            # working height of the silicone lip, pressed 0.3 mm into the padded felt
    z_sweep: float = 0.020          # the drum rides this much higher while clearing
    v_sweep: float = 1.20           # m/s, peak speed of the wrist while clearing
    # loader under the table
    ld: tuple = (0.0, 0.150)
    ld_z: float = -0.0185           # card level in the nests
    feed_deg: float = 225.0         # direction from the loader axis to the shoe
    f_cas: float = 0.235            # distance of the turning cassette from the loader axis
    f_shoe: float = 0.330
    v_feed: float = 1.5
    a_feed: float = 60.0
    acc_pl: float = 260.0           # rad/s^2, platter
    flip_T: float = 0.24
    cas_dip: float = 0.026          # the cassette sinks this far while it turns, to stay below the table top
    lid_s: float = 0.187            # travel of each lid leaf
    pit_R: float = 0.180            # opening in the table; the drum covers it completely
    lid_T: float = 0.110
    lid_lead: float = 0.030         # s, the lid starts to open this long before the drum stands over it
    noslip: int = 0
    impratio: float = 3.0
    nest_vac: float = 2.5
    # disturbances that the controller does not know about
    felt_dz: float = 0.0            # felt higher or lower than taught
    warp: float = 0.0               # rad, total curl of every card across its short side
    m_extra: float = 0.0            # kg at the drum
    lag_off: float = 0.0            # s, extra delay of the vacuum release
    # sim
    dt: float = 0.0002
    card_sol: float = 0.0008

    @property
    def m_tool(self): return self.m_quill + self.m_drum
    def with_(self, **k): return replace(self, **k)


def slot_pose(p, seat, k):
    """Card centre (x, y) and azimuth of its long axis. Seat 7 is the dealer; dealer card 1 is the hole card."""
    if seat < 7:
        r = p.seat_r + k * p.fan_r
        a = p.seat_deg[seat] * DEG + k * p.fan_t / p.seat_r
        return r * math.sin(a), r * math.cos(a), a
    x = p.up_x if k == 0 else p.hole_x + max(0, k - 2) * p.draw_dx
    return x, p.dealer_y, 0.0


def wrist(p, seat, k):
    x, y, a = slot_pose(p, seat, k)
    return x - p.ring_r * math.sin(a), y - p.ring_r * math.cos(a), math.pi / 2 - a      # last: world angle of the active pad


pad_ang = lambda k: -k * math.pi / 4
