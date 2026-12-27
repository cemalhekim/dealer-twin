"""python3 -m hibrit.tables : clearing for tables with 17, 24 and 33 cards."""
import json
from . import cell as H
if __name__ == '__main__':
    o = []
    for ph, d, s in [(2, 3, 0), (3, 3, 0), (4, 5, 0), (4, 5, 1)]:
        _, m = H.table(ph, d, seed=s); o.append(m); print(m, flush=True); json.dump(o, open('out/table.json', 'w'), default=float)
