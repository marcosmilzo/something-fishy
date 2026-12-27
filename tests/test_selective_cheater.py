"""The helper functions of scripts/analysis/selective_cheater.py, on made-up numbers."""

import sys

import numpy as np

sys.path.insert(0, "scripts/analysis")
from selective_cheater import QUARTER, per_game, rank_in_game, shares

GAME = np.array([0, 0, 0, 0, 1, 1, 2])
OPEN = np.array([True, True, False, True, True, True, True])


def test_ranks_start_again_in_every_game_and_skip_decided_positions():
    assert rank_in_game(np.array([1.0, 5, 9, 3, 2, 7, 4]), GAME, OPEN).tolist() == [2, 0, 9999, 1, 1, 0, 0]


def test_contrast_is_critical_minus_ordinary_moves():
    e, high = np.array([0.0, 2, 9, 0, -1, 1, 3]), np.array([False, True, False, False, False, True, True])
    out, s = per_game(e, high, OPEN, GAME, 3), shares(e)[QUARTER]
    gap, used = out["contrast"]
    assert np.allclose(gap[0], [s[1] - (s[0] + s[3]) / 2, s[5] - s[4], 0])  # the last game has no ordinary move: not used
    assert used.tolist() == [1, 1, 0]
    assert out["all moves"][1].tolist() == [3, 2, 1]
    assert np.allclose(out["critical"][0][QUARTER], [s[1], s[5], s[6]])
