# VINGT: fan, split and cleanup checks (28 Dec 2026)

Motion calculation and MuJoCo contact simulation. Nothing was tested on hardware. All scripts take the root of a clean dealer-twin checkout (c486916) as first argument.

- `fan_motion.py`: deal clock, extra cards, split time and room, with the new card layout (every card of a hand on the 620 mm arc, 15 mm apart).
- `split_cleanup.py`: cleanup with split hands, earlier feeder layout.
- `sc_feeder.py`: same, with the tabletop feeder as solid boxes, the current dealer row (33 mm apart) and the final cleanup motion. Env: `DEALER` = dealer cards, `HITS="1:5 7:5"` = cards per hand.
- `arm_path.py`: TS2-80 joint load and reach on the cleanup path.

Cleanup motion changes against the recording: arc radius 620 instead of 645 mm; 400 instead of 300 mm straight run after the arc; dealer pass 50 mm longer; scoop tilts 40 ms earlier; hold-down roller rests while the arm crosses to seat 1.
Script time minus 0.24 s = time with the arm in place, as in the 04-S figure (4.74 s).

Logs: `feeder.txt` final batch; `feeder-before*.txt` earlier cleanup motions; `flat.txt` earlier feeder layout; `fan.txt` motion results. A line with an empty `missing` list is a clean run.

The dealer pass gets 33 mm longer for each dealer card after the third (`sc_feeder.py` does this from `DEALER`), so the time is 4.84 s with three dealer cards and 4.89 s with six.
Final motion: D3 lines of `feeder.txt` and all of `feeder-row.txt` (the D4 to D6 lines of `feeder.txt` used the shorter pass). `split_cleanup.py` was only run before the last motion changes (`flat.txt`).

`DROW=reveal` for `sc_feeder.py` starts the dealer row where the on-table reveal leaves the cards. `reveal-row.txt`: 23 of 23 runs clean, 3 to 6 dealer cards, up to 31 cards on the table.
