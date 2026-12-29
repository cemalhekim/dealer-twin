# Viewer

Needs Python with mujoco and numpy, a checkout of cemalhekim/dealer-twin at c486916 (`$REPO`) and, for the page, `three` and `esbuild` (`npm install` in `$REPO/gripper3d`).

```
python compose.py $REPO --cards cards.json        # cards on the table before cleanup
python sim.py $REPO cards.json sim.json           # contact simulation of the cleanup
python compose.py $REPO sim.json round.json       # the whole round at 100 frames per second
python clearance.py $REPO round.json              # smallest gap between wrist tool and feeder
python build.py round.json $REPO/gripper3d/node_modules
```

`src/` is the 04-S viewer of cemalhekim/dealer-twin (gripper3d/src) with the tabletop feeder (`tabletop.js`), the split and English text.

- Dealing, extra cards and split follow the motion calculation (3 kg tool). Feeder card motion is drawn to the timing budget, not simulated with contact.
- The reveal is an earlier contact recording placed on this table.
- The cleanup is a contact simulation of these 21 cards.
- `clearance.py` covers the wrist tool and scoop, not the robot arm links.
