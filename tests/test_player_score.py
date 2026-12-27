"""Does the combined player score do what docs/player-score.md says?"""

import numpy as np
import pytest

from fishy.eval.help_series import forward, habits
from fishy.models.player_score import (
    TimeModel,
    account_score,
    explain,
    game_scores,
    slope_parts,
)


def test_same_as_reading_one_game_at_a_time():
    rng = np.random.default_rng(0)
    size = [7, 1, 0, 12]
    game, e = np.repeat(range(4), size), rng.normal(size=20)
    for order in (True, False):
        got = game_scores(e, game, 4, order)
        for i, h in enumerate(habits(order)):
            want = [forward(e[game == g], *h)[0] if size[g] else 0 for g in range(4)]
            assert got[i] == pytest.approx(want)


def test_wrong_order_and_gaps_are_refused():
    with pytest.raises(ValueError, match="sorted"):
        game_scores(np.zeros(3), np.array([0, 1, 0]), 2)
    with pytest.raises(ValueError, match="gaps"):
        game_scores(np.array([0, np.nan]), np.array([0, 0]), 1)


def test_no_information_gives_zero():
    assert account_score(np.zeros((13, 2, 30))) == pytest.approx([0, 0])


def test_finds_when_help_started():
    s = np.full((13, 40), -2.0)
    s[:, 25:] = 2.0  # honest until game 25
    assert account_score(s[:, None])[0] > 10
    found = explain(s)
    assert found["likely_start"] == 25
    assert found["started_by"][20] < 0.01
    assert found["started_by"][27] > 0.99


def test_honest_player_is_not_helped_by_looking_everywhere():
    assert account_score(np.full((13, 1, 50), -0.3))[0] < 0


def test_time_model():
    rng = np.random.default_rng(1)

    def people(slope, n):
        game, x = np.repeat(np.arange(n), 30), rng.normal(size=30 * n)
        return slope_parts(x, slope * x + rng.normal(scale=0.8, size=len(x)), game, n)

    model = TimeModel.fit(people(1.0, 500), weaker=0.4)
    assert model.honest == pytest.approx(1.0, abs=0.03)
    assert model.noise == pytest.approx(0.64, abs=0.03)
    many = [model.score(people(s, 40).sum(1)) for s in (1.0, 0.6)]
    assert many[0] < 0 < many[1]
    assert many[0] >= -np.log(2)
    assert model.score(np.zeros(4)) == pytest.approx(0, abs=1e-3)  # no moves, no opinion
