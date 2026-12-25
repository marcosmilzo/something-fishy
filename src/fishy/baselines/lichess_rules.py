# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lichess's rule-based cheat flags, translated from Scala to Python.

Derived from lichess-org/lila (AGPL-3.0), modules/evaluation, commit be9e03bad3b2, so THIS FILE IS AGPL-3.0 whatever the
rest of the project uses. Function names follow the original to make comparison easy.

What a public PGN cannot give us:
- blurs (leaving the browser window) and hold alerts (suspected bots). They are optional inputs and count as absent, so the
  rules that need them never fire.
- precise clocks. Lichess works in hundredths of a second, PGN clocks in whole seconds.
- the time spent before resigning or losing on time.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from enum import IntEnum
from itertools import pairwise
from statistics import fmean, stdev

import chess
import chess.engine
import chess.pgn

MIN_PLIES = 36
CP_CEILING = 1000
LEGACY_INITIAL_CP = 15


class Assessment(IntEnum):
    NOT_CHEATING = 1
    UNLIKELY_CHEATING = 2
    UNCLEAR = 3
    LIKELY_CHEATING = 4
    CHEATING = 5


class Action(IntEnum):
    NOTHING = 1
    REPORT = 2
    MARK_AS_ENGINE = 3


# --- statistics (Statistics.scala); times are in hundredths of a second ---


def coef_variation(values: Sequence[float]) -> float | None:
    if len(values) < 2:
        return None
    mean = fmean(values)
    return stdev(values) / mean if mean else math.inf


def move_time_coef_variation(times: Sequence[int]) -> float | None:
    """Spread of the move times relative to their mean; the first move is dropped and 0.1 s added to the others."""
    return coef_variation([t + 10 for t in times[1:]])


def highly_consistent(times: Sequence[int]) -> bool:
    cv = move_time_coef_variation(times)
    return cv is not None and cv < 0.25


def moderately_consistent(times: Sequence[int]) -> bool:
    cv = move_time_coef_variation(times)
    return cv is not None and cv < 0.4


def consistent_streak(times: Sequence[int]) -> bool:
    """Any 14 consecutive moves that, without the fastest and slowest, took almost the same time."""
    for i in range(max(1, len(times) - 13)):
        window = sorted(times[i : i + 14])[1:-1]
        if sum(t == 0 for t in window) < 4:
            cv = coef_variation([t + 10 for t in window])
            if cv is not None and cv < 0.14:
                return True
    return False


def no_fast_moves(times: Sequence[int]) -> bool:
    return sum(t < 50 for t in times) <= len(times) // 20 + 2


# --- one player in one game (PlayerAssessment.scala) ---


@dataclass(frozen=True)
class PlayerFlags:
    suspicious_error_rate: bool
    always_has_advantage: bool
    high_blur_rate: bool
    moderate_blur_rate: bool
    highly_consistent_move_times: bool
    moderately_consistent_move_times: bool
    no_fast_moves: bool
    suspicious_hold_alert: bool


@dataclass(frozen=True)
class PlayerAssessment:
    assessment: Assessment
    flags: PlayerFlags
    average_loss: int  # centipawns
    time_avg: int  # tenths of a second
    time_sd: int
    tc_factor: float
    blurs: int = 0  # percent


def assess_flags(f: PlayerFlags) -> Assessment:
    """The decision table. The first matching rule wins."""
    accurate, ahead, blur1, blur2 = f.suspicious_error_rate, f.always_has_advantage, f.high_blur_rate, f.moderate_blur_rate
    flat1, flat2, no_fast, hold = (
        f.highly_consistent_move_times, f.moderately_consistent_move_times, f.no_fast_moves, f.suspicious_hold_alert,
    )
    if (accurate and blur1 and no_fast) or (accurate and blur2) or (accurate and flat1) or (blur1 and flat1):
        return Assessment.CHEATING
    if (blur2 and flat2) or (accurate and hold) or (ahead and hold) or flat1 or (ahead and blur1):
        return Assessment.LIKELY_CHEATING
    if (ahead and flat2 and no_fast) or (accurate and flat2 and no_fast) or (accurate and not blur2 and not flat2 and no_fast):
        return Assessment.UNCLEAR
    if accurate and not no_fast:
        return Assessment.UNLIKELY_CHEATING
    return Assessment.NOT_CHEATING


def adjust_for_result(a: Assessment, won: bool, hold: bool) -> Assessment:
    """Without a win the verdict drops one step, unless a bot was suspected."""
    if hold or won or a < Assessment.LIKELY_CHEATING:
        return a
    return Assessment(a - 1)


def speed_of(base: int, increment: int) -> str:
    total = base + 40 * increment
    for limit, name in ((30, "ultraBullet"), (180, "bullet"), (480, "blitz"), (1500, "rapid"), (21600, "classical")):
        if total < limit:
            return name
    return "correspondence"


ERROR_RATE_LIMIT = {"bullet": 25, "blitz": 20}  # centipawns; 15 for every other speed
TC_FACTOR = {"bullet": 1.25, "blitz": 1.25, "rapid": 1.0, "classical": 0.6}


def move_times(game: chess.pgn.Game, color: chess.Color) -> list[int] | None:
    """Time per move in hundredths of a second. The first is always 0, as on Lichess."""
    increment = int(game.headers["TimeControl"].split("+")[1])
    nodes = list(game.mainline())
    clocks = [n.clock() for n in nodes if n.turn() != color]
    if not clocks or None in clocks:
        return None
    out = [0]
    for i, (a, b) in enumerate(pairwise(clocks)):
        last = i == len(clocks) - 2
        # The increment is not added after a move that ends the game.
        ended_game = last and nodes[-1].turn() != color and nodes[-1].board().is_game_over()
        out.append(max(0, round(100 * (a - b + (0 if ended_game else increment)))))
    return out


