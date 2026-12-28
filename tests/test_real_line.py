"""The line from real honest players."""

import numpy as np
import pytest

from fishy.eval.real_line import lines_for_others, tail_line


def test_flags_the_wanted_share_of_new_players():
    rng = np.random.default_rng(0)
    share = [(rng.exponential(2, 20_000) - 3 > tail_line(rng.exponential(2, 280) - 3, 0.01)).mean() for _ in range(300)]
    assert 0.009 < np.mean(share) < 0.0145  # a line from few players is a little loose on average


def test_moves_with_the_scores_and_orders_the_rates():
    x = np.random.default_rng(1).normal(size=300)
    assert tail_line(x + 5, 0.01) == pytest.approx(tail_line(x, 0.01) + 5)
    assert tail_line(x, 0.001) > tail_line(x, 0.01) > np.quantile(x, 0.9)


def test_nobody_makes_his_own_line():
    x, fold = np.random.default_rng(2).normal(size=200), np.arange(200) % 10
    before = lines_for_others(x, fold)
    y = x.copy()
    y[3] = 1000
    after = lines_for_others(y, fold)
    assert (after[fold == 3] == before[fold == 3]).all()
    assert (after[fold == 4] > before[fold == 4]).all()


def test_refuses_what_it_cannot_do():
    with pytest.raises(ValueError, match="too few"):
        tail_line(np.arange(50.0), 0.01)
    with pytest.raises(ValueError, match="rate"):
        tail_line(np.arange(300.0), 0.2)
