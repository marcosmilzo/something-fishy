# SPDX-License-Identifier: AGPL-3.0-or-later
"""The move-time cases are Lichess's own (lila, modules/evaluation/src/test/StatisticsTest.scala)."""

import io
from dataclasses import replace

import chess
import chess.pgn
import pytest

from fishy.baselines.lichess_rules import (
    Action,
    Assessment,
    PlayerAssessment,
    PlayerFlags,
    adjust_for_result,
    assess_flags,
    centipawn_losses,
    highly_consistent,
    move_times,
    player_action,
)

LICHESS_CASES = [
    (True, [0, 560, 464, 496, 504, 352, 344, 392, 336, 448, 304, 336, 280, 328, 352, 272, 376, 352, 376, 304, 264, 264, 296, 368, 312, 384, 328, 352, 368, 328, 392, 488, 384, 296, 408, 432, 228]),
    (True, [0, 440, 392, 384, 304, 392, 424, 488, 432, 488, 496, 464, 344, 456, 320, 344, 520, 336, 424, 560, 496, 512, 504, 392, 392, 504, 344, 408, 432, 480, 176, 334]),
    (True, [0, 312, 416, 520, 408, 520, 424, 456, 472, 536, 464, 664, 496, 448, 640, 856, 600, 448, 480, 560, 536, 568, 464, 416, 616]),
    (True, [0, 384, 312, 432, 368, 336, 320, 360, 344, 592, 536, 552, 432, 392, 504, 520, 448, 584, 456, 280, 560, 616, 408, 632, 416, 460]),
    (False, [0, 96, 120, 120, 64, 80, 120, 168, 56, 360, 120, 208, 128, 536, 248, 464, 104, 296, 200, 112, 104, 136, 216, 304, 192, 184, 240, 176, 424, 656, 112, 160, 256, 288, 256, 105]),
    (False, [0, 784, 136, 72, 40, 296, 80, 96, 56, 80, 152, 72, 112, 472, 576, 0, 456, 416, 288, 216, 224, 202]),
    (False, [0, 176, 224, 72, 80, 120, 80, 128, 136, 120, 400, 240, 112, 128, 232, 208, 136, 184, 264, 216, 144, 144, 224, 122]),
    (False, [0, 56, 0, 8, 144, 64, 32, 80, 168, 136, 0, 80, 96, 80, 88, 80, 0, 64, 120, 104, 56, 64, 72, 64, 64, 72, 56, 144, 80, 72, 88, 112, 56, 48, 152, 94]),
]
NONE = PlayerFlags(*[False] * 8)


@pytest.mark.parametrize(("expected", "times"), LICHESS_CASES)
def test_same_answer_as_lichess_on_its_own_cases(expected, times):
    assert highly_consistent(times) is expected


@pytest.mark.parametrize(
    ("on", "expected"),
    [
        ([], Assessment.NOT_CHEATING),
        (["suspicious_error_rate"], Assessment.UNLIKELY_CHEATING),
        (["suspicious_error_rate", "no_fast_moves"], Assessment.UNCLEAR),
        (["suspicious_error_rate", "highly_consistent_move_times"], Assessment.CHEATING),
        (["suspicious_error_rate", "moderate_blur_rate"], Assessment.CHEATING),
        (["highly_consistent_move_times"], Assessment.LIKELY_CHEATING),
        (["always_has_advantage", "suspicious_hold_alert"], Assessment.LIKELY_CHEATING),
        (["always_has_advantage"], Assessment.NOT_CHEATING),
    ],
)
def test_decision_table(on, expected):
    assert assess_flags(replace(NONE, **dict.fromkeys(on, True))) == expected


def test_verdict_softens_without_a_win():
    assert adjust_for_result(Assessment.CHEATING, won=False, hold=False) == Assessment.LIKELY_CHEATING
    assert adjust_for_result(Assessment.CHEATING, won=False, hold=True) == Assessment.CHEATING
    assert adjust_for_result(Assessment.UNCLEAR, won=False, hold=False) == Assessment.UNCLEAR


def test_times_and_losses_from_pgn():
    pgn = """[TimeControl "180+2"]
[Result "1-0"]

1. e4 { [%eval 0.3] [%clk 0:03:00] } 1... f6 { [%eval 0.9] [%clk 0:03:00] }
2. d4 { [%eval 0.8] [%clk 0:02:57] } 2... g5 { [%eval #1] [%clk 0:02:52] }
3. Qh5# { [%clk 0:02:50] } 1-0
"""
    g = chess.pgn.read_game(io.StringIO(pgn))
    assert move_times(g, chess.WHITE) == [0, 500, 700]  # no increment after the mating move
    assert move_times(g, chess.BLACK) == [0, 1000]
    assert centipawn_losses(g, chess.WHITE) == [0, 10]
    assert centipawn_losses(g, chess.BLACK) == [60, 920]


def _game(assessment, **kw):
    return PlayerAssessment(assessment, NONE, 30, 50, 40, 1.25, **kw)


def test_player_action():
    clean, cheat = _game(Assessment.NOT_CHEATING), _game(Assessment.CHEATING)
    assert player_action([clean] * 20, 100, 1500) == Action.NOTHING
    assert player_action([clean] * 18 + [cheat] * 2, 100, 1500) == Action.REPORT
    assert player_action([clean] * 17 + [cheat] * 3, 100, 1500) == Action.MARK_AS_ENGINE
    assert player_action([clean] * 17 + [cheat] * 3, 100, 1500, titled=True) == Action.REPORT
