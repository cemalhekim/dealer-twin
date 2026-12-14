"""Building blocks: parameters, timing, geometry, cards and strategy.

Everything here is deterministic given a random.Random instance, so a seed
reproduces a whole campaign.
"""
from __future__ import annotations

import copy
import json
import math
import random
from pathlib import Path

# --------------------------------------------------------------------------- params


def load_params(path: str | Path, overrides: list[str] | None = None) -> dict:
    params = json.loads(Path(path).read_text())
    for item in overrides or []:
        key, _, raw = item.partition("=")
        set_dotted(params, key, json.loads(raw) if raw[:1] in "[{0123456789-tfn\"" else raw)
    return params


def set_dotted(tree: dict, dotted: str, value) -> None:
    *parents, leaf = dotted.split(".")
    node = tree
    for part in parents:
        node = node[part]
    if leaf not in node:
        raise KeyError(f"unknown parameter: {dotted}")
    node[leaf] = value


def clone(params: dict) -> dict:
    return copy.deepcopy(params)


# --------------------------------------------------------------------------- timing


class Sampler:
    """Lognormal element times fitted to a [p50, p99] pair (ms)."""

    Z99 = 2.326

    def __init__(self, rng: random.Random):
        self.rng = rng

    def __call__(self, p50_p99) -> float:
        if isinstance(p50_p99, (int, float)):
            return float(p50_p99)
        p50, p99 = p50_p99
        if p99 <= p50:
            return float(p50)
        sigma = math.log(p99 / p50) / self.Z99
        return p50 * math.exp(sigma * self.rng.gauss(0.0, 1.0))

    def chance(self, p: float) -> bool:
        return self.rng.random() < p


def move_ms(distance_m: float, profile: dict) -> float:
    """Point-to-point move time with a jerk allowance (same model as the ACE-7 sim)."""
    if distance_m <= 0:
        return 0.0
    a, v, j = profile["a"], profile["v"], profile["j"]
    if distance_m < v * v / a:
        seconds = j * 2.0 * math.sqrt(distance_m / a)
    else:
        seconds = j * (v / a + distance_m / v)
    return seconds * 1000.0


# --------------------------------------------------------------------------- geometry

Point = tuple[float, float]


def dist(p: Point, q: Point) -> float:
    return math.hypot(p[0] - q[0], p[1] - q[1])


class Table:
    """Plan view. Origin at J1 (arm base), +y towards the players, dealer's left is -x."""

    def __init__(self, geo: dict):
        self.g = geo
        self.j1: Point = tuple(geo["j1"])

    def _axes(self, spot: int):
        theta = math.radians(self.g["spot_angles_deg"][spot])
        radial = (math.sin(theta), math.cos(theta))
        tangential = (math.cos(theta), -math.sin(theta))
        return radial, tangential

    def player_card(self, spot: int, hand: int, n_hands: int, index: int) -> Point:
        radial, tangential = self._axes(spot)
        r = self.g["spot_radius_m"] + index * self.g["hand_fan_radial_m"]
        t = (hand - (n_hands - 1) / 2.0) * self.g["split_offset_m"] + index * self.g["hand_fan_tangential_m"]
        return (self.j1[0] + radial[0] * r + tangential[0] * t,
                self.j1[1] + radial[1] * r + tangential[1] * t)

    def dealer_card(self, index: int) -> Point:
        x, y = self.g["dealer_first_card"]
        return (x + index * self.g["dealer_fan_m"], y)

    def hover(self, target: Point) -> Point:
        """Hover point: a little inward (towards J1) of the next card position."""
        dx, dy = target[0] - self.j1[0], target[1] - self.j1[1]
        r = math.hypot(dx, dy) or 1.0
        k = self.g["hover_inward_m"] / r
        return (target[0] - dx * k, target[1] - dy * k)

    def angle(self, p: Point) -> float:
        return math.atan2(p[0] - self.j1[0], p[1] - self.j1[1])

    def radius(self, p: Point) -> float:
        return dist(p, self.j1)

    @property
    def shoe(self) -> Point:
        return tuple(self.g["shoe_box_pick"])

    @property
    def bin(self) -> Point:
        return tuple(self.g["discard_bin"])

    def reach_report(self, max_cards: int = 7, max_hands: int = 2, pad_offset: float = 0.0) -> dict:
        worst, where = 0.0, None
        candidates = [("shoe", self.shoe), ("bin", self.bin)]
        candidates += [(f"D{i}", self.dealer_card(i)) for i in range(max_cards)]
        for s in range(len(self.g["spot_angles_deg"])):
            for n in (1, max_hands):
                for h in range(n):
                    for i in range(max_cards):
                        candidates.append((f"S{s + 1}h{h}c{i}", self.player_card(s, h, n, i)))
        for name, p in candidates:
            r = self.radius(p) + pad_offset
            if r > worst:
                worst, where = r, name
        return {"worst_m": round(worst, 4), "at": where, "reach_m": self.g["reach_m"],
                "ok": worst <= self.g["reach_m"]}


