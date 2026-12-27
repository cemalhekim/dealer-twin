"""Time table: every card gets a fixed itinerary; zones, crossings and gates are reserved so that no two cards need the same
part in different states. The physics later follows this table with limited motors and real contact."""
import bisect, math
from functools import lru_cache
import numpy as np
from .params import P, DEG
from . import net

@lru_cache(None)
def leg(p, key, mode):
    """mode: '' stop to stop, 'lay' ends with the card on the belt, 'pull' starts on the belt, 'both', 'drop' ends in the discard box."""
    q = net.paths(p)[key]; s0, s1, v0, v1 = 0.0, q.L, 0.0, 0.0
    tail_out = q.L - 0.075 + p.card_w / 2
    slow = tail_out - p.slow_in
    if mode in ('pull', 'both'): s0 = 0.075 - (p.card_w / 2 - p.bite); v0 = p.v_bite
    if mode in ('lay', 'both'): s1 = tail_out + 0.002; v1 = p.v_out
    if mode == 'drop': s1 = q.L - (p.y_disc - 0.738); v1 = p.v_disc
    vm = np.interp(np.arange(0, q.L + 1e-9, .0005), q.s, q.vm)
    def cap(s):
        v = np.interp(s, q.s, q.vm)
        if mode in ('lay', 'both'): v = np.where(s >= slow, p.v_out, v)
        if mode == 'drop': v = np.where(s > q.L - .10, np.minimum(v, 2.4), v)
        return v
    s = np.append(np.arange(s0, s1, net.DS), s1); s = s[np.concatenate([[True], np.diff(s) > 1e-7])]
    v = cap(s); v[0] = min(v[0], v0); v[-1] = min(v[-1], v1); ds = np.diff(s); A = np.where((mode in ('pull', 'both')) & (s[:-1] < s0 + .055), p.acc_pull, p.acc)
    for k in range(1, len(s)): v[k] = min(v[k], math.sqrt(v[k - 1] ** 2 + 2 * A[k - 1] * ds[k - 1]))
    for k in range(len(s) - 2, -1, -1): v[k] = min(v[k], math.sqrt(v[k + 1] ** 2 + 2 * p.acc * ds[k]))
    t = np.concatenate([[0], np.cumsum(2 * ds / np.maximum(v[1:] + v[:-1], 1e-9))])
    use = []
    for res, st, a0, a1 in net.marks(p, key):
        if a1 <= s0 or a0 >= s1: continue
        ti, to = np.interp(max(a0, s0), s, t), np.interp(min(a1, s1), s, t)
        ei, eo = a0 <= s0, a1 >= s1
        if mode in ('lay', 'both') and res[0] == 'R' and st > 0 and to > t[-1] - .02: to = t[-1] + p.run_on; eo = False
        if isinstance(st, float): use.append((res, st * np.interp(max(a0, s0), s, v), st * np.interp(min(a1, s1), s, v), ti, to, st, ei, eo))
        else: use.append((res, st, st, ti, to, None, ei, eo))
    return dict(key=key, s=s, v=v, t=t, T=t[-1], use=use, t_slow=float(np.interp(slow, s, t)) if mode in ('lay', 'both') else None)


