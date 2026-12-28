"""The line for a wanted false alarm rate, made from real honest players: each of them counts once, with all his own games and habits.

A 1% line needs the far end of the scores, where even 300 players have only three. So the end is smoothed: above the highest ``TOP`` share of the players the
scores are taken to fall off evenly (exponential tail), and the line is read off that curve. Only for rates below ``TOP``.
Accounts mixed from many people's games have no habits; their line came out too low for one of our models (docs/player-score.md).
"""

from __future__ import annotations

import numpy as np

TOP = 0.15


def tail_line(scores: np.ndarray, rate: float, top: float = TOP) -> float:
    """The score that a share ``rate`` of players like these would be above."""
    x = np.sort(np.asarray(scores, float))
    if not np.isfinite(x).all():
        raise ValueError("scores have gaps")
    if not 0 < rate < top:
        raise ValueError("the rate must lie below the smoothed share")
    k = int(top * len(x))
    if k < 10:
        raise ValueError("too few players for a line")
    start = x[-k - 1]
    return float(start + (x[-k:] - start).mean() * np.log(k / len(x) / rate))


def lines_for_others(scores: np.ndarray, fold: np.ndarray, rates: tuple[float, ...] = (0.01, 0.001)) -> np.ndarray:
    """(players, rates): for each player the lines made from everybody outside his own fold, so nobody helps to make his own line."""
    out = np.empty((len(scores), len(rates)))
    for f in np.unique(fold):
        out[fold == f] = [tail_line(scores[fold != f], r) for r in rates]
    return out