# --------------------------------------------------------------------------- cards

RANKS = "A23456789TJQK"
SUITS = "shdc"


def card_value(card: str) -> int:
    r = card[0]
    if r == "A":
        return 11
    if r in "TJQK":
        return 10
    return int(r)


def hand_total(cards: list[str]) -> tuple[int, bool]:
    """Returns (best total, soft)."""
    total = sum(card_value(c) for c in cards)
    aces = sum(1 for c in cards if c[0] == "A")
    while total > 21 and aces:
        total -= 10
        aces -= 1
    return total, aces > 0


def is_blackjack(cards: list[str]) -> bool:
    return len(cards) == 2 and hand_total(cards)[0] == 21


class Shoe:
    def __init__(self, rng: random.Random, decks: int, penetration: float, shoe_id: int):
        self.cards = [r + s for _ in range(decks) for r in RANKS for s in SUITS]
        rng.shuffle(self.cards)
        self.size = len(self.cards)
        self.pos = 0
        self.cut_at = int(self.size * penetration)
        self.shoe_id = shoe_id

    def take(self) -> tuple[int, str]:
        if self.pos >= self.size:
            raise RuntimeError("shoe exhausted")
        seq = self.pos
        self.pos += 1
        return seq, self.cards[seq]

    @property
    def remaining(self) -> int:
        return self.size - self.pos

    @property
    def cut_reached(self) -> bool:
        return self.pos >= self.cut_at


# --------------------------------------------------------------------------- strategy


def _up_value(up: str) -> int:
    v = card_value(up)
    return 11 if v == 11 else v


def basic_strategy(cards: list[str], up: str, can_split: bool, can_double: bool) -> str:
    """Compact S17 basic strategy. Returns 'hit' | 'stand' | 'double' | 'split'."""
    d = _up_value(up)
    total, soft = hand_total(cards)
    if can_split and len(cards) == 2 and card_value(cards[0]) == card_value(cards[1]):
        v = card_value(cards[0])
        if v in (11, 8):
            return "split"
        if v == 9 and d in (2, 3, 4, 5, 6, 8, 9):
            return "split"
        if v == 7 and d <= 7:
            return "split"
        if v == 6 and d <= 6:
            return "split"
        if v in (2, 3) and d <= 7:
            return "split"
    if soft:
        if total >= 19:
            return "stand"
        if total == 18:
            if can_double and 3 <= d <= 6:
                return "double"
            return "stand" if d in (2, 7, 8) else "hit"
        lo = {13: 5, 14: 5, 15: 4, 16: 4, 17: 3}.get(total, 99)
        if can_double and lo <= d <= 6:
            return "double"
        return "hit"
    if total >= 17:
        return "stand"
    if 13 <= total <= 16:
        return "stand" if d <= 6 else "hit"
    if total == 12:
        return "stand" if 4 <= d <= 6 else "hit"
    if total == 11:
        return "double" if can_double and d != 11 else "hit"
    if total == 10:
        return "double" if can_double and d <= 9 else "hit"
    if total == 9:
        return "double" if can_double and 3 <= d <= 6 else "hit"
    return "hit"
