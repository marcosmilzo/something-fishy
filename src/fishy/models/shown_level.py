"""Judge a player at the level he shows, not at his account's rating (owner's decision, 2026-12-27; docs/critical-moments.md).

Two stories for the same games are compared:
  honest   one honest rating, at or above the account's, explains all his moves
  helped   the same, but from some game on a share of his (critical) moves came from an engine
Both may use any level from the account's rating up to 800 points above it, each level counted the same. So being stronger than the account explains good play
without help, and only what no honest level explains counts. Levels below the account are not used: they could only make a player look worse.
The score is the log of how much better the second story fits. Nothing is learned from cheaters.
"""

from __future__ import annotations

import numpy as np
from scipy.special import logsumexp

LEVELS = np.arange(0, 801, 100)  # points above the account's rating


def between(chances: dict[int, np.ndarray], up: float, start: np.ndarray) -> np.ndarray:
    """Chances of all legal moves at ``up`` points above the account, from the readings around it (straight line in log chance, summing to 1 again)."""
    known = sorted(chances)
    if up in chances:
        return chances[up]
    a = max(k for k in known if k < up)
    b = min(k for k in known if k > up)
    t = (up - a) / (b - a)
    p = np.exp((1 - t) * np.log(np.maximum(chances[a], 1e-9)) + t * np.log(np.maximum(chances[b], 1e-9)))
    size = np.diff(np.r_[start, len(p)])
    return p / np.repeat(np.add.reduceat(p, start), size)


def account_score(honest: np.ndarray, helped: np.ndarray, min_games: int = 5) -> np.ndarray:
    """One score per account. honest: (levels, accounts, games), log chance of his moves in each game.
    helped: (shares, levels, accounts, games), log of how much likelier the game becomes when that share of the moves is helped."""
    total = honest.sum(-1)
    tail = np.cumsum(helped[..., ::-1], -1)[..., min_games - 1 :]  # help from some game on until the last one
    with_help = logsumexp(total[None, :, :, None] + tail, axis=(0, 1, 3)) - np.log(tail.shape[0] * tail.shape[3])
    return with_help - logsumexp(total, axis=0)


def level_shown(honest: np.ndarray) -> np.ndarray:
    """Average level above the account, if everything was honest."""
    total = honest.sum(-1)
    w = np.exp(total - logsumexp(total, axis=0))
    return LEVELS @ w
