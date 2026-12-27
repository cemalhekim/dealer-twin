# dealer-twin

**[13 tasarım tek dosyada](alternatives/hibrit/ana-goruntuleyici/ROBOT-KRUPIYE.html)** · [Model A · Birleşik 01](alternatives/birlesik/README.md) · [Model B · Uçta hazne](alternatives/model-b/README.md)

**Hibrit 04 · Üç toplama alternatifi** · [Karar ve testler](engineering/h04/README.md) · [3D karşılaştırma](out/exports/Hibrit-04.html) · [31 saniyelik video](out/exports/Hibrit-04.mp4)

**Hibrit 03 · Tek yönlü kart istifi** · [Araştırma ve testler](engineering/h03/README.md) · [3D oynatıcı](out/exports/Hibrit-03.html) · [Video](out/exports/Hibrit-03.mp4)

**Hibrit 02 · Kesimsiz prototip adayı** · [Analiz ve açık riskler](engineering/review/README.md) · [İnteraktif 3D](out/exports/Hibrit-02.html) · [24 saniyelik video](out/exports/Hibrit-02.mp4)

[48 saniyede sekiz mekanizma · MP4](out/exports/Dealer-Twin-8-Tasarim.mp4) · [Bölümler ve izleme rehberi](engineering/movie/README.md)

[Caner’in tasarımları ve bağımsız performans incelemesi](engineering/caner-review.md)

