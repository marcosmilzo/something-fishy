"""Does move evidence with a human model point the right way? Invented positions."""

import json

import numpy as np

from fishy.models.correction import Options
from fishy.models.human_evidence import add_up, move_evidence

CHANCE = json.dumps({"hard": 0.02, "easy": 0.90, "bad": 0.05, "other": 0.03})


def evidence(played, engine, values):
    return move_evidence(Options.read([CHANCE], [engine], [values], [1500], [60], [played]))[0]


def test_hidden_best_move_counts_more_than_an_obvious_one():
    hidden, obvious = evidence("hard", ["hard", "easy", "bad"], [100, -200, -300]), evidence("easy", ["easy", "hard", "bad"], [100, -200, -300])
    assert hidden > 3
    assert 0 < obvious < 0.2


def test_mistake_speaks_for_honesty_but_never_without_limit():
    assert np.log(0.02) - 0.01 <= evidence("bad", ["hard", "easy", "bad"], [100, -200, -300]) < -1


def test_near_equal_moves_share_the_credit():
    alone, shared = evidence("hard", ["hard", "easy"], [100, -300]), evidence("hard", ["hard", "easy"], [100, 99])
    assert shared < alone
    assert evidence("hard", ["easy", "hard"], [100, 99]) > 2  # the second choice still counts as help


def test_add_up():
    assert abs(add_up(np.zeros(20))) < 1e-9
    assert add_up(np.full(10, 1.0)) > 5
    assert add_up(np.full(10, -1.0)) < 0