class Table:
    def __init__(self, p: P):
        self.p = p; self.res = {}; self.cards = {}; self.belts = {}; self.lays = []; self.moves = []; self.hold = {}

    def need(self, r, a, b):
        """Smallest pause between two uses of a part."""
        p = self.p
        if r[0] == 'H': return 0.0 if a == b else p.t_hub
        if r[0] == 'G': return 0.0 if a == b else p.t_gate
        return abs(a - b) / p.acc_motor * 1.15 + 0.004

    def uses(self, legs):
        out = []; t = 0.0
        for g, dwell in legs:
            for r, a, b, ti, to, sg, ei, eo in g['use']:
                out.append((r, a, b, t + ti, t + to + (dwell if eo else 0), sg))
            t += g['T'] + dwell
        out.sort(key=lambda u: (str(u[0]), u[3])); m = []
        for u in out:
            if m and m[-1][0] == u[0] and u[3] <= m[-1][4] + 1e-6 and (u[5] is not None or m[-1][2] == u[1]):
                m[-1] = (u[0], m[-1][1], u[2] if u[4] >= m[-1][4] else m[-1][2], m[-1][3], max(u[4], m[-1][4]), u[5])
            else: m.append(u)
        return m, t

    def clash(self, card, uses, t0):
        """0 if free, else a lower bound for the extra delay."""
        for r, a, b, ti, to, sg in uses:
            for c, a2, b2, i2, o2 in self.res.get(r, ()):
                if c == card and o2 == math.inf: continue
                if t0 + ti >= o2 + self.need(r, b2, a) or t0 + to + self.need(r, b, a2) <= i2: continue
                if o2 == math.inf: return math.inf
                return max(o2 + self.need(r, b2, a) - t0 - ti, 1e-4)
        return 0

    def place(self, card, legs, t0, hold=False, dry=False):
        legs = [(leg(self.p, k, m), d) for k, m, d in legs]
        uses, T = self.uses(legs)
        while True:
            d = self.clash(card, uses, t0)
            if d == 0: break
            if d == math.inf: raise RuntimeError(f'blocked by a waiting card: {card} {legs[0][0]["key"]}')
            t0 += d + 1e-5
        if dry: return t0, t0 + T, legs
        for r in self.hold.pop(card, ()):                    # the waiting place is given up when the card leaves
            self.res[r[0]] = [(c, a, b, i, (max(i, t0) if (c == card and o == math.inf) else o)) for c, a, b, i, o in self.res[r[0]]]
        for r, a, b, ti, to, sg in uses: self.res.setdefault(r, []).append((card, a, b, t0 + ti, t0 + to))
        if hold:
            h = []
            for r, a, b, ti, to, sg in uses:
                if to >= T - 1e-6: self.res[r].append((card, 0.0 if sg is not None else b, 0.0 if sg is not None else b, t0 + T, math.inf)); h.append((r,))
            self.hold[card] = h
        t = t0; tr = self.cards.setdefault(card, [])
        for g, d in legs: tr.append((t, g)); t += g['T'] + d
        return t0, t0 + T, legs

    # ---------- belts ----------
    def belt(self, mod, t0, dist, v=None, a=None):
        """Trapezoid move."""
        p = self.p; v = v or p.v_step; a = a or p.acc_belt; sg = math.copysign(1, dist); d = abs(dist)
        if d < v * v / a: v = math.sqrt(d * a)
        ta = v / a
        t1 = t0 + 2 * ta + (d - v * ta) / v
        L = self.belts.setdefault(mod, [])
        if L and t0 < L[-1][1] - 1e-6: raise RuntimeError(f'belt {mod} busy')
        L.append((t0, t1, sg * v, a)); return t0, t1

    def belt_free(self, mod): return self.belts.get(mod, [(0, 0)])[-1][1]


def belt_v(moves, t):
    for t0, t1, v, a in moves:
        if t0 < t < t1: return math.copysign(min(abs(v), a * (t - t0), a * (t1 - t)), v)
    return 0.0


