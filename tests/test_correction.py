"""Does the correction layer do what it says? Invented positions, no downloads needed."""

import json

import numpy as np

from fishy.models.correction import Correction, Options, blitz_chances


def invented(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    p = rng.dirichlet(np.ones(4), n)
    chances = [json.dumps(dict(zip("abcd", map(float, q), strict=True))) for q in p]
    values = [[0, -int(a), -int(a + b)] for a, b in rng.integers(1, 200, (n, 2))]
    return rng, Options.read(chances, [["b", "a", "c"]] * n, values, rng.uniform(800, 2400, n), rng.uniform(5, 300, n), ["a"] * n)


def play(rng, o, chance):
    ends = np.cumsum(chance)
    before = np.r_[0, ends][o.start]
    o.played = np.minimum(np.searchsorted(ends, before + rng.random(len(o.start))), len(o.moves) - 1)


def test_options_know_cost_and_first_choice():
    o = Options.read([json.dumps({"a": 0.2, "b": 0.6, "c": 0.4})], [["b", "a"]], [[0, -300]], [1500], [60], ["c"])
    assert np.isclose(o.chance.sum(), 1)
    assert o.first.tolist() == [0, 1, 0]
    assert o.outside.tolist() == [0, 0, 1]
    assert o.cost[2] == o.cost[0] > 0 == o.cost[1]  # unknown moves cost as much as the last known one
    assert o.moves[o.played[0]] == "c"


def test_nothing_to_correct_stays_the_same():
    rng, o = invented()
    play(rng, o, o.chance)
    assert np.abs(Correction("rating", 10).fit(o).chances(o) - o.chance).mean() < 0.02


def test_finds_a_planted_error_on_new_positions():
    rng, o = invented(8000)
    z = ((o.rating - 1600) / 400)[o.position]
    true = o.chance * np.exp(z * o.first)  # strong players find the best move more often than the model says, weak ones less
    true /= np.repeat(o.add(true), 4)
    play(rng, o, true)
    fit = np.arange(8000) < 5000
    new = Correction("rating", 1).fit(o.take(fit)).chances(o.take(~fit))
    rows = ~fit[o.position]
    assert np.abs(new - true[rows]).mean() < 0.25 * np.abs(o.chance[rows] - true[rows]).mean()


def test_save_and_load(tmp_path):
    rng, o = invented(500)
    play(rng, o, o.chance)
    c = Correction("hard", 5).fit(o)
    c.save(tmp_path / "c.json", model="invented")
    assert np.allclose(Correction.load(tmp_path / "c.json").chances(o), c.chances(o))
    assert np.allclose(o.add(c.chances(o)), 1)


def test_allie_is_corrected_only_from_2400(tmp_path):
    rng, o = invented(1000)
    o.rating[:500] = 2500
    play(rng, o, o.chance)
    c = Correction("rating", 1)
    c.fit(o)
    c.weights = c.weights + 0.2
    c.save(tmp_path / "blitz_strong_allie.json")
    new, high = blitz_chances(o, "allie", tmp_path), (o.rating >= 2400)[o.position]
    assert np.allclose(new[~high], o.chance[~high])
    assert np.abs(new[high] - o.chance[high]).max() > 0.01
    assert np.allclose(o.add(new), 1)
