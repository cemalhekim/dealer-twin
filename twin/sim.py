"""Round-level discrete-event model of the automated dealer.

Two clocks run side by side:
  * the studio clock (commands, decisions, studio windows), and
  * the robot clock `self.rt` (the arm can only do one thing at a time).
A card's DT1 is the gap between its studio command and the moment its index
corner is uncovered on the felt.
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict

from .model import (Sampler, Shoe, Table, basic_strategy, card_value, dist, hand_total,
                    is_blackjack, move_ms)

PAD, SCOOP = "pad", "scoop"


class Twin:
    def __init__(self, params: dict, seed: int = 7, log_rounds: int = 0):
        self.P = params
        self.rng = random.Random(seed)
        self.S = Sampler(self.rng)
        self.table = Table(params["geometry"])
        self.profile = params["motion"]["profiles"][params["motion"]["profile"]]
        self.n_pads = params["eoat"]["n_pads"]
        self.topup = params["eoat"]["topup"]
        if self.topup not in ("empty", "always"):
            raise ValueError("eoat.topup must be 'empty' or 'always'")
        if not 1 <= self.n_pads <= 3:
            raise ValueError("n_pads must be 1..3 (the hole card is always picked after the first trip)")
        self.rule = params["game"]["rule"]
        if self.rule not in ("peek", "enhc"):
            raise ValueError("game.rule must be 'peek' or 'enhc'")

        self.t = 0.0                    # studio clock (ms)
        self.rt = 0.0                   # robot is free from this time on
        self.rp = self.table.shoe       # robot (paddle) position
        self.tool = PAD
        self.carried: list[dict] = []   # cards on the pads, in shoe order
        self.shoe_count = 0
        self.shoe = self._new_shoe()
        self.ledger = Counter()

        self.metrics: dict[str, list] = defaultdict(list)
        self.faults = Counter()
        self.log_rounds = log_rounds
        self.round_no = 0
        self.events: list[dict] = []
        self.ledger_ok = True
        self.occupied: list[tuple] = []  # (x, y, 'p'|'d', zone label) placed this round

    # ------------------------------------------------------------------ helpers

    @property
    def logging(self) -> bool:
        return self.round_no <= self.log_rounds

    def ev(self, kind: str, t: float, **data) -> None:
        if self.logging:
            self.events.append({"t": round(t, 1), "kind": kind, **data})

    def _new_shoe(self) -> Shoe:
        self.shoe_count += 1
        g = self.P["game"]
        return Shoe(self.rng, g["decks"], g["penetration"], self.shoe_count)

    def check_ledger(self) -> None:
        total = (self.shoe.remaining + len(self.carried) + self.ledger["table"]
                 + self.ledger["discard"] + self.ledger["reject"])
        if total != self.shoe.size:
            self.ledger_ok = False
            raise AssertionError(f"ledger broken: {total} != {self.shoe.size} ({dict(self.ledger)})")

    def move(self, to, tool: str | None = None) -> None:
        """Move the robot from where it is to `to`, starting when it is free."""
        tool = tool or self.tool
        if tool != self.tool:
            t0 = self.rt
            self.rt += self.S(self.P["eoat"]["tool_switch_ms"])
            self.ev("tool", t0, t1=self.rt, tool=tool)
            self.tool = tool
        d = dist(self.rp, to)
        if d <= 0:
            return
        t0 = self.rt
        self.rt += move_ms(d, self.profile)
        self.ev("move", t0, t1=self.rt, frm=self.rp, to=to, tool=self.tool)
        self.rp = to

    def wait_until(self, t: float) -> None:
        self.rt = max(self.rt, t)

    # ------------------------------------------------------------------ card source

    def restock(self, n: int, hole_index: int | None = None) -> None:
        """Go to the shoe box and pick up to `n` cards, one after another.

        hole_index: position (0-based, within this trip) of a card that must be
        flipped face-down inside the box before it is picked.
        """
        n = min(n, self.n_pads - len(self.carried), self.shoe.remaining)
        if n <= 0:
            return
        e = self.P["elements"]
        self.move(self.table.shoe, PAD)
        read_done = self.rt  # top card already read while the pad was away
        for k in range(n):
            if k > 0:
                shift = move_ms(self.P["eoat"]["pad_pitch_m"], self.profile)
                self.rt += shift
            self.wait_until(read_done)
            while True:
                if self.S.chance(self.P["faults"]["missed_pick_prob"]):
                    self.faults["missed_pick"] += 1
                    self.rt += self.S(self.P["faults"]["missed_pick_recovery_ms"])
                    continue
                if self.S.chance(self.P["faults"]["double_pick_prob"]) and self.shoe.remaining >= 2:
                    # both cards go unread into the box's reject slot, then re-pick
                    self.faults["double_pick"] += 1
                    for _ in range(2):
                        self.shoe.take()
                        self.ledger["reject"] += 1
                    self.rt += self.S(self.P["faults"]["double_pick_recovery_ms"])
                    if self.shoe.remaining == 0:
                        return
                    continue
                break
            t_pick0 = self.rt
            self.rt += self.S(e["pick_from_stack_ms"])
            seq, card = self.shoe.take()
            face_up = not (hole_index is not None and k == hole_index)
            self.carried.append({"seq": seq, "card": card, "face_up": face_up})
            self.ev("pick", t_pick0, t1=self.rt, seq=seq, pad=len(self.carried) - 1)
            # the next top card is exposed now: read it (and flip it if it is the hole card)
            read_done = self.rt + self.S(e["top_card_read_ms"])
            if hole_index is not None and k + 1 == hole_index:
                read_done += self.S(e["hole_flip_in_box_ms"])
        self.check_ledger()

    def need_card(self, refill: int | None = None, hole_index: int | None = None) -> dict:
        if not self.carried:
            self.restock(refill or self.n_pads, hole_index)
        if not self.carried:
            raise RuntimeError("no card available")
        return self.carried.pop(0)

    def place(self, card: dict, target, label: str) -> float:
        """Place the first carried card at `target`; returns the time it is visible."""
        e = self.P["elements"]
        self.move(target, PAD)
        self.rt += self.S(e["place_ms"])
        uncover = move_ms(e["uncover_distance_m"], self.profile) + self.S(e["uncover_extra_ms"])
        self.rt += uncover
        self.ledger["table"] += 1
        self.occupied.append((target[0], target[1], "d" if label == "D" else "p", label))
        self.ev("place", self.rt, seq=card["seq"], card=card["card"], pos=target,
                face_up=card["face_up"], label=label)
        return self.rt

    # ------------------------------------------------------------------ round

    def occupancy(self) -> list[int]:
        g = self.P["game"]
        spots = list(range(len(self.P["geometry"]["spot_angles_deg"])))
        if self.S.chance(g["occupancy_full_table_share"]):
            return spots
        k = self.rng.randint(1, len(spots) - 1)
        return sorted(self.rng.sample(spots, k))

    def play_round(self) -> None:
        self.round_no += 1
        g, e = self.P["game"], self.P["elements"]
        active = self.occupancy()
        t_open = self.t
        self.ev("state", t_open, state="ROUND_OPEN", round=self.round_no, spots=[s + 1 for s in active])

        # betting window: pre-pick the first trip (untimed for KPIs)
        self.wait_until(t_open)
        self.restock(self.n_pads)
        first = self.table.player_card(active[0], 0, 1, 0)
        self.move(self.table.hover(first), PAD)
        self.t = t_open + g["betting_window_ms"]

        # ---------------- initial deal
        t_cmd = self.t
        self.ev("state", t_cmd, state="INITIAL_DEAL")
        hands = {s: [[]] for s in active}
        dealer: list[str] = []
        targets: list[tuple[str, int, int]] = (
            [("p", s, 0) for s in active] + [("d", -1, 0)] + [("p", s, 1) for s in active])
        if self.rule == "peek":
            targets.append(("d", -1, 1))
        hole_pos = len(targets) - 1 if self.rule == "peek" else None

        self.wait_until(t_cmd + self.S(e["cmd_latency_ms"]))
        visible = []
        for i, (kind, spot, idx) in enumerate(targets):
            if not self.carried:
                remaining = len(targets) - i
                hole_in_trip = hole_pos - i if hole_pos is not None and hole_pos - i < self.n_pads else None
                self.restock(min(self.n_pads, remaining), hole_in_trip)
            card = self.carried.pop(0)
            if kind == "p":
                pos = self.table.player_card(spot, 0, 1, idx)
                hands[spot][0].append(card["card"])
                label = f"S{spot + 1}"
            else:
                pos = self.table.dealer_card(idx)
                dealer.append(card["card"])
                label = "D"
                if i == hole_pos and card["face_up"]:
                    raise AssertionError("hole card was not flipped")
            visible.append(self.place(card, pos, label))
        self.check_ledger()
        n0 = len(targets)
        dt2 = (visible[-1] - t_cmd) / n0
        gaps = [visible[0] - t_cmd] + [b - a for a, b in zip(visible, visible[1:])]
        self.metrics["DT2"].append(dt2)
        self.metrics["DT3"].append(max(gaps))
        self.metrics["DT2_by_spots"].append((len(active), dt2))
        self.t = visible[-1]
        self.ev("metric", self.t, name="DT2", value=round(dt2, 1))

        hole_face_down = self.rule == "peek"
        up = dealer[0]
        dealer_bj = False
        if self.rule == "peek" and card_value(up) in (10, 11):
            self.t += e["peek_fixed_ms"]
            self.ev("state", self.t, state="PEEK")
            dealer_bj = is_blackjack(dealer)

        # ---------------- player turns
        if not dealer_bj:
            self.player_turns(active, hands, up)

        # ---------------- dealer turn
        all_bust = all(hand_total(h)[0] > 21 for s in active for h in hands[s])
        self.dealer_turn(dealer, hole_face_down, draw=not all_bust and not dealer_bj)

        # ---------------- settle, cleanup
        self.t += g["settle_ms"]
        self.cleanup()

        # ---------------- shoe change
        if self.shoe.cut_reached:
            self.shoe_change()
        self.metrics["round_ms"].append(self.t - t_open)

    def player_turns(self, active: list[int], hands: dict, up: str) -> None:
        g, e = self.P["game"], self.P["elements"]
        self.ev("state", self.t, state="PLAYER_TURNS")
        for spot in active:
            h = 0
            splits = 0
            while h < len(hands[spot]):
                hand = hands[spot][h]
                split_aces = splits > 0 and hand[0][0] == "A"
                if len(hand) == 1:  # second card of a split hand, dealt automatically
                    self.hit(spot, h, hands, self.t, "split")
                    if split_aces:
                        h += 1
                        continue
                while not split_aces:
                    if is_blackjack(hand) and len(hands[spot]) == 1:
                        break
                    total, _ = hand_total(hand)
                    if total >= 21:
                        break
                    action = basic_strategy(hand, up, splits < g["max_splits"] and len(hands[spot]) == 1,
                                            len(hand) == 2)
                    # the robot uses the decision window to restock and hover
                    nxt = self.table.player_card(spot, h, len(hands[spot]), len(hand))
                    if not self.carried or (self.topup == "always" and len(self.carried) < self.n_pads):
                        self.wait_until(self.t)
                        self.restock(self.n_pads)
                    self.move(self.table.hover(nxt), PAD)
                    t_cmd = self.t + self.S(g["decision_ms"])
                    self.ev("decision", t_cmd, spot=spot + 1, hand=h, action=action)
                    if action == "stand":
                        self.t = t_cmd
                        break
                    if action == "split":
                        self.split(spot, hands, t_cmd)
                        splits += 1
                        hand = hands[spot][h]
                        self.hit(spot, h, hands, self.t, "split")
                        split_aces = hand[0][0] == "A"
                        continue
                    self.hit(spot, h, hands, t_cmd, "double" if action == "double" else "hit")
                    if action == "double":
                        break
                h += 1

    def hit(self, spot: int, h: int, hands: dict, t_cmd: float, kind: str) -> None:
        e = self.P["elements"]
        hand = hands[spot][h]
        target = self.table.player_card(spot, h, len(hands[spot]), len(hand))
        self.wait_until(t_cmd + self.S(e["cmd_latency_ms"]))
        card = self.need_card()
        vis = self.place(card, target, f"S{spot + 1}")
        hand.append(card["card"])
        self.metrics["DT1"].append(vis - t_cmd)
        self.metrics[f"DT1_{kind}"].append(vis - t_cmd)
        self.t = vis

    def split(self, spot: int, hands: dict, t_cmd: float) -> None:
        """SPLIT_REARRANGE: lift the pair's second card and put it on the new hand."""
        e = self.P["elements"]
        hand = hands[spot][0]
        moved = hand.pop()
        old = self.table.player_card(spot, 0, 1, 1)
        hands[spot] = [hand, [moved]]
        new = self.table.player_card(spot, 1, 2, 0)
        self.wait_until(t_cmd + self.S(e["cmd_latency_ms"]))
        self.move(old, PAD)
        self.rt += self.S(e["split_pick_ms"])
        self.move(new, PAD)
        self.rt += self.S(e["place_ms"])
        self.ev("rearrange", self.rt, frm=old, to=new, card=moved)
        self.metrics["split_rearrange"].append(self.rt - t_cmd)
        self.t = self.rt

    def dealer_turn(self, dealer: list[str], hole_face_down: bool, draw: bool) -> None:
        e = self.P["elements"]
        self.ev("state", self.t, state="DEALER_TURN")
        t_cmd = self.t
        self.wait_until(t_cmd + self.S(e["cmd_latency_ms"]))
        if hole_face_down and draw and self.topup == "always" and len(self.carried) < self.n_pads:
            self.restock(self.n_pads)  # top up before the reveal, which has no time target
        if hole_face_down:
            hole = self.table.dealer_card(1)
            self.move(hole, SCOOP)
            self.rt += self.S(e["scoop_reveal_ms"])
            self.ev("reveal", self.rt, pos=hole, card=dealer[1])
            self.metrics["reveal"].append(self.rt - t_cmd)
            self.t = self.rt
        else:  # ENHC: the dealer's second card is dealt now, face up
            self.dealer_draw(dealer, t_cmd)
        if not draw:
            return
        h17 = self.P["game"]["dealer_hits_soft_17"]
        while True:
            total, soft = hand_total(dealer)
            if total < 17 or (h17 and total == 17 and soft):
                self.dealer_draw(dealer, self.t)
            else:
                break

    def dealer_draw(self, dealer: list[str], t_cmd: float) -> None:
        e = self.P["elements"]
        self.wait_until(t_cmd + self.S(e["cmd_latency_ms"]))
        card = self.need_card()
        vis = self.place(card, self.table.dealer_card(len(dealer)), "D")
        dealer.append(card["card"])
        self.metrics["DT1"].append(vis - t_cmd)
        self.metrics["DT1_dealer"].append(vis - t_cmd)
        self.t = vis

    # ------------------------------------------------------------------ cleanup

    def cleanup(self) -> None:
        """Scoop sweep: dealer zone first, then the player arc, then dump into the bin."""
        e, sc = self.P["elements"], self.P["scoop"]
        t_cmd = self.t
        self.ev("state", t_cmd, state="CLEARING")
        self.wait_until(t_cmd + self.S(e["cmd_latency_ms"]))
        positions = list(self.occupied)
        n_cards = self.ledger["table"]
        sweep_speed = sc["sweep_speed_mps"]

        def lower():
            self.rt += self.S(sc["lower_ms"])

        def raise_():
            self.rt += self.S(sc["raise_ms"])

        def sweep_to(p):
            d = dist(self.rp, p)
            t0 = self.rt
            self.rt += d / sweep_speed * 1000.0
            self.ev("move", t0, t1=self.rt, frm=self.rp, to=p, tool=SCOOP, sweep=True)
            self.rp = p

        dealer_pts = sorted([p for p in positions if p[2] == "d"], key=lambda p: p[0])
        player_pts = sorted([p for p in positions if p[2] == "p"], key=lambda p: self.table.angle(p[:2]))
        cleared = []
        if sc["mode"] == "arc":
            for group in (dealer_pts, player_pts):
                if not group:
                    continue
                self.move(group[0][:2], SCOOP)
                lower()
                for p in group:
                    sweep_to(p[:2])
                    cleared.append((self.rt, p))
                raise_()
        elif sc["mode"] == "radial":
            zones: dict = defaultdict(list)
            for p in positions:
                zones[p[3]].append(p)
            for key in sorted(zones, key=lambda z: self.table.angle(zones[z][0][:2])):
                pts = zones[key]
                outer = max(pts, key=lambda p: self.table.radius(p[:2]))
                self.move(outer[:2], SCOOP)
                lower()
                r = self.table.radius(outer[:2])
                k = max(0.0, (r - self.P["scoop"]["radial_stroke_m"])) / r
                end = (self.table.j1[0] + (outer[0] - self.table.j1[0]) * k,
                       self.table.j1[1] + (outer[1] - self.table.j1[1]) * k)
                sweep_to(end)
                cleared += [(self.rt, p) for p in pts]
                raise_()
        else:
            raise ValueError("scoop.mode must be 'arc' or 'radial'")
        misses = sum(1 for _ in range(n_cards) if self.S.chance(sc["miss_prob_per_card"]))
        for _ in range(misses):
            self.faults["scoop_miss"] += 1
            self.rt += self.S(sc["repass_ms"])
        for t, p in cleared:
            self.ev("collected", t, pos=p[:2])
        self.move(self.table.bin, SCOOP)
        self.rt += self.S(sc["dump_ms"])
        self.rt += self.S(e["vision_check_ms"])
        self.ledger["discard"] += self.ledger["table"]
        self.ledger["table"] = 0
        self.check_ledger()
        self.occupied.clear()
        tc = self.rt - t_cmd
        self.metrics["TC"].append(tc)
        self.t = self.rt
        self.ev("cleared", self.t, value=round(tc, 1))

    def shoe_change(self) -> None:
        e, sc = self.P["elements"], self.P["shoe_change"]
        t0 = self.t
        self.ev("state", t0, state="SHOE_CHANGE")
        self.wait_until(t0)
        # carried cards of the old shoe are burned unexposed into the bin
        if self.carried:
            self.move(self.table.bin, PAD)
            self.rt += self.S(e["place_ms"])
            self.ledger["discard"] += len(self.carried)
            self.ev("burn", self.rt, n=len(self.carried))
            self.carried.clear()
        self.rt += self.S(sc["box_swap_ms"])
        self.shoe = self._new_shoe()
        self.ledger = Counter()
        for _ in range(sc["burn_cards"]):
            self.restock(1)
            self.move(self.table.bin, PAD)
            self.rt += self.S(e["place_ms"])
            self.ledger["discard"] += len(self.carried)
            self.ev("burn", self.rt, n=len(self.carried))
            self.carried.clear()
        self.restock(self.n_pads)  # pipeline refill: first trip staged
        self.check_ledger()
        self.metrics["SC"].append(self.rt - t0)
        self.t = self.rt
        self.ev("state", self.t, state="SHOE_READY", shoe=self.shoe.shoe_id)