def _evals(game: chess.pgn.Game) -> list[chess.engine.Score | None]:
    return [e.white() if (e := n.eval()) is not None else None for n in game.mainline()]


def _ceiled(score: chess.engine.Score) -> int:
    return max(-CP_CEILING, min(CP_CEILING, score.score(mate_score=10**6)))


def centipawn_losses(game: chess.pgn.Game, color: chess.Color) -> list[int]:
    cps = [None if s is None else _ceiled(s) for s in _evals(game)]
    if color == chess.WHITE:
        cps = [LEGACY_INITIAL_CP, *cps]
    sign = -1 if color == chess.WHITE else 1
    pairs = zip(cps[::2], cps[1::2], strict=False)
    return [max(0, (b - a) * sign) for a, b in pairs if a is not None and b is not None]


def assess_player(
    game: chess.pgn.Game, color: chess.Color, blur_percent: int = 0, max_blurs_in_12: int = 0, hold_alert: bool = False
) -> PlayerAssessment | None:
    """Lichess's verdict on one player in one standard game. None without clocks or engine evaluations (%eval)."""
    times, losses = move_times(game, color), centipawn_losses(game, color)
    if times is None or not losses:
        return None
    base, inc = map(int, game.headers["TimeControl"].split("+"))
    speed = speed_of(base, inc)
    timed = base + 40 * inc > 60
    povs = [s if color == chess.WHITE else -s for s in _evals(game) if s is not None]
    flags = PlayerFlags(
        suspicious_error_rate=fmean(losses) < ERROR_RATE_LIMIT.get(speed, 15),
        always_has_advantage=all(s.score(mate_score=10**6) >= -100 for s in povs),
        high_blur_rate=blur_percent > 90 or max_blurs_in_12 >= 11,
        moderate_blur_rate=blur_percent > 70 or max_blurs_in_12 >= 8,
        highly_consistent_move_times=timed and (highly_consistent(times) or consistent_streak(times)),
        moderately_consistent_move_times=moderately_consistent(times),
        no_fast_moves=no_fast_moves(times),
        suspicious_hold_alert=hold_alert,
    )
    won = game.headers["Result"] == ("1-0" if color == chess.WHITE else "0-1")
    tenths = [round(t / 10) for t in times]
    return PlayerAssessment(
        assessment=adjust_for_result(assess_flags(flags), won, hold_alert),
        flags=flags,
        average_loss=int(fmean(losses)),
        time_avg=int(fmean(tenths)),
        time_sd=int(stdev(tenths)) if len(tenths) > 1 else 0,
        tc_factor=TC_FACTOR.get(speed, 1.0),
        blurs=blur_percent,
    )


# --- one player over many games (PlayerAggregateAssessment.scala) ---


def _loss_interval(games: list[PlayerAssessment]) -> tuple[int, int] | None:
    """Average loss and the lower end of its 95% interval."""
    if len(games) < 2:
        return None
    losses = [g.average_loss for g in games]
    avg = fmean(losses)
    return int(avg), int(avg - stdev(losses) / math.sqrt(len(losses) - 1) * 1.96)


def player_action(games: list[PlayerAssessment], rated_games: int, best_rating: int, titled: bool = False) -> Action:
    """What Lichess would do automatically after assessing (up to 100) recent games of one player."""
    n = max(1, len(games))

    def count(a: Assessment) -> int:
        return sum(g.assessment == a for g in games)

    def weighted(a: Assessment) -> float:
        return sum(
            g.tc_factor * (1.6 if g.flags.highly_consistent_move_times else 1.0) for g in games if g.assessment == a
        )

    cheat, likely = count(Assessment.CHEATING), count(Assessment.LIKELY_CHEATING)
    w_cheat, w_likely = weighted(Assessment.CHEATING), weighted(Assessment.LIKELY_CHEATING)
    enough_games = rated_games >= 2
    great = best_rating > 2500 and rated_games >= 100
    markable = (
        not titled and not great and enough_games
        and (w_cheat >= 3 or w_cheat + w_likely >= 6)
        and (w_cheat / n >= 0.08 or (w_cheat + w_likely) / n >= 0.16)
    )
    reportable = (
        enough_games
        and (cheat >= 2 or cheat + likely >= (2 if rated_games < 10 else 4))
        and (w_cheat / n >= 0.05 or (w_cheat + w_likely) / n >= 0.10)
    )

    def low_var(g: PlayerAssessment) -> bool:
        return g.time_avg > 0 and g.time_sd / g.time_avg < 0.5

    # Does the player lose over 10 centipawns less in the suspicious half of their games?
    splits = (
        lambda g: g.blurs > 70,
        low_var,
        lambda g: g.flags.suspicious_hold_alert,
    )
    differences = []
    for suspicious in splits:
        a = _loss_interval([g for g in games if suspicious(g)])
        b = _loss_interval([g for g in games if not suspicious(g)])
        differences.append(None if a is None or b is None else b[1] - a[0] > 10)
    actionable = len(games) < 50 or all(d is None for d in differences) or any(differences)

    if markable and actionable:
        return Action.MARK_AS_ENGINE
    return Action.REPORT if markable or reportable else Action.NOTHING
