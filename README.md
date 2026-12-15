# dealer-twin

Digital twin of an automated 7-spot live Blackjack dealer, for the ARRISE LIVE Automated Dealer Challenge. The Monte Carlo model in `twin/` uses the following baseline. The [3D MuJoCo replay](#3d-gripper-design--physics-gripper3d-physics) below uses a separate single-cup design.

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

End effector, simulated in MuJoCo (every card, the felt, pad, fingers, scoop and rollers in contact); the 3D viewer plays back that recording.

- **Single Ø25 mm suction cup** with a 50 mm Z stroke on a 185 × 80 × 4 mm carrier. The carrier footprint is 56% smaller than the previous 290 × 115 mm rectangle. The hinge and finger supports extend beyond the plate.
- **Flip unit** for the hole card: a 12 mm linear feed carries a servo with two fingers, the upper one spring-loaded (2 N) against the lower. The fingers clamp the card's edge, the vacuum switches off and the pad retracts, the servo turns 180°, the pad comes down and grips again, the fingers let go. It runs over the dealer area on reveal (232 ms).
- **Scoop**: PTFE lip in the felt nap, 17.7° ramp that flattens into a seat holding 75 % of the card (25 % overhangs the ramp), funnel 150 → 94 mm, foam intake roller, sprung hold-down roller, bottom feed roller, spring-loaded pressure plate on the stack. A 2 N lift starts releasing the plate 150 ms after tipping begins.

```
uv venv .venv && uv pip install --python .venv/bin/python mujoco numpy
.venv/bin/python -m physics.run_scenario            # 13 physical checks, writes gripper3d/data/scenario.json
(cd gripper3d && npm ci && npm test && npm run build)        # -> gripper3d/dist/gripper.html (self-contained, file://)
.venv/bin/python -m unittest discover -s tests      # includes the scenario at design speed
```

### Replay scenario and hardware choice

The [ARRISE LIVE challenge](https://challenge.arriselive.com/) calls for a complete deal, player decisions, dealer reveal and clearing. This replay is one deterministic round of seven-player S17 blackjack. The first 16 cards go to seven spots and the dealer in two laps. The dealer shows a six, so this hand needs no peek. S2 hits, S3 doubles and S4 has a natural. The dealer reveals a ten, draws a three on 16, and stands on 19. The overlay settles one unit per spot, a two-unit double and a 3:2 natural. The cut threshold is assumed reached in this example, so the shuttle runs after collection. Decision pauses are shortened for viewing.

`physics/round_plan.py` drives both the physical sequence and the score overlay using `twin.model`. For this replay the hole card is prepared face down inside the cassette. The shutter is animated, internal separation and turning are assumed, and the remaining stack is hidden. Ordinary face-up cards can be seen as each one is presented. A small cup cannot provide the full transit concealment of the original ACE-7 paddle. The viewer masks the hole card until its simulated normal turns upward, with the score updated on completion of the reveal. This is a local replay with the card order embedded, unsuitable for securing a live game.

Selected geometry follows the [Epson GX10-C854S tabletop model, GX manual Rev.11 pp. 333–339, 417](https://files.support.epson.com/far/docs/e_gx_robot_r11.pdf#page=339) and [GX10C specifications](https://epson.com/For-Work/Robots/SCARA/GX10C-SCARA-Robot/p/RGX10-C651SST8). The two horizontal links are 450 and 400 mm. The 180 mm Z option falls short of the observed 199.24 mm travel, so the model uses 420 mm. The shoulder sits 60 mm behind the origin facing +Y. The tool is clocked 180° on the shaft. Maximum wrist radius is 758.38 mm. J1/J2/J3/J4 peaks are 125.31°, 137.79°, 292.20 mm from home and 347.52°. These are sampled position checks for one round. Continuous operation needs a wrist rewind strategy, pedestal clearance and dynamic validation.

The opening time metric uses release intervals, including time to the first release. Extra cards are timed from the request to release. The shoe metric times the shuttle only. These numbers exclude studio integration and are not P99 cycle measurements.

| Criterion | Simulated | Target |
|---|---|---|
| Deal, slowest card | 605 ms (mean 494 ms) | < 650 ms |
| Table clear, 19 cards in the scoop | 3.27 s | < 5 s |
| Cleanup incl. dump, 19 cards in the bin | 4.91 s | < 5 s |
| Shoe change | 1.04 s | < 30 s |

### Viewer and validation

Open `gripper3d/dist/gripper.html` in a WebGL2 browser. The twelve chapters follow the recording at 0.25× by default. Choose **Takip** for the tool camera, **Otomatik** for directed shots, or drag to orbit. **Fizik raporu** opens the check details. For a paused inspection, append `?t=9.5` (hole card), `?t=13.85` (turn), `?t=15.4` (settlement) or `?t=20.7` (dump).

The playback uses measured body poses for the tool, gripper, scoop, rollers, pressure plate, carriage and cards. The two arm links follow the tool via inverse kinematics. Bearings follow the roller slides independently of shaft rotation. The arm housings, cables, fasteners, spring coils and guide hardware are visual details. The arm and these details are outside the contact simulation.

- MuJoCo 4.1.0 at 0.25 ms passes all 13 checks in this round. A 1 ms card contact time constant resolves the layers under pressure. The test verifies three dealer cards followed by seven player hands, with each successive group below all prior groups at the pre-dump snapshot (9/9). All card corners must fit inside the bin at the dump deadline and again at the end of the shuttle move, allowing 0.05 mm of contact compliance.
- `npm test` in `gripper3d` runs the renderer's assembly transforms for every recorded frame. It checks arm reach and stroke, elbow and wrist alignment, flange, ram, scoop hinge, flipper and all three bearing axes. The maximum measured offset in 2,312 frames was 0.0147 mm against a 0.05 mm tolerance.

### Limits

- These are simulated results for a single scripted round. Rigid card boxes, assumed friction and compliant contact still allow transient overlap. The vacuum is an ideal switched weld with a separate estimated capacity check. Seal loss, peel torque and card flex require bench testing. The stacking check concerns group order before discharge. No bending, air drag or real hardware tolerances are modeled.
- The nominal deal profile uses 4 m/s and 45 m/s². With vertical blends the sampled 3D tool command peaks at 4.05 m/s and 149.44 m/s². Actuator feasibility, torques, arm collisions and thermal limits have not been verified. The finger cam is a push-only actuator and remaining cards inside each cassette are static.
- Tipping overlaps the last 0.12 s of the approach. Cleanup margin is only 0.09 s.
