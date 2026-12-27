"""Quick checks (a few seconds). The long robustness set lives in orbit.robust."""
import json, math, os
import numpy as np
import pytest
from orbit.params import P, DEG
from orbit.lay_bench import lay_once, CASES
from orbit.motion import Path
from orbit.round import slot

OUT = os.path.join(os.path.dirname(__file__), '..', 'out')


@pytest.mark.parametrize('up,rc', CASES)
@pytest.mark.parametrize('E', [1.5e9, 3e9, 6.6e9])
def test_single_card_is_laid_flat_in_place(up, rc, E):
    r = lay_once(dict(card_E=E), up, rc)
    assert r['ok'], r


def test_unsprung_exit_without_barrier_is_worse():
    """Control: a very stiff card on a sticky channel needs the light barrier."""
    a = lay_once(dict(card_E=6.6e9, mu_guide=.3), True, .64); b = lay_once(dict(card_E=6.6e9, mu_guide=.3, sync=False), True, .64)
    assert abs(a['dt']) < abs(b['dt'])


def test_hold_down_plate_hides_the_hole_card():
    """A stiff card springs up after the face-down exit. Without the plate its face can be seen."""
    from orbit.cell import Cell
    from orbit.round import exposed
    def seen(skirt, mu):
        p = P().with_(card_E=6.6e9, mu_guide=mu, skirt=skirt); r, f = slot(p, 7, 1); n = [0]
        c = Cell(p, 1, enc_noise=5e-6); pa = Path(p, f + .55, .39); pa.wait(.04); tz = pa.lay(r, f, False, .8, theta=0.); pa.goto(f - .5, .39); pa.until(tz + .25)
        c.init(pa.array()); c.at(.01, c.prime, 0); c.feed(0, tz, .8, False)
        c.run(pa.t, hook=lambda c, t: n.__setitem__(0, n[0] + bool(tz - .12 < t < tz + .15 and exposed(c, 0)))); return n[0]
    # At mu=.12, the unguarded card can settle without exposing its face.
    # Require protection at every value and a positive control within the sweep.
    samples = [(mu, seen(False, mu), seen(True, mu)) for mu in (.10, .12, .16, .20, .22, .26)]
    assert all(guarded == 0 for _, _, guarded in samples), samples
    assert any(bare > 0 for _, bare, _ in samples), samples


def move(a, ka, b, kb, ua=True, ub=True):
    p = P(); f = lambda s: p.v_lay if s < 7 else p.v_lay_dealer; th = lambda s: None if s < 7 else 0.0
    pa = Path(p, slot(p, a, 0)[1] - (30 if ua else -30) * DEG, .45); pa.wait(.1)
    x = pa.lay(*slot(p, a, ka), ua, f(a), theta=th(a)); y = pa.lay(*slot(p, b, kb), ub, f(b), theta=th(b))
    return pa, (y + .034 / f(b)) - (x + .034 / f(a))


def test_every_transfer_between_places_is_below_the_limit():
    t = [move(a, 0, b, 0)[1] for a in range(7) for b in range(a + 1, 8)] + [move(7, 0, b, 1)[1] for b in range(7)] + [move(a, 1, 7, 1, ub=False)[1] for a in range(7)]
    assert max(t) < .57


def test_reference_respects_the_axis_limits():
    p = P(); q = move(7, 0, 0, 1)[0].array()
    assert np.abs(q[:, 2]).max() < 1.15 * p.acc_phi and np.abs(q[:, 1]).max() < p.om_max and q[:, 3].min() > .26
    # no steps in torque: acceleration is continuous on the 1 ms grid
    assert np.abs(np.diff(q[:, 2])).max() < 12


@pytest.mark.skipif(not os.path.exists(f'{OUT}/rec_round.json'), reason='run orbit.export round first')
def test_recorded_round_meets_the_brief():
    r = json.load(open(f'{OUT}/rec_round.json')); m = r['metrics']; rest = [l['rest'] for l in r['lays']]
    assert len(rest) == 19 and max(np.diff(rest[:16])) < .65 and rest[0] - r['t_start'] < .65 and max(m['demand']) < .65
    assert m['left'] == 0 and m['clear'] < 5 and not m['touched'] and m['hole_seen'] == 0
    assert m['hole_seen_bare'] > 0          # the visibility check does find the card when the shell is taken off
    assert m['tau_max'] < 180 and m['tau_rms'] < 60


@pytest.mark.skipif(not os.path.exists(f'{OUT}/clearance.json'), reason='run orbit.clearance first')
def test_parts_never_touch():
    c = json.load(open(f'{OUT}/clearance.json'))
    cover = lambda x: x[0] == 'okuyucu örtüsü' and x[1].startswith('hazne')          # light seal, 1.5 mm by design
    assert min(x[2] for v in c.values() for x in v if not cover(x)) > 5
    assert min(x[2] for v in c.values() for x in v if cover(x)) > 1
