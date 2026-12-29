"""The owner's final rules (docs/DECISIONS.md, 2026-12-29): who can be judged, the chances used on each site, the two scores and the count of honest players.

The frozen numbers are in configs/frozen/ (made by scripts/analysis/freeze_detector.py). Nothing here is fitted.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from fishy.models.correction import Correction, Options, blitz_chances
from fishy.models.human_evidence import move_evidence
from fishy.models.player_score import account_score, game_scores

FROZEN = Path("configs/frozen")
MODELS = ("allie", "maia3")
FEWEST, MOST, CRITICAL, OPEN = 10, 25, 3, 600  # games needed; games used at most (the newest); moves of the second score; centipawns
TITLED_DOWN, ORDINARY_UP = 1200, 300  # the rating each Chess.com correction layer was fitted to see
ORDINARY_GROUPS = ((400, 800), (800, 1200), (1200, 1600), (1600, 2000), (2000, 2400))
LICHESS_GROUPS = ((800, 1200), (1200, 1600), (1600, 2000), (2000, 2400), (2400, 9999))


def is_blitz(time_control: str, site: str) -> bool:
    try:
        base, _, inc = time_control.partition("+")
        length = int(base) + 40 * int(inc or 0)
    except ValueError:
        return False  # daily games such as 1/86400, or no time control
    return 180 <= length < (480 if site == "lichess" else 600)


def route(site: str, title: str, ratings: list[int], time_controls: list[str]) -> tuple[str, str, str]:
    """(path, rating group, reason). ``path``: lichess, ordinary or titled; empty if the player cannot be judged, and then ``reason`` says why.

    ``ratings``, ``time_controls``: the player's own, one per blitz game that would be used.
    """
    if site not in ("lichess", "chesscom"):
        raise ValueError(site)
    if title.upper() == "BOT":
        return "", "", "a computer account"
    if len(ratings) < FEWEST:
        return "", "", f"only {len(ratings)} usable blitz games, {FEWEST} needed"
    mean, top = float(np.mean(ratings)), max(ratings)
    if site == "lichess":
        if mean < 800:
            return "", "", "Lichess rating below 800: not tested"
        lo, hi = next(g for g in LICHESS_GROUPS if g[0] <= mean < g[1])
        return "lichess", f"{lo} and up" if hi == 9999 else f"{lo} to {hi - 1}", ""
    if mean < 400:
        return "", "", "Chess.com rating below 400: not tested"
    if mean < 2400:
        lo, hi = next(g for g in ORDINARY_GROUPS if g[0] <= mean < g[1])
        return "ordinary", f"{lo} to {hi - 1}", ""
    if not title:
        return "", "", "Chess.com 2400 and up without a title: not tested"
    if top > 3199:
        return "", "", "Chess.com rating above 3199: not tested"
    if any(t not in ("300", "300+0") for t in time_controls):
        return "", "", "titled players from 2400 up are tested in 5-minute games only"
    return "titled", "titled, 2400 to 3199", ""


def shift(model: str, path: str, mean_rating: float) -> int:
    """How far the rating is moved before the human model is asked (ordinary Chess.com players only)."""
    if path != "ordinary":
        return 0
    group = next(i for i, (lo, hi) in enumerate(ORDINARY_GROUPS) if lo <= mean_rating < hi)
    return json.loads((FROZEN / "shifts.json").read_text())[f"{model} {group}"]


def chances(o: Options, model: str, path: str, moved: int = 0) -> np.ndarray:
    """``o.rating``: the site's own rating. It is restored before returning."""
    chance, rating = o.chance, o.rating
    o.rating = rating + moved
    out = blitz_chances(o, model, FROZEN)
    if path != "lichess":
        o.chance = out
        o.rating = rating - TITLED_DOWN if path == "titled" else rating + ORDINARY_UP
        names = [f"titled_tuesday_{model}"] if path == "titled" else [f"layer_{part}_{model}" for part in ("tune", "test")]
        # two layers for ordinary players, each fitted on one half of the players: a new player belongs to neither, so both count
        out = np.mean([Correction.load(FROZEN / f"{n}.json").chances(o) for n in names], 0)
    o.chance, o.rating = chance, rating
    return out


def rank_in_game(value: np.ndarray, game: np.ndarray) -> np.ndarray:
    """0 = the highest value of its game."""
    order = np.lexsort((-value, game))
    start = np.r_[0, np.flatnonzero(np.diff(game)) + 1]
    out = np.empty(len(game), int)
    out[order] = np.arange(len(game)) - np.repeat(start, np.diff(np.r_[start, len(game)]))
    return out


def per_game(o: Options, chance: np.ndarray, game: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(main score per game, second score per game, evidence per move). ``game``: number of each move's game from 0, in order of date."""
    e, games = move_evidence(o, chance), int(game[-1]) + 1
    critical = rank_in_game(o.stakes(chance), game) < CRITICAL
    return game_scores(e, game, games), game_scores(np.where(critical, e, 0.0), game, games, False), e


def total(scores: np.ndarray) -> float:
    """(habits, games) of one player to one number."""
    return float(account_score(scores[:, None, :])[0])


def _honest() -> list[dict]:
    """One entry per honest player: for his newest 1, 2, ... games, the number of judged moves and both scores."""
    return json.loads((FROZEN / "honest.json").read_text())


def honest(score: str, moves: int) -> np.ndarray:
    """Each honest player's score (mean of the two models) over about ``moves`` judged moves, in the players' order. ``score``: main or second.

    For each player: as many of his newest games as come closest to that number of moves; all of them if he has fewer.
    """
    return np.array([p[score][int(np.argmin(np.abs(np.array(p["moves"]) - moves)))] for p in _honest()])


def scored_higher(value: float, score: str, moves: int) -> tuple[int, int]:
    """(honest players who scored higher, honest players). No line and no curve: only counting (owner, 2026-12-29)."""
    others = honest(score, moves)
    return int((others > value).sum()), len(others)
