"""One continuous score per player: how much likelier are all his games with help than without? Design and results: docs/player-score.md.

    game_scores     move evidence, read in order, gives every game one number per habit of using help
    account_score   the games in order of date give the player one number: help from some game on until the last, starting game and habit unknown
    TimeModel       adds one number for thinking time: does he slow down when a move calls for it?
    explain         since when, and on what share of the moves? For showing what is behind a score

All numbers are logs of "how much likelier with help"; 0 = no information, so they can be added. Nothing about moves is learned from cheaters.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import logsumexp

from fishy.eval.help_series import habits

MIN_GAMES = 5  # help lasts at least this many games, or all of them if there are fewer


def game_scores(evidence: np.ndarray, game: np.ndarray, games: int, order: bool = True) -> np.ndarray:
    """(habits, games). ``evidence`` per move, ``game`` its number from 0, moves of a game next to each other and in order. A game without moves gives 0.

    The same as ``help_series.forward`` for every game and habit, all at once.
    """
    if not np.isfinite(evidence).all():
        raise ValueError("evidence has gaps")
    if (np.diff(game) < 0).any():
        raise ValueError("moves must be sorted by game")
    share, stay, start = np.array(habits(order)).T[:, :, None]
    size = np.bincount(game, minlength=games)
    first = np.r_[0, np.cumsum(size)[:-1]]
    on, total = np.repeat(share, games, 1), np.zeros((len(share), games))
    for k in range(size.max(initial=0)):
        there = np.flatnonzero(size > k)
        e, now = evidence[first[there] + k], on[:, there]
        helped, alone = np.log(np.maximum(now, 1e-300)) + e, np.log(np.maximum(1 - now, 1e-300))
        both = np.logaddexp(helped, alone)
        total[:, there] += both
        chance = np.exp(helped - both)
        on[:, there] = chance * stay + (1 - chance) * start
    return total


def _stories(scores: np.ndarray) -> np.ndarray:
    """(habits, ..., starting games): the games from the starting game to the last one, added up. The last column is the latest possible start."""
    least = min(MIN_GAMES, scores.shape[-1])
    return np.cumsum(scores[..., ::-1], -1)[..., ::-1][..., : scores.shape[-1] - least + 1]


def account_score(scores: np.ndarray) -> np.ndarray:
    """``scores``: (habits, accounts, games) in order of date. One number per account; every habit and every starting game counts the same."""
    s = _stories(scores)
    return logsumexp(s, axis=(0, -1)) - np.log(s.shape[0] * s.shape[-1])


def explain(scores: np.ndarray, order: bool = True) -> dict:
    """One account, (habits, games): if there was help, from which game on, and on what share of the moves?"""
    s = _stories(scores)
    p = np.exp(s - logsumexp(s))
    begin = p.sum(0)
    return {"started_by": np.cumsum(begin), "likely_start": int(begin.argmax()), "share": float(p.sum(1) @ np.array(habits(order))[:, 0])}


def slope_parts(expected: np.ndarray, real: np.ndarray, game: np.ndarray, games: int) -> np.ndarray:
    """(4, games): what is needed to say how strongly real time follows expected time (both log seconds). Parts of several games are simply added."""
    n = np.bincount(game, minlength=games)
    x, y = (v - (np.bincount(game, v, games) / np.maximum(n, 1))[game] for v in (expected, real))
    return np.stack([np.bincount(game, x * y, games), np.bincount(game, x * x, games), np.bincount(game, y * y, games), n.astype(float)])


@dataclass
class TimeModel:
    """How strongly honest players' time follows Allie's expected time, and how much weaker that is with help."""

    honest: float  # usual slope
    spread: float  # variance between honest players and games that more games do not remove
    noise: float  # variance of a single move
    weaker: float  # how much lower the slope is with help; the only number learned from cheaters

    @classmethod
    def fit(cls, honest: np.ndarray, weaker: float) -> TimeModel:
        """``honest``: (4, games) of honest players, one game each."""
        xy, xx, yy, n = honest[:, (honest[1] > 1) & (honest[3] > 5)]
        slope = xy / xx
        noise = float((yy - xy**2 / xx).sum() / (n - 2).sum())
        usual = float(np.average(slope, weights=xx))
        spread = float(np.average((slope - usual) ** 2 - noise / xx, weights=xx))
        return cls(usual, max(spread, 1e-4), noise, weaker)

    def score(self, parts: np.ndarray) -> np.ndarray:
        """``parts``: (4, ...) added over the games of an account. Few moves: near 0. At worst log(1/2): time alone clears nobody."""
        xy, xx = parts[0], np.maximum(parts[1], 1e-6)
        variance = self.spread + self.noise / xx
        off = xy / xx - self.honest
        log_ratio = (off**2 - (off + self.weaker) ** 2) / (2 * variance)
        return np.logaddexp(0, log_ratio) - np.log(2)
