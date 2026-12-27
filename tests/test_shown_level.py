"""Made-up players: the level must be found, a stronger honest player must stay clear, a helped one must stand out."""

import numpy as np

from fishy.models.human_evidence import RATES
from fishy.models.shown_level import LEVELS, account_score, between, level_shown

MOVES, GAMES = 20, 50


def chances(rng, n):
    """Ten legal moves per position; a stronger player prefers the better ones more. (levels, positions, moves)"""
    cost = np.sort(rng.exponential(1.5, (n, 10)), 1)
    cost[:, 0] = 0
    p = np.exp(-cost[None] * (0.6 + LEVELS[:, None, None] / 800))
    return p / p.sum(2, keepdims=True)


def account(rng, level, help_share):
    p = chances(rng, MOVES * GAMES)
    move = np.array([rng.choice(10, p=q) for q in p[level]])
    move = np.where(rng.random(len(move)) < help_share, 0, move)
    own = p[:, np.arange(len(move)), move]
    engine = np.where(move == 0, 1.0, 1e-3)
    share = np.array(RATES)[:, None, None]
    honest, helped = np.log(own), np.log(1 - share + share * engine / own)
    return honest.reshape(len(LEVELS), 1, GAMES, MOVES).sum(-1), helped.reshape(len(RATES), len(LEVELS), 1, GAMES, MOVES).sum(-1)


def test_level_is_found_and_only_help_stands_out():
    rng = np.random.default_rng(0)
    stronger, helped = account(rng, 4, 0), account(rng, 0, 0.25)
    assert abs(level_shown(stronger[0])[0] - 400) < 150
    assert account_score(*stronger)[0] < 1
    assert account_score(*helped)[0] > 5


def test_levels_in_between_sum_to_one():
    rng, start = np.random.default_rng(1), np.array([0, 3])
    a, b = rng.dirichlet(np.ones(3), 2).ravel(), rng.dirichlet(np.ones(3), 2).ravel()
    p = between({0: a, 400: b}, 100, start)
    assert np.allclose(np.add.reduceat(p, start), 1)
    assert (np.abs(p - a).sum() < np.abs(p - b).sum()) and np.allclose(between({0: a, 400: b}, 400, start), b)
