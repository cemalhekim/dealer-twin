# ASTRA 04-S tabletop study

[Two-page proposal](../../output/pdf/ASTRA-04S.pdf) · [Feeder section](../../output/pdf/feeder.svg) · [Table plan](../../output/pdf/layout.svg)

The proposed removable eight-deck shoe, covered buffer, selective turn cassette and pickup pocket sit above the felt. A face-up supply lets ordinary cards pass straight through. The cassette turns the dealer's second card before it reaches the exposed pocket. The original on-table reveal and scoop are retained. The PDF uses selectable labels over the 3D images. The separate SVGs are reference drawings only. This design study leaves the earlier 3D scenes unchanged.

## Reproduce from the repository root

Use a Python 3.13 environment with NumPy and MuJoCo for the simulation imports, ReportLab 5.2.0 and FontTools 4.69.1 for the PDF.

```sh
python engineering/tabletop/clock.py
python engineering/tabletop/report.py
```

The CSV contains six sets of 127 opening deals. Seat digits identify occupied places, so 17 means seats 1 and 7. The first interval starts with the feed command and a primed lane. Subsequent intervals run between releases. Each deal has two rounds including the dealer. A miss means at least one interval reaches 650 ms. The CSV excludes subsequent player decisions, reveal and collection.

The clock combines the Model A pickup and travel estimator in alternatives/birlesik/sim/cell.py with the 04-S seat targets and 30 mm dealer overlap. The base is 100 mm behind the origin. A 125 ms minimum per leg budgets vertical travel. The estimator uses 72% of inferred torque and 88% of axis speed. These are assumptions. Replenishment overlaps arm travel and includes retraction and any turn. A 130 ms advance follows when the previous card has cleared and the next card is ready.

Before fabrication, check the raised cassette envelope, vertical stroke, wrist inertia and collision clearance in the controller model. Measure the complete refill distribution, including turns, with real stock. A delayed or rejected card could consume the baseline 10 ms margin. The previous sweep result needs a fresh test with the new obstacles.

## Report views

The full player view comes from the English single-file replay at 10.6 seconds with the player interface enabled. It shows an earlier feed arrangement. The four wrist and collection images come from recorded 04-S poses. The feeder is a separate Three.js concept model with the cover removed. It illustrates the proposed path and is not part of the recorded contact simulation. The report selects the shortest complete seven-seat opening in timing.csv and takes both metrics from that same row. The 2 kg tool is a design assumption.

To regenerate the views, install the locked packages with `(cd gripper3d && npm ci)` and use a Python environment with Playwright and a local Chrome installation. Run `python engineering/tabletop/capture.py` before rebuilding the PDF. The capture uses the committed HTML replay and bundles a temporary camera script in memory. The interactive export remains unchanged.

## Proposal typography and targets

The [challenge page](https://challenge.arriselive.com/) uses Mona Sans at weight 800 for display type, 600 for requirement headings and Geist Sans for copy. The 1440 px desktop view uses 56/64 px section headings and 15/22 px requirement text. This A4 version uses 24 pt headings with −0.03 em tracking, 13 pt subheads and 10.1 pt body copy. Geist Mono labels mark page and simulation details. The print palette uses #111111, #515154, #D2D2D7 and #FF4B2B. Green denotes a numeric comparison of a simulation result or an explicit design budget. The proposal does not include the organiser’s logo or website controls.

The original variable fonts in fonts/ come from Google Fonts [Mona Sans](https://github.com/google/fonts/tree/main/ofl/monasans), [Geist](https://github.com/google/fonts/tree/main/ofl/geist) and [Geist Mono](https://github.com/google/fonts/tree/main/ofl/geistmono). Their SIL Open Font Licenses are adjacent to the fonts. FontTools instantiates the weights in memory for PDF embedding.

The deal result uses the maximum over all 127 seat masks at the same settings as the fastest full table. It covers the opening only. For the earlier cleanup measurement and its start and stop markers see [timing audit](../review/requirements.md). The manual shoe change remains untimed.

### Scope of the three checks

Run `python engineering/tabletop/checks.py` to reproduce the bin check and the manual service allocation. Check marks compare the stated model or budget to the requested threshold. Hardware and full-cycle acceptance remain outstanding.

- The earlier 04-S replay starts cleanup after one second of positioning during payout. The logged dump marker is 4.741 s later (5.741 s after the last release). Project all 19 oriented card boxes onto the discard box axes at 100 Hz with the same 50 micrometre contact allowance as physics/run_scenario.py. At 4.54 s, 17 pass the test. From 4.59 s onward all 19 pass. Use the later dump marker because the gate still has to close. The new feeder needs a clearance test.
- The shoe change is a proposed allocation, with a preloaded spare and an operator already at the table. Allocate 2 s to stop and unlock, 20 s to remove and replace, and 3 s for verification and restart. Allow 380 ms to replenish, 130 ms to advance and 10 ms to settle. This adds to 25.52 s. The first three allowances are unmeasured design choices. No result from another mechanism is used. Time repeated stop-to-ready swaps including any staff response delay before claiming performance.

## English delivery

Run `python3 engineering/tabletop/english.py` after rebuilding the standard 04-S HTML. It creates `out/exports/ASTRA-04S-EN.html` from the recorded shuttle viewer, retaining the player mode and engineering controls. The modular feeder is shown separately in the proposal. For the legacy Astra proposal only, run `python engineering/tabletop/capture.py player` before generating that PDF.

## VINGT delivery

The same English build also writes `out/exports/VINGT-Player.html`. This is the delivery viewer. Opening the downloaded file locally starts the 04-S replay in player mode at normal speed. Engineering view retains the shuttle-specific diagnostics. The tabletop feeder in the VINGT proposal is a separate design. Run `python engineering/tabletop/test_delivery.py` with Playwright and Chrome for offline checks.

Keep the supplied VINGT PDF unchanged at `out/application/vingt/VINGT - Proposal.pdf` in the local workspace. The staging script pairs that file with the player-first viewer under stable VINGT filenames. Keep the animation link in the separate submission note.
