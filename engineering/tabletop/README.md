# ASTRA 04-S tabletop study

[Two-page proposal](../../output/pdf/ASTRA-04S.pdf) · [Feeder section](../../output/pdf/feeder.svg) · [Table plan](../../output/pdf/layout.svg)

The proposed removable eight-deck shoe, covered buffer, selective turn cassette and pickup pocket sit above the felt. A face-up supply lets ordinary cards pass straight through. The cassette turns the dealer's second card before it reaches the exposed pocket. The original on-table reveal and scoop are retained. The PDF uses selectable labels over the 3D images. The separate SVGs are reference drawings only. This design study leaves the earlier 3D scenes unchanged.

## Reproduce from the repository root

Use a Python 3.13 environment with NumPy and MuJoCo for the simulation imports, ReportLab 5.2.0 for the PDF.

```sh
python engineering/tabletop/clock.py
python engineering/tabletop/report.py
```

The CSV contains six sets of 127 opening deals. Seat digits identify occupied places, so 17 means seats 1 and 7. The first interval starts with the feed command and a primed lane. Subsequent intervals run between releases. Each deal has two rounds including the dealer. A miss means at least one interval reaches 650 ms. The CSV excludes subsequent player decisions, reveal and collection.

The clock combines the Model A pickup and travel estimator in alternatives/birlesik/sim/cell.py with the 04-S seat targets and 30 mm dealer overlap. The base is 100 mm behind the origin. A 125 ms minimum per leg budgets vertical travel. The estimator uses 72% of inferred torque and 88% of axis speed. These are assumptions. Replenishment overlaps arm travel and includes retraction and any turn. A 130 ms advance follows when the previous card has cleared and the next card is ready.

Before fabrication, check the raised cassette envelope, vertical stroke, wrist inertia and collision clearance in the controller model. Measure the complete refill distribution, including turns, with real stock. A delayed or rejected card could consume the baseline 10 ms margin. The previous sweep result needs a fresh test with the new obstacles.

## Report views

The full player view comes from the unmodified HTML replay at 10.6 seconds with the player interface enabled. It shows an earlier feed arrangement. The four wrist and collection images come from recorded 04-S poses. The feeder is a separate Three.js concept model with the cover removed. It illustrates the proposed path and is not part of the recorded contact simulation. The report selects the shortest complete seven-seat opening in timing.csv and takes both metrics from that same row. The 2 kg tool is a design assumption.

To regenerate the views, install the locked packages with `(cd gripper3d && npm ci)` and use a Python environment with Playwright and a local Chrome installation. Run `python engineering/tabletop/capture.py` before rebuilding the PDF. The capture uses the committed HTML replay and bundles a temporary camera script in memory. The interactive export remains unchanged.
