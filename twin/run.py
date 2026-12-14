"""Monte Carlo campaign + report.

    python3 -m twin.run --rounds 20000 --seed 7
    python3 -m twin.run --set eoat.n_pads=2 --set scoop.mode=radial
    python3 -m twin.run --rounds 200 --log-rounds 6 --html out/twin.html
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .model import Table, load_params
from .sim import Twin

ROOT = Path(__file__).resolve().parent.parent


def pct(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    s = sorted(values)
    k = min(len(s) - 1, max(0, int(round(q / 100.0 * len(s) + 0.5)) - 1))
    return s[k]


def stats(values: list[float]) -> dict:
    return {"n": len(values), "p50": round(pct(values, 50), 1), "p99": round(pct(values, 99), 1),
            "max": round(max(values), 1) if values else None}


def campaign(params: dict, rounds: int, seed: int, log_rounds: int = 0) -> tuple[dict, Twin]:
    twin = Twin(params, seed=seed, log_rounds=log_rounds)
    t0 = time.perf_counter()
    for _ in range(rounds):
        twin.play_round()
    wall = time.perf_counter() - t0
    m = twin.metrics
    tg = params["targets"]
    rows = {
        "DT1 on demand": (stats(m["DT1"]), tg["deal_ms"]),
        "DT1 hit": (stats(m["DT1_hit"]), tg["deal_ms"]),
        "DT1 double": (stats(m["DT1_double"]), tg["deal_ms"]),
        "DT1 split card": (stats(m["DT1_split"]), tg["deal_ms"]),
        "DT1 dealer draw": (stats(m["DT1_dealer"]), tg["deal_ms"]),
        "DT2 initial deal / card": (stats(m["DT2"]), tg["deal_ms"]),
        "DT3 largest initial gap": (stats(m["DT3"]), tg["deal_ms"]),
        "Hole-card reveal (scoop)": (stats(m["reveal"]), None),
        "Split re-arrange": (stats(m["split_rearrange"]), None),
        "Table cleanup": (stats(m["TC"]), tg["cleanup_ms"]),
        "Shoe change": (stats(m["SC"]), tg["shoe_change_ms"]),
    }
    by_spots = {}
    for n, v in m["DT2_by_spots"]:
        by_spots.setdefault(n, []).append(v)
    hours = sum(m["round_ms"]) / 3_600_000
    summary = {
        "rounds": rounds, "seed": seed, "wall_s": round(wall, 2),
        "profile": params["motion"]["profile"], "n_pads": params["eoat"]["n_pads"],
        "rule": params["game"]["rule"], "scoop_mode": params["scoop"]["mode"],
        "metrics": {k: {**v, "target": t, "meets_p99": (v["p99"] < t) if t and v["n"] else None}
                    for k, (v, t) in rows.items()},
        "DT2_p99_by_occupied_spots": {n: round(pct(v, 99), 1) for n, v in sorted(by_spots.items())},
        "rounds_per_hour": round(rounds / hours, 1) if hours else None,
        "shoes": twin.shoe_count,
        "faults": dict(twin.faults),
        "ledger_ok": twin.ledger_ok,
        "reach": Table(params["geometry"]).reach_report(pad_offset=0.0),
    }
    return summary, twin


def report(summary: dict) -> str:
    lines = [f"rounds={summary['rounds']} seed={summary['seed']} profile={summary['profile']} "
             f"pads={summary['n_pads']} rule={summary['rule']} scoop={summary['scoop_mode']} "
             f"({summary['wall_s']} s)", "",
             f"{'metric':28} {'n':>7} {'p50':>9} {'p99':>9} {'max':>9} {'target':>8}  verdict"]
    for name, v in summary["metrics"].items():
        if not v["n"]:
            continue
        verdict = "" if v["meets_p99"] is None else ("MEETS" if v["meets_p99"] else "MISSES")
        target = "" if v["target"] is None else v["target"]
        lines.append(f"{name:28} {v['n']:>7} {v['p50']:>9} {v['p99']:>9} {v['max']:>9} {target:>8}  {verdict}")
    lines += ["", f"DT2 p99 by occupied spots: {summary['DT2_p99_by_occupied_spots']}",
              f"rounds/hour: {summary['rounds_per_hour']}   shoes: {summary['shoes']}   "
              f"faults: {summary['faults']}   ledger ok: {summary['ledger_ok']}",
              f"reach: worst {summary['reach']['worst_m']} m at {summary['reach']['at']} "
              f"(limit {summary['reach']['reach_m']} m) -> {'ok' if summary['reach']['ok'] else 'OUT OF REACH'}"]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="Automated dealer digital twin")
    ap.add_argument("--params", default=str(ROOT / "params" / "baseline.json"))
    ap.add_argument("--set", action="append", default=[], metavar="dotted.key=value")
    ap.add_argument("--rounds", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--json", help="write the summary as JSON")
    ap.add_argument("--log-rounds", type=int, default=0, help="record events for the first N rounds")
    ap.add_argument("--html", help="write the playback viewer (implies --log-rounds 6 if unset)")
    args = ap.parse_args()

    params = load_params(args.params, args.set)
    log_rounds = args.log_rounds or (6 if args.html else 0)
    summary, twin = campaign(params, args.rounds, args.seed, log_rounds)
    print(report(summary))
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(summary, indent=2))
    if args.html:
        from .viewer import write_html
        write_html(args.html, params, twin.events, summary)
        print(f"\nviewer: {Path(args.html).resolve()}")


if __name__ == "__main__":
    main()
