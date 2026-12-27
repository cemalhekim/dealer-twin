"""Fast checks. The complete physics rounds are in akis.round and akis.robust."""
import math
import numpy as np
import pytest
from akis import net
from akis.params import P, ramp_shape
from akis.plan import Game, standard
from akis.pace import game
from akis.shoe import change
from akis.sim import Sim

p = P()


def test_ramp_ends_at_nip():
    for s in range(7):
        q = net.join(*net.ramp(p, p.x_hub + (s - 3) * p.pitch + p.split, p.y_a)); k = np.argmin(np.hypot(q.p[:, 0] - p.nip_x(s), q.p[:, 2] - p.z_nip))
        assert np.hypot(q.p[k, 0] - p.nip_x(s), q.p[k, 2] - p.z_nip) < 6e-4 and abs(math.degrees(math.asin(q.t[k, 2])) - p.exit_deg) < .5


def test_paths_are_smooth():
    for key, q in net.paths(p).items():
        a = np.einsum('ij,ij->i', q.t[1:], q.t[:-1])
        turns = (a < .99).sum(); assert turns <= (2 if key == ('D', 'reveal') else 0), key       # only the reveal changes direction, at its stop


def test_no_two_cards_share_a_part():
    g = standard(p)
    for r, L in g.tb.res.items():
        L = sorted((i, o, a, b, c) for c, a, b, i, o in L)
        for (i, o, a, b, c), (i2, o2, a2, b2, c2) in zip(L, L[1:]):
            if c == c2 or (r[0] in 'HG' and b == a2) or r[0] == 'R': continue
            assert i2 >= o - 1e-6, (r, c, c2)


def test_clear_order_is_newest_first():
    g = Game(p); g.deal(); g.reveal(); H = {m: list(v) for m, v in g.hands.items()}; g.clear()
    for v in H.values(): assert [c for c in g.order if c in v] == v[::-1]


@pytest.mark.parametrize('seed', range(40))
def test_random_hands_within_limits(seed):
    r = game(seed); assert max(r['deal']) < .65 and max(r['demand'] + r['dealer'] + [0]) < .65 and r['clear'] < 5


def test_shoe_shift():
    r, _ = change(); assert r['t_still'] < .4 and r['F'] < 60


def test_physics_one_hand():
    g = Game(p, react=.02); g.deal([2, 4]); g.reveal(); g.react = .1; g.clear(); s = Sim(p, g, g.n); s.run(g.t + .25)
    z = [s.center(i)[2] for i in g.order]
    assert all(s.center(i)[1] > p.y_disc - .02 for i in g.order) and all(np.diff(z) > 0)


def test_dead_nips_leave_a_card_behind():
    """Failure test: without grip in one zone the card does not arrive, so the check above can fail."""
    q = p.with_(dead_nips=("('A', 1)",)); g = Game(q, react=.02); g.deal([4]); s = Sim(q, g, g.n); s.run(g.t + .1)
    assert s.center(0)[0] < q.nip_x(4) - .03         # stuck in the ramp, not on the belt
