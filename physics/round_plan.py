"""One reproducible seven-seat S17 round. Card order drives both physics and playback."""
from twin.model import basic_strategy, hand_total, is_blackjack

# First lap, second lap, player draws and finally the dealer draw.
SHOE_ORDER = "Ts 5h 6c Ad Kh 9d Qc 6d 8h 3d 5c Ks 7c Qs Jd Tc Jh Td 3s".split()
HOLE = 15
N_CARDS = len(SHOE_ORDER)
INITIAL = HOLE + 1
SUITS = dict(zip("shdc", "♠♥♦♣"))


def name(i):
    return f"c{i+1:02d}"


def rank(i):
    r, suit = SHOE_ORDER[i]
    return ("10" if r == "T" else r) + SUITS[suit]


def total(indices):
    return hand_total([SHOE_ORDER[i] for i in indices])[0]


def round_plan():
    hands = [[i, i+8] for i in range(7)]
    dealer = [7, HOLE]
    seats = list(range(8))*2
    actions = []
    stakes = [1]*7
    for seat, hand in enumerate(hands):
        while True:
            cards = [SHOE_ORDER[i] for i in hand]
            action = ("blackjack" if is_blackjack(cards) else
                      basic_strategy(cards, SHOE_ORDER[7], can_split=False, can_double=len(hand)==2))
            draw = None
            if action in ("hit", "double"):
                draw = len(seats)
                seats.append(seat)
                hand.append(draw)
            if action == "double":
                stakes[seat] = 2
            actions.append((seat, action, draw))
            if action != "hit" or total(hand) >= 21:
                break
    while total(dealer) < 17:
        dealer.append(len(seats))
        seats.append(7)
    assert len(seats) == N_CARDS
    results = []
    for i, hand in enumerate(hands):
        points, house = total(hand), total(dealer)
        natural = is_blackjack([SHOE_ORDER[j] for j in hand])
        # Net result in units, including a 3:2 natural in this example.
        if natural:
            result, net = "Blackjack", 1.5
        elif points > 21 or points < house <= 21:
            result, net = "Kaybetti", -stakes[i]
        elif points == house:
            result, net = "Berabere", 0
        else:
            result, net = "Kazandı", stakes[i]
        results.append({"total": points, "stake": stakes[i], "result": result, "net": net})
    return seats, actions, dealer, results
