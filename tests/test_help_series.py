"""Help on or off: the fast calculation against counting every possibility, and what it must do with runs."""

from itertools import pairwise, product

import numpy as np
import pytest

from fishy.eval.help_series import habits, moments, read_game


def by_hand(evidence, share, stay, start):
    """Adds up all on/off patterns of a short game."""
    total, on = 0.0, np.zeros(len(evidence))
    for s in product((0, 1), repeat=len(evidence)):
        p = share if s[0] else 1 - share
        for a, b in pairwise(s):
            go = stay if a else start
            p *= go if b else 1 - go
        p *= np.exp(sum(e for e, x in zip(evidence, s, strict=True) if x))
        total += p
        on += p * np.array(s)
    return np.log(total), on / total


def test_same_as_counting_every_possibility():
    e = np.random.default_rng(0).normal(0, 1.5, 8)
    for h in habits() + habits(order=False):
        a, b = moments(e, *h), by_hand(e, *h)
        assert a[0] == pytest.approx(b[0])
        assert a[1] == pytest.approx(b[1])


def test_no_evidence_says_nothing():
    assert read_game(np.zeros(30))[0] == pytest.approx(0)


def test_a_run_counts_more_than_the_same_moves_spread_out():
    run, spread = np.full(40, -0.7), np.full(40, -0.7)
    run[10:20] = 1.5
    spread[::4] = 1.5
    assert read_game(run)[0] > read_game(spread)[0] + 1
    assert read_game(run, order=False)[0] == pytest.approx(read_game(spread, order=False)[0])
    chance = read_game(run)[1]
    assert chance[12:18].min() > 0.8
    assert chance[25:].max() < 0.2


def test_gaps_are_refused():
    with pytest.raises(ValueError, match="gaps"):
        read_game(np.array([0.1, np.nan]))
