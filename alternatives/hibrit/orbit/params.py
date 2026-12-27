"""ORBIT 01 design values. SI units, angles in radians unless the name says otherwise.

World: origin on the main axis, +y toward the players, felt surface at z = 0.
Arm azimuth phi is 0 along +y and grows toward +x (seat 1 at -69 deg, seat 7 at +69 deg).
Head frame: t (tangential, +phi), r (radial), z.
"""
from dataclasses import dataclass, field, replace
import math

DEG = math.pi / 180


@dataclass(frozen=True)
class P:
    # card
    card_w: float = 0.063          # short side, fed first
    card_l: float = 0.088
    card_t: float = 0.0003
    card_m: float = 0.0018
    card_E: float = 3.0e9          # assumed bending modulus
    n_seg: int = 7
    # friction (assumed)
    mu_cc: float = 0.30
    mu_felt: float = 0.50
    mu_guide: float = 0.20
    mu_roller: float = 0.90
    mu_blade: float = 0.30
    # table
    seat_deg: tuple = (-69, -46, -23, 0, 23, 46, 69)
    seat_r: float = 0.640
    fan_r: float = -0.022          # each further card moves toward the dealer
    fan_t: float = 0.014
    dealer_r: float = 0.400
    dealer_s: tuple = (0.105, -0.0365)   # up card, hole card (arc length at dealer_r)
    park_r: float = 0.295
    slot_deg: float = 85.0         # discard opening starts here
    blade_gap: float = -0.0003      # working height of the silicone lip: pressed 0.3 mm into the padded felt
    blade_drag: float = 4.5        # N, lip on felt (9 N x 0.5)
    # arm
    m_beam: float = 3.2
    l_beam: float = 0.80
    m_blade: float = 0.35
    m_head: float = 0.95           # feeder, without cards and shell
    m_carriage: float = 0.60       # carriage + wrist
    m_shoe: float = 1.00           # shell 0.25 kg + 416 cards 0.75 kg
    j_rotor: float = 0.035         # HIWIN DMS3C-5xL
    j_hub: float = 0.030
    f_arm: float = 30.0            # Hz, lumped first bending mode of the loaded arm
    z_arm: float = 0.03            # damping ratio of that mode
    tau_max: float = 150.0         # N m, used limit; catalogue peak 180
    f_max: float = 250.0           # N, radial belt axis, catalogue 260-350
    acc_phi: float = 52.0          # rad/s^2, planner limit
    om_max: float = 9.0
    acc_r: float = 30.0
    acc_psi: float = 160.0         # wrist, rad/s^2
    psi_max: float = 7.0           # wrist torque limit, N m
    ctrl_delay: int = 1            # sim steps between measurement and torque
    kd: float = 120.0              # N m s/rad
    wp: float = 25.0               # 1/s, position gain = kd * wp
    # feeder path (head frame, metres)
    t_throat: float = -0.030
    z_bend: float = 0.0520
    R_bend: float = 0.040
    exit_deg: float = 20.0
    gap: float = 0.0016            # half gap of guides
    hold: tuple = (0.020, 0.0110, 0.086, 0.0060)   # hold-down plate over the front exit: from (t, z) to (t, z)
    rear_edge: float = 0.016       # height of the shell edge that face-up cards leave under
    skirt: bool = True             # solid lower edges of the shell
    lead_gap: float = 0.0008       # outer half gap at the end of the bend
    lead_gap_in: float = 0.0016    # same for the inner wall
    lead_n: int = 4                # bend elements over which it closes
    preload: float = 12.0           # N per nip
    nip_up: float = 0.0060         # throat nip above the start of the bend
    v_lay: float = 1.0
    v_lay_dealer: float = 0.80
    feed_ratio: float = 1.0
    acc_feed: float = 100.0
    acc_sync: float = 150.0        # extra feed acceleration used by the edge sensor correction
    sync: bool = True              # light barrier at the exit nip re-times the card
    press: float = 1.6             # N, split finger
    dock_deg: tuple = (-130.0, -158.0)
    dock_r: tuple = (0.500, 0.640)       # shoe on its dock / head clear of the shoe (outward)
    dock_pull: float = 0.020             # radial travel of the dovetail
    bias_t: float = 0.0018         # taught feed lead
    bias_r: float = -0.0007        # taught radial offset
    sync_lat: float = 0.001        # s
    # sim
    dt: float = 0.0002
    card_sol: float = 0.0006       # contact time constant

    @property
    def exit_a(self): return self.exit_deg * DEG

    @property
    def nip(self):
        """Exit nip offset from the throat (t, z), rear side."""
        b = math.pi / 2 - self.exit_a
        t = -self.R_bend + self.R_bend * math.cos(b)
        z = self.z_bend - self.R_bend * math.sin(b)
        s = 0.006
        return t - s * math.cos(self.exit_a), z - s * math.sin(self.exit_a)

    @property
    def z_nip0(self): return self.z_bend + self.nip_up      # throat nip
    @property
    def z_primed(self): return self.z_bend + self.nip_up - 0.004    # leading edge of the waiting card
    @property
    def u_touch(self):
        """Feed travel from waiting until the leading edge meets the felt."""
        return self.nip_up - 0.004 + self.R_bend * (math.pi / 2 - self.exit_a) + 0.006 + self.nip[1] / math.sin(self.exit_a)
    @property
    def nip_ahead(self): return self.nip[1] / math.tan(self.exit_a)

    @property
    def t_rear(self): return self.t_throat + self.nip[0]

    @property
    def t_front(self): return self.t_throat - self.nip[0]

    def with_(self, **k): return replace(self, **k)
