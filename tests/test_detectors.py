"""Checks of our Regan and per-move-evidence detectors on made-up players whose behaviour we know."""

import io

import chess
import chess.pgn
import numpy as np
import polars as pl
import pytest

from fishy.baselines import move_evidence as me
from fishy.baselines import regan
from fishy.features.choices import SKIP_PLIES, add_values, decisions


def fake(players: int, moves: int, seed: int, s=0.15, c=0.6, help_rate=0.0, elo=1500) -> pl.DataFrame:
    """Players who choose exactly as Regan's model says, except for a share of moves copied from the engine."""
    rng = np.random.default_rng(seed)
    n = players * moves
    first = rng.integers(-150, 150, n)
    steps = np.cumsum(np.c_[np.zeros(n), rng.exponential(35, (n, 4))], axis=1).astype(int)
    df = pl.DataFrame({"game": np.repeat(np.arange(players), moves), "player": np.repeat(np.arange(players), moves), "elo": np.full(n, elo),
                       "values": (first[:, None] - steps).tolist(), "n_legal": np.full(n, 5), "played_cp": first, "rank": np.ones(n, int)})
    p = regan.probabilities(regan.prepare(df).loss, s, c)
    pick = np.minimum((p.cumsum(1) < rng.random(n)[:, None]).sum(1), 4)
    pick[rng.random(n) < help_rate] = 0
    return df.with_columns(rank=pl.Series(pick + 1), played_cp=pl.Series(first - steps[np.arange(n), pick]))


def test_choice_probabilities():
    loss = np.array([[0.0, 0.0, 0.3, np.inf], [0.0, 0.1, 2.0, 3.0], [0.0, np.inf, np.inf, np.inf]])
    p = regan.probabilities(loss, 0.1, 0.5)
    assert p.sum(1) == pytest.approx(1)
    assert p[0, 0] == pytest.approx(p[0, 1])  # equal moves are equally likely
    assert (np.diff(p, axis=1) <= 1e-12).all()
    assert regan.probabilities(loss, 0.05, 0.5)[1, 0] > p[1, 0]  # more sensitive = stronger
    # equation 6 directly: log(1/p0) / log(1/pi) = exp(-(loss/s)^c)
    assert np.log(p[1, 0]) / np.log(p[1, 1]) == pytest.approx(np.exp(-((0.1 / 0.1) ** 0.5)))


def test_scaling_shrinks_differences_when_ahead():
    assert regan.scale(np.array(0.5)) - regan.scale(np.array(0.0)) > regan.scale(np.array(2.5)) - regan.scale(np.array(2.0))
    assert regan.scale(np.array(-1.0)) == -regan.scale(np.array(1.0))


def test_regan_fit_recovers_the_player():
    s, c = regan.fit_sc(regan.prepare(fake(1, 6000, 1)))
    assert s == pytest.approx(0.15, rel=0.2)
    assert c == pytest.approx(0.6, rel=0.2)


@pytest.fixture(scope="module")
def models():
    honest = pl.concat([fake(150, 40, 10, s=0.25, elo=1300), fake(150, 40, 11, s=0.15, elo=1500), fake(150, 40, 12, s=0.09, elo=1700)])
    honest = honest.with_columns(player=pl.col("player").cast(pl.String) + "_" + pl.col("elo").cast(pl.String))
    return regan.ReganModel.fit(honest), me.MoveEvidence.fit(honest)


def test_regan_z_scores(models):
    honest = models[0].score(fake(300, 40, 20), ["player"])["z"].to_numpy()
    assert abs(honest.mean()) < 0.25
    assert 0.8 < honest.std() < 1.25
    assert models[0].score(fake(300, 40, 21, help_rate=0.5), ["player"])["z"].mean() > 1.5


def test_ipr_orders_players(models):
    weak, strong = (models[0].score(fake(1, 2000, 30, s=s), ["player"], ipr=True)["ipr"][0] for s in (0.25, 0.09))
    assert weak < 1450
    assert strong > 1550


def test_move_llr_formula():
    llr = me.move_llr(np.array([0.9, 0.08, 0.5]), np.array([True, True, False]))
    assert llr[0, 1] == pytest.approx(np.log(0.25 + 0.75 * 0.9) - np.log(0.9))
    assert llr[1, 1] / llr[0, 1] == pytest.approx(48, abs=4)  # the paper's own example, section 9.2
    assert llr[2, 1] == pytest.approx(np.log(0.75))
    assert llr[2, 3] == -np.inf


def test_move_evidence_separates(models):
    honest, helped = (models[1].score(fake(200, 40, 40, help_rate=h), ["player"]) for h in (0, 0.5))
    assert honest["db"].median() < 0 < helped["db"].median()
    assert (helped["db"] > honest["db"].quantile(0.99)).mean() > 0.3


def test_too_few_moves_give_no_verdict(models):
    assert len(models[1].score(fake(1, me.MIN_MOVES - 1, 50), ["player"])) == 0


def test_decisions_and_values():
    pgn = "1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 d6 8. c3 O-O 9. h3 Nb8 10. d4 Nbd7 11. h4 *"
    rows = list(decisions(chess.pgn.read_game(io.StringIO(pgn)), chess.WHITE))
    assert [r["played"] for r in rows] == ["h2h3", "d2d4", "h3h4"]
    assert rows[0]["ply"] == SKIP_PLIES
    rows = add_values(rows, nodes=2000)
    for r in rows:
        assert len(r["values"]) == 5
        assert r["played_cp"] <= max(r["values"])
        assert (r["rank"] == 1) == (r["best"] == r["played"])
