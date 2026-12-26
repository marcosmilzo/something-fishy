"""Does the correction for many patterns keep luck out and real effects in?"""

import numpy as np
import pytest

from fishy.eval.patterns import benjamini_hochberg, holm, screen


def test_corrections_on_a_worked_example():
    p = np.array([0.01, 0.04, 0.03])
    assert np.allclose(holm(p), [0.03, 0.06, 0.06])
    assert np.allclose(benjamini_hochberg(p), [0.03, 0.04, 0.04])


def test_real_effect_is_found_and_player_differences_are_not():
    rng = np.random.default_rng(1)
    player = np.repeat(np.arange(30), 12)
    label = (rng.random(360) < np.repeat(rng.uniform(0.2, 0.8, 30), 12)).astype(int)
    x = rng.normal(size=(360, 20))
    x[:, 0] += 1.0 * label
    share = np.array([label[player == p].mean() for p in player])
    x[:, 1] += 20 * share  # differs between players only
    r = screen(x, label, player, shuffles=400)
    assert r["p_all"][0] < 0.01
    assert r["p_all"][1] > 0.05
    assert (r["p_all"] >= r["p"]).all()


def test_gaps_are_refused():
    with pytest.raises(ValueError, match="missing"):
        screen(np.array([[np.nan], [1.0]]), np.array([0, 1]), np.array([1, 1]))