class Game:
    """Round logic on top of the time table."""
    def __init__(self, p: P, t0=0.3, react=0.7):
        self.p, self.tb, self.react = p, Table(p), react
        self.n = 0; self.hands = {}; self.t = t0; self.phases = []; self.waiting = None; self.last_rest = t0; self.t0 = t0; self.where = {}
        self.pulls = []
        v = min(p.v_step, math.sqrt(p.index * p.acc_belt)); self.step = p.index / v + v / p.acc_belt; self.off = {}

    # belts pull the older cards; a lay reserves the belt first
    def _lay(self, card, mod, legs, t0, order=0.0):
        tb, p = self.tb, self.p
        while True:
            a, b, L = tb.place(card, legs, t0, dry=True)
            start = b + p.t_drop; rest = start + self.step
            w = max(tb.belt_free(mod) + 1e-3 - start, order - rest)
            if w <= 1e-6: break
            t0 = a + w
        tb.place(card, legs, t0); _, t1 = tb.belt(mod, start, p.index, v=p.v_step)
        self.last_rest = t1; return a, t1

    def route(self, mod, src):
        row, s = mod; h = self.p.t_hub
        if row == 'D': return [((src, 'D'), '', h), (('D', 'up'), 'lay', 0)]
        if s >= 3: return [((src, row), '', h), ((row, s, 'up'), 'lay', 0)]
        return [((src, row), '', h), ((row, s, 'over'), '', 0.004), ((row, s, 'up'), 'lay', 0)]

    def stage(self, t, spot='W'):
        """Next card out of the shoe to a waiting place."""
        c = self.n; self.n += 1; tb = self.tb
        while True:
            try: a, b, _ = tb.place(c, [(('shoe', spot), '', 0)], t, hold=True); break
            except RuntimeError: t += .02
        self.waiting = (c, spot, b); return b

    def move_stage(self, t, spot):
        c, at, tb0 = self.waiting
        if at == spot: return tb0
        a, b, _ = self.tb.place(c, [((at, spot), '', 0)], max(t, tb0), hold=True); self.waiting = (c, spot, b); return b

    def give(self, mod, t, kind, req=None, down=False, order=0.0, k=None):
        c, at, tb0 = self.waiting; self.waiting = None
        row, s = mod; h = self.p.t_hub
        if down: legs = [((at, 'D'), '', h), (('D', 'turn'), 'lay', 0)]
        else:
            legs = self.route(mod, at)
            if at == row: legs = legs[1:]; self_dw = h
        t = max(t, tb0) + (h if at == row else 0)            # crossing change for a card that waits on it
        a, r = self._lay(c, mod, legs, t, order)
        H = self.hands.setdefault(mod, []); H.append(c)
        self.tb.lays.append(dict(i=c, row=row, seat=s, k=len(H) - 1, up=not down, kind=kind, req=req, start=a, plan=r)); return r

    def deal(self, seats=range(7)):
        tb, p = self.tb, self.p; t = self.t
        self.stage(t - .28, 'A'); self.phases.append((t, 'deal', 'Dağıtım')); self.t_start = t; r = t
        seq = [(('A', s), False) for s in seats] + [(('D', 7), False)] + [(('A', s), False) for s in seats] + [(('D', 7), True)]
        for k, (mod, down) in enumerate(seq):
            if down: tb.belt(mod, tb.belt_free(mod) + .02, p.d_gap, v=.36)
            r = self.give(mod, t, 'initial', down=down, order=r + .10 if k else 0)
            if k < len(seq) - 1: self.stage(tb.cards[self.n - 1][-1][0] if False else tb.lays[-1]['start'], 'W')
        self.hole = tb.lays[-1]['i']; self.t = r
        self.stage(tb.lays[-1]['start'], 'W'); b = self.move_stage(tb.lays[-1]['start'], 'A'); self.t = max(self.t, b)
        return r

    def hit(self, mod, text=None, react=None):
        if mod[0] == 'A' and self.waiting[1] == 'B': self.move_stage(self.t, 'A')
        if mod[0] == 'B': self.move_stage(self.t, 'B')          # the first half of a split hand stands: the waiting card changes its place
        t = max(self.t + (self.react if react is None else react), self.waiting[2])
        if text: self.phases.append((t, 'hit', text))
        self.t = self.give(mod, t, 'demand', req=t)
        self.stage(self.tb.lays[-1]['start'] + .02, 'W')
        self.move_stage(t, mod[0])

    def split(self, s, text=None):
        """Top card goes back under the table and comes up in the split row."""
        tb, p = self.tb, self.p; t = self.t + self.react
        if text: self.phases.append((t, 'split', text))
        self.move_stage(t, 'W')
        c = self.hands['A', s].pop(); h = p.t_hub
        out = ([(('A', s, 'down'), 'pull', h)] if s >= 3 else [(('A', s, 'down'), 'pull', .004), (('A', s, 'back'), '', h)]) + [(('A', 'B'), '', h)]
        out += [(('B', s, 'up'), 'lay', 0)] if s >= 3 else [(('B', s, 'over'), '', .004), (('B', s, 'up'), 'lay', 0)]
        a, r = self._pull_lay(c, ('A', s), ('B', s), out, t)
        self.hands['B', s] = [c]; self.tb.lays.append(dict(i=c, row='B', seat=s, k=0, up=True, kind='split', req=t, start=a, plan=r)); self.t = r
        self.move_stage(r - .15, 'A') if False else self.move_stage(self.tb.res['H', 'B'][-1][4], 'A')

    def _bite(self, tail):
        """Time from the start of the belt until the tail is well inside the nip."""
        v, a = self.p.v_bite, self.p.acc_belt_clear; return (tail + self.p.bite - v * v / 2 / a) / v + v / a

    def _back(self, tail): return tail + self.p.bite + self.p.v_bite ** 2 / 2 / self.p.acc_belt_clear      # full belt travel of a pull

    def _pull_lay(self, c, src, dst, legs, t):
        tb, p = self.tb, self.p; tb_ = self._bite(p.home); t0 = max(t, tb.belt_free(src) + 1e-3) + tb_
        while True:
            a, b, L = tb.place(c, legs, t0, dry=True)
            st = b + p.t_drop
            busy = (a + .262) if src == dst else tb.belt_free(dst) + 1e-3
            if st >= busy: break
            t0 = a + busy - st + 1e-4
        self._reserve_bite(c, src, a - tb_, a)
        tb.place(c, legs, a); _, e = tb.belt(src, a - tb_, -self._back(p.home), v=p.v_bite, a=p.acc_belt_clear)
        tb.belt(src, e + .001, self._back(p.home) - p.index, v=p.v_step)      # the card that stays goes back to its place
        _, r = tb.belt(dst, st, p.index, v=p.v_step)
        self.last_rest = r; return a, r

    def _reserve_bite(self, c, mod, t0, t1):
        self.tb.res.setdefault(('R',) + mod, []).append((c, -self.p.v_bite, -self.p.v_bite, t0, t1)); self.pulls.append((('R',) + mod, t0, t1 + .002))

    def reveal(self):
        t = self.t + self.react; self.phases.append((t, 'reveal', 'Kapalı kart çevrilir')); self.t_reveal = t
        self.move_stage(t - .3, 'W')
        D = ('D', 7); a, r = self._pull_lay(self.hole, D, D, [(('D', 'reveal'), 'both', 0)], t); self.t_reveal_end = r; self.t = r

    def draw(self, text='Krupiye kart çeker'):
        t = self.t
        if text: self.phases.append((t, 'draw', text))
        self.t = self.give(('D', 7), t, 'dealer', req=t); self.stage(self.tb.lays[-1]['start'] + .02, 'W')

    def clear(self):
        """Newest card first, one by one, through the reader into the discard box."""
        tb, p = self.tb, self.p; t = self.t + self.react; self.phases.append((t, 'clear', 'Masa toplanır')); self.t_clear = t; h = p.t_hub; 
        H = {m: list(v) for m, v in self.hands.items() if v}; ready = {m: max(t, tb.belt_free(m) + 1e-3) + self._bite(p.home) for m in H}; tail = {m: p.home for m in H}; end = t; self.order = []
        def legs(m):
            row, s = m
            if row == 'D': return [(('D', 'down'), 'pull', h), (('D', 'disc'), 'drop', 0)]
            if s >= 3: return [((row, s, 'down'), 'pull', h), ((row, 'disc'), 'drop', 0)]
            return [((row, s, 'down'), 'pull', .004), ((row, s, 'back'), '', h), ((row, 'disc'), 'drop', 0)]
        free = {m: 0.0 for m in H}                             # when the exit nip has let the previous card go
        while H:
            best = min(((tb.place(H[m][-1], legs(m), ready[m], dry=True)[:2], -len(H[m]), m) for m in H), key=lambda x: (x[0][1] + .05 * x[1], str(x[2])))
            (a, b), _, m = best; c = H[m].pop(); last = p.bite_last if not H[m] else 0.0; bite = self._bite(tail[m]); self._reserve_bite(c, m, max(a - bite, free[m] + .003), a); tb.place(c, legs(m), a); self.order.append(c)
            free[m] = max(o for q, _, _, i, o in tb.res[('R',) + m] if q == c and i > a - .002 and o < a + .4)
            extra = p.d_gap if m == ('D', 7) and len(H[m]) == 1 else 0.0
            _, t1 = tb.belt(m, a - bite, -self._back(tail[m]) - last, v=p.v_bite, a=p.acc_belt_clear); tail[m] = p.index - p.bite - p.v_bite ** 2 / 2 / p.acc_belt_clear
            if extra: _, t1 = tb.belt(m, t1 + 1e-3, -extra, v=.36)
            ready[m] = max(t1 + 1e-3 + self._bite(tail[m]), free[m] + p.t_nip + p.bite / p.v_bite); end = max(end, b)
            if not H[m]: del H[m]
        self.t = end; self.t_clear_end = end; self.phases.append((end, 'empty', 'Masa boş')); self.hands = {}
        return end - t


def standard(p, react=0.7):
    g = Game(p, react=react); g.deal()
    g.hit(('A', 1), '2. oyuncu: Kart ister'); g.hit(('A', 2), '3. oyuncu: İkiye katlar')
    g.reveal(); g.draw(); g.clear(); return g


if __name__ == '__main__':
    p = P(); g = standard(p)
    pr = g.t_start
    for l in g.tb.lays:
        print(l['i'], l['row'], l['seat'], l['kind'], round(l['plan'], 3), round((l['plan'] - (l['req'] if l['req'] else pr)) * 1e3)); pr = l['plan']
    print('reveal', g.t_reveal_end - g.t_reveal, 'clear', g.t_clear_end - g.t_clear, g.phases)