> **Yalnızca simülasyon.** ASTRA 04 süreleri gerçek donanımda doğrulanmadı. [Sınırlar](engineering/astra-04.md#sınırlar).

**[ASTRA 04 · Güncel tasarım ve karşılaştırma](engineering/astra-04.md)** · [SCARA seçimi](engineering/scara.md) · [Kart süreleri](engineering/deal-sweep.csv) · [Parça listesi](engineering/bom-astra04.psv)

[Proje devri](handoff.md) · [Oynatıcı 04-S](out/exports/ASTRA-Blackjack.html) · [Oynatıcı 04-L](out/exports/ASTRA-Blackjack-lift.html) · [F3 referans paketi](out/exports/ASTRA-EOAT.zip) · [ASTRA 03](engineering/central-feed.md)

The default replay is ASTRA 04-S: Stäubli TS2-80, twin-pawl shuttle and a closed turning cassette. ASTRA 04-L keeps the under-table cassette and elevator. Run `python -m physics.integrated && cd gripper3d && npm ci && npm run build && npm test` with the project Python environment installed. Both reuse the recorded cleanup in `out/cad/replay.json`. The timing tables below cover older designs. The F3 CAD package still describes the former gripper.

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

- **Spring magazine and vacuum pickup.** On the player's right, a single fixed transparent magazine holds eight decks (416 cards) face down. The first 19 are individually simulated. The remaining 397 move as one pack with their combined mass. A sprung follower pushes them against retaining lips. A Ø25 mm suction cup on a 140 × 80 × 4 mm carrier presses the top card, extracts it sideways by 72 mm and lifts it clear of the gate. The hinge and finger supports extend beyond the plate.
- **Flip unit.** A 12 mm slide guides spring-loaded fingers onto the edge of each card. During the 232 ms handoff the pad retracts, the fingers rotate 180° and the pad grips the other face. The dealer's second card travels face down and turns over on the table after player actions.
- **Scoop.** A thin PTFE lip feeds cards onto a 17.7° ramp. R5 guides round the entrance and throat of the 150 to 94 mm funnel. A sprung pressure plate holds the stack above a bottom feed roller. Over the transparent left bin, the pressure plate lifts and one servo opens the floor and feeder assembly downwards by 87°. Gravity drops the cards onto a damped liner. The door closes before the robot returns to the fixed magazine.

```
uv venv .venv && uv pip install --python .venv/bin/python mujoco numpy
.venv/bin/python -m physics.run_scenario            # 13 physical checks, writes gripper3d/data/scenario.json
(cd gripper3d && npm ci && npm test && npm run build)        # -> gripper3d/dist/gripper.html (self-contained, file://)
.venv/bin/python -m unittest discover -s tests      # includes the scenario at design speed
```

### Replay scenario and hardware choice

The [ARRISE LIVE challenge](https://challenge.arriselive.com/) calls for a complete deal, player decisions, dealer reveal and clearing. This replay is one deterministic round of seven-player S17 blackjack. The first 16 cards go to seven spots and the dealer in two laps. The dealer shows a six, so this hand needs no peek. S2 hits, S3 doubles and S4 has a natural. The dealer reveals a ten, draws a three on 16, and stands on 19. The overlay settles one unit per spot, a two-unit double and a 3:2 natural. After collection the follower has risen by about 5.7 mm and the next card is ready at the same pickup height. Decision pauses are shortened for viewing.

`physics/round_plan.py` drives both the physical sequence and the score overlay using `twin.model`. Open `gripper3d/dist/player.html`, choose **Oyuncu** in the engineering view or append `?cam=player` for the fixed player camera. Player mode starts at 1×. **Ağır çekim** toggles 0.25× playback without changing the engineering speed. S3 starts with a virtual £249.11, bets £5, doubles and finishes with £259.11. The X button or Escape returns to the engineering view. The viewer masks the hole card until its simulated normal turns upward, with the score updated on completion of the reveal. This is a local replay with the card order embedded, unsuitable for securing a live game.

Selected geometry follows the [Epson GX10-C854S tabletop model, GX manual Rev.11 pp. 333–339, 417](https://files.support.epson.com/far/docs/e_gx_robot_r11.pdf#page=339) and [GX10C specifications](https://epson.com/For-Work/Robots/SCARA/GX10C-SCARA-Robot/p/RGX10-C651SST8). The two horizontal links are 450 and 400 mm. The model uses the 420 mm stroke. The shoulder sits 145 mm behind the origin facing +Y. The tool is clocked 225° on the shaft. Maximum wrist radius is 827.38 mm. J1/J2/J3/J4 peaks are 121.49°, 149.90°, 292.20 mm from home and 358.73°. These are sampled position checks for one round. Continuous operation needs a wrist rewind strategy, pedestal clearance and dynamic validation.

The opening time metric uses release intervals, including time to the first release. Extra cards are timed from the request to release. Manual refill time is unmeasured. These numbers exclude studio integration and are not P99 cycle measurements.

| Criterion | Simulated | Target |
|---|---|---|
| Deal, slowest card | 649 ms (mean 621 ms) | < 650 ms |
| Table clear, 19 cards in the scoop | 3.24 s | < 5 s |
| Cleanup incl. dump, 19 cards in the bin | 4.98 s | < 5 s |
| Manual refill | outside this replay | < 30 s |

### Viewer and validation

Open `gripper3d/dist/gripper.html` in a WebGL2 browser. The twelve chapters follow the recording at 0.25× by default. Choose **Takip** for the tool camera, **Otomatik** for directed shots, or drag to orbit. **Fizik raporu** opens the check details. For a paused inspection, append `?t=11.6` (hole card), `?t=15.88` (turn), `?t=17.5` (settlement) or `?t=22.96` (dump).

The playback uses measured body poses for the tool, gripper, scoop, rollers, pressure plate, follower and cards. The two arm links follow the tool via inverse kinematics. Bearings follow the roller slides independently of shaft rotation. The arm housings, cables, fasteners, spring coils and guide hardware are visual details. The arm and these details are outside the contact simulation.

- MuJoCo 4.1.0 at 0.25 ms passes all 13 checks in this round. A 1 ms card contact time constant resolves the layers under pressure. The test verifies three dealer cards followed by seven player hands, with each successive group below all prior groups at the pre-dump snapshot (9/9). All card corners must fit inside the bin at the dump deadline and again after the return to standby, allowing 0.05 mm of contact compliance.
- `npm test` in `gripper3d` runs the renderer's assembly transforms for every recorded frame. It checks arm reach and stroke, elbow and wrist alignment, flange, ram, scoop hinge, flipper and all three bearing axes. The maximum measured offset in 2,453 frames was below 0.02 mm against a 0.05 mm tolerance.

### Limits

- These are simulated results for a single scripted round. Rigid card boxes, assumed friction and compliant contact still allow transient overlap. The vacuum is an ideal switched weld with a separate estimated capacity check. Seal loss, peel torque and card flex require bench testing. The stacking check concerns group order before discharge. No bending, air drag or real hardware tolerances are modeled.
- Explicitly timed moves during the deal bypass the default velocity and acceleration settings. At 0.25 ms sampling the commanded tool peaks at 13.44 m/s and 516.78 m/s². The simulated 649 ms cycle leaves just 1 ms margin. Torque, velocity, pedestal clearance, arm collisions and thermal limits require separate validation before applying these commands to hardware.
- The pickup-to-bin sequence has about 0.02 s of cleanup margin in this round. The floor hinge, contact damping and spring loads are design assumptions.
