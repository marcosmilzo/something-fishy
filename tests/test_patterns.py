"""Does the correction for many patterns keep luck out and real effects in?"""

import json
from pathlib import Path

import numpy as np
import pytest

from fishy.eval.patterns import benjamini_hochberg, holm, rotate, screen

ROOT = Path(__file__).parent.parent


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


def test_rotation_confirms_only_what_holds_for_every_group():
    rng = np.random.default_rng(2)
    player = np.repeat(np.arange(32), 20)
    group, label = player % 4, np.tile([0, 1], 320)
    x = rng.normal(size=(640, 10))
    x[:, 0] += 0.8 * label
    x[:, 1] += np.where(group == 3, 2.0, 0) * label  # strong, but in one group of players only
    r = rotate(x, label, player, group, shuffles=300)
    assert r["confirmed"][0]
    assert not r["confirmed"][1:].any()
    assert 0.5 < r["unseen"][0] < 1.1


def test_the_groups_leave_the_locked_players_out():
    split = json.loads((ROOT / "configs/chessfraud_split.json").read_text())
    groups = json.loads((ROOT / "configs/chessfraud_rotation.json").read_text())["groups"]
    assert sorted(p for g in groups for p in g) == sorted(split["open"])
    assert not {p for g in groups for p in g} & set(split["locked"])
