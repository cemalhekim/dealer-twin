# dealer-twin

Digital twin of an automated 7-spot live Blackjack dealer, for the ARRISE LIVE Automated Dealer Challenge. It models one variant:

- a **closed shoe box** in the dealer zone (cards face-up, top card read inside the box, hole card flipped inside the box);
- a **SCARA** arm whose end effector carries **1–3 vacuum pads** (cards picked one after another from the stack, carried face-hidden);
- a **scoop** ("faraş") on the same end effector that sweeps the table into a discard bin and flips the hole card for the reveal;
- an **unchanged table**: no drop plates, no presenter window.

Pure Python standard library, no dependencies. All numbers are modelled from `params/baseline.json`; nothing is measured.

## Run

```bash
python3 -m twin.run                                   # 20,000-round Monte Carlo, report on stdout
python3 -m twin.run --rounds 200 --html out/twin.html # + playback viewer of the first 6 rounds
python3 -m twin.run --set eoat.n_pads=2 --set scoop.mode=radial --set motion.profile=boost
python3 -m twin.run --json out/summary.json
python3 -m unittest discover -s tests -t .
```

`--set` takes any dotted key from the params file (JSON values: `--set elements.pick_from_stack_ms=[80,140]`). Unknown keys are rejected.

## Model

| Piece | File | What it does |
|---|---|---|
| Params | `params/baseline.json` | Geometry, motion profiles, element times as `[p50, p99]` ms, fault rates, rules |
| Timing | `twin/model.py` | Lognormal element times fitted to p50/p99; point-to-point move time with jerk factor |
| Geometry | `twin/model.py` | Plan view around J1; card, dealer, hover, shoe-box and bin positions; reach check |
| Game | `twin/model.py` | 8-deck shoe with cut card, compact S17 basic strategy |
| Twin | `twin/sim.py` | Studio clock + robot clock; initial deal, hover/top-up, hit/double/split, peek, scoop reveal, dealer draws, scoop cleanup, shoe change; 416-card ledger checked at every step |
| Report | `twin/run.py` | P50/P99/max per metric against the three targets, DT2 by occupancy, rounds/hour |
| Viewer | `twin/viewer.py` | Self-contained HTML: table, arm (2-link IK), cards, scoop sweep, scrubber; `?t=40` opens at 40 s |

Metrics follow the ACE-7 definitions: **DT1** command → index corner uncovered (on-demand cards), **DT2** initial deal ÷ cards, **DT3** largest gap between consecutive initial cards, **TC** clear command → bin dumped and vision check done, **SC** cut card round cleared → first trip staged.

## Baseline result (20,000 rounds, seed 7, standard profile, 3 pads, peek, arc sweep)

| Metric | P99 | Target | |
|---|---|---|---|
| DT1 on demand | ~518 ms | 650 ms | meets |
| DT1 dealer draw | ~560 ms | 650 ms | meets (needs the pre-reveal top-up) |
| DT2 initial deal / card | ~717 ms | 650 ms | **misses** |
| DT3 largest gap | ~1,600 ms | 650 ms | misses |
| Table cleanup (arc) | ~4.1 s | 5 s | meets, thin margin |
| Shoe change | ~4.3 s | 30 s | meets |

Why DT2 misses: picking three cards one after another from a stack costs ~3 × (pick + pad shift + read) per trip, where a three-nest presenter picks all three in one descent. Levers to try: faster stack pick, boost profile (DT2 P99 ~652 ms), a box that presents several cards at once, two pick points. Radial cleanup strokes (~5.3 s) and slow sweeps (0.5 m/s, ~5.7 s) miss the cleanup target.

## Not modelled yet

Z motion and J4 rotation as separate moves, path blending, arm thermal limits, scoop capacity, card-level physics of the sweep and the scoop flip, insurance, surrender, more than one split, vision verification racing the next touchdown.

## 3D gripper design + physics (gripper3d/, physics/)

End effector for the shoe-box variant: three 50×70 mm vacuum pads on their own
voice-coil Z axes (with a 72×98 mm hood that keeps the card face hidden), a
servo-hinged scoop on the left with a PTFE lip and a sprung foam intake roller.
The scenario is simulated in MuJoCo (cards, felt, scoop, roller and pads all in
contact) and the 3D viewer plays back that recording.

```
uv venv .venv && uv pip install --python .venv/bin/python mujoco numpy
.venv/bin/python -m physics.run_scenario            # 11 physical checks, writes gripper3d/data/scenario.json
.venv/bin/python -m physics.run_scenario --slow 1   # same at design speed
cd gripper3d && npm install && npm run build        # -> gripper3d/dist/gripper.html (self-contained, file://)
.venv/bin/python -m unittest tests.test_physics     # design-speed run, all checks must pass
```

Steps: pick from the shoe, place at S4, uncover, scoop deploy, hole-card page
turn with the lip, clean up (dealer cards in the middle, then the S1→S7 arc),
dump into the bin. At design speed the cleanup takes ~15 s (6 s of it the
1.8 m arc at 0.30 m/s), well above the 5 s target; sweep speed and dump
dwell are not optimised yet. Not modelled: spring-fed shoe stack and
double picks, card bending, felt nap compliance beyond the contact softness.
