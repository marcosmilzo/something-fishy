"""Estimates used in docs/chesscom-critique.md: how much selective cheating a Strength-Score-like number can see, and what a
small false positive rate means at Chess.com's size. Arithmetic on published or measured inputs, not a measurement.

    uv run python scripts/analysis/chesscom_critique_numbers.py
"""

from statistics import NormalDist

import numpy as np

N = NormalDist()
SLOPE = 1.275  # strength points per point of engine first-choice match (strength_score_fit.py)
SD_EVENT, GAMES_EVENT = 5.38, 8.3  # spread of one event around the player's own level (strength_score_fit.py)
MOVES = 31  # counted moves per game (strength_vs_regan.py, from Regan's list)
FOUND_ALONE = 0.30  # ASSUMPTION: chance of finding the engine's move unaided where help is used (hard positions)

print("Selective cheating: k engine moves per game. Shift of the score, and share caught at 1% / 0.1% false positives")
print("(assumes normal scores and chance that shrinks with the number of games, which is favourable to the detector)")
for games in (9, 30, 50):
    sd = SD_EVENT * np.sqrt(GAMES_EVENT / games)
    for k in (1, 2, 3, 5):
        shift = SLOPE * 100 * k * (1 - FOUND_ALONE) / MOVES
        caught = [1 - N.cdf(N.inv_cdf(1 - f) - shift / sd) for f in (0.01, 0.001)]
        print(f"  {games:>3} games, {k} moves: +{shift:4.1f} points = {shift / sd:4.1f} sd -> {caught[0]:5.0%} / {caught[1]:5.0%}")

active = 152_000 / 0.0052  # Fair Play update January 2026: 152,000 closures = 0.52% of active users
print(f"\nActive users implied by the January 2026 update: {active / 1e6:.0f} million a month")
for fpr in (0.001, 0.0001, 0.00001):
    wrong = fpr * active
    print(f"  false positive rate {fpr:.3%} of accounts per month -> {wrong:,.0f} honest players closed = {wrong / 152_000:.1%} of closures")
print(f"Appeals: 0.2% of 28,000 = {0.002 * 28_000:.0f} accepted")
