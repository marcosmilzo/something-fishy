"""Evidence added up move by move: our own implementation of the method described in the ChessForensics paper.

Mirandola, "ChessForensics: Bayesian Detection of Engine Assistance in Competitive Chess" (Nov 2026), sections 6.1-6.6.
Written from the paper's equations only. Their repository has no licence, so none of its code was read for this file or copied.

The idea: some positions make the engine's move obvious, others hide it. A logistic regression learns how often honest players
of a rating band find it. Each move then says how much more likely it is if the player gets help on a share r of his moves:
finding a hidden move counts a lot, an obvious one almost nothing, and missing the engine's move counts for innocence.

The paper does not define three of its inputs exactly, so these are our versions: complexity, spread and small-gap share.
Its extra signals (clock, switch point, second engine) do not enter its main score and are left out.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import polars as pl
from scipy.special import expit, logsumexp
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

RATES = (0.10, 0.25, 0.50, 1.0)
MAX_ADVANTAGE = 600  # centipawns
MIN_MOVES = 8
DB = 10 / np.log(10)  # decibans: +10 means ten times more likely with help, +20 a hundred times


def counted(df: pl.DataFrame) -> pl.DataFrame:
    return df.filter(pl.col("values").list.first().abs() <= MAX_ADVANTAGE)


def position_features(df: pl.DataFrame) -> np.ndarray:
    """What makes the engine's move easy or hard to find. Never looks at the move played."""
    out = np.zeros((len(df), 6))
    for i, (values, legal) in enumerate(zip(df["values"], df["n_legal"], strict=True)):
        loss = np.maximum(0, values[0] - np.array(values, float))  # a search cut short can list moves slightly out of order
        gap = loss[1] if len(loss) > 1 else 600.0
        w = np.exp(-loss / 50)
        w /= w.sum()
        out[i] = (np.log1p(gap / 100), np.log(legal),
                  np.exp(-(w * np.log(w + 1e-12)).sum()),  # complexity: how many moves are really in play
                  min(loss.std() / 100, 3),  # spread of the candidates, in pawns
                  (loss[1:] <= 30).mean() if len(loss) > 1 else 0,  # share of the others within 30 centipawns
                  legal <= 2 or gap > 300)  # practically one move
    return out


def move_llr(p: np.ndarray, hit: np.ndarray) -> np.ndarray:
    """Equation 11: log-likelihood ratio of each move (rows) for each assistance rate (columns)."""
    r = np.array(RATES)
    with np.errstate(divide="ignore"):
        return np.where(hit[:, None], np.log(r + (1 - r) * p[:, None]) - np.log(p[:, None]), np.log(1 - r))


@dataclass
class MoveEvidence:
    width: int = 200
    models: dict[int, Pipeline] = field(default_factory=dict)
    null: dict[int, tuple[float, float]] = field(default_factory=dict)  # mean and spread of honest single games, in dB
    pool: tuple[float, float] = (0.0, 1.0)

    @classmethod
    def fit(cls, honest: pl.DataFrame, width: int = 200) -> MoveEvidence:
        """``honest`` needs columns ``game`` and ``player`` besides those of ``features.choices``."""
        m, honest = cls(width), counted(honest)
        x, hit, band = position_features(honest), (honest["rank"] == 1).to_numpy(), (honest["elo"].to_numpy() // width * width).astype(int)
        for b in np.unique(band):
            i = band == b
            if i.sum() >= 1000:
                m.models[int(b)] = make_pipeline(StandardScaler(), LogisticRegression()).fit(x[i], hit[i])
        games = m.score(honest, ["game", "player"])
        db, gb = games["db"].to_numpy(), m._band(games["elo"].to_numpy())
        m.null = {b: (db[gb == b].mean(), db[gb == b].std()) for b in m.models}
        m.pool = (db.mean(), db.std())
        return m

    def _band(self, elo: np.ndarray) -> np.ndarray:
        """The player's band, or the nearest one with a model."""
        have = np.array(sorted(self.models))
        return have[np.abs(np.asarray(elo)[:, None] // self.width * self.width - have).argmin(1)]

    def match_probability(self, df: pl.DataFrame) -> np.ndarray:
        x, band, p = position_features(df), self._band(df["elo"].to_numpy()), np.zeros(len(df))
        for b in np.unique(band):
            p[band == b] = self.models[b].predict_proba(x[band == b])[:, 1]
        return np.clip(p, 0.01, 0.99)

    def score(self, df: pl.DataFrame, by: list[str], prior: float = 0.01) -> pl.DataFrame:
        """One row per group of moves (a game, or all games of a player). ``db`` > 0 favours help, < 0 honest play."""
        df = counted(df)
        p, hit = self.match_probability(df), (df["rank"] == 1).to_numpy()
        llr = move_llr(p, hit)
        t = df.select(by).with_columns(hit=pl.Series(hit.astype(float)), p=pl.Series(p), elo=df["elo"], **{f"r{i}": pl.Series(llr[:, i]) for i in range(len(RATES))})
        g = t.group_by(by, maintain_order=True).agg(pl.len().alias("moves"), pl.col("elo").mean(), pl.col("hit").mean().alias("match"), pl.col("p").mean().alias("match_expected"),
                                                    *[pl.col(f"r{i}").sum() for i in range(len(RATES))]).filter(pl.col("moves") >= MIN_MOVES)
        sums = g.select([f"r{i}" for i in range(len(RATES))]).to_numpy()
        total = logsumexp(sums - np.log(len(RATES)), axis=1)  # the assistance rate is unknown: average over the four
        g = g.drop([f"r{i}" for i in range(len(RATES))]).with_columns(
            db=pl.Series(DB * total), posterior=pl.Series(expit(np.log(prior / (1 - prior)) + total)), likely_rate=pl.Series(np.array(RATES)[sums.argmax(1)]))
        if self.null:  # comparable between bands; meant for single games
            mean, sd = (np.array([self.null[b][k] for b in self._band(g["elo"].to_numpy())]) for k in (0, 1))
            g = g.with_columns(db_calibrated=pl.Series((g["db"].to_numpy() - mean) / sd * self.pool[1] + self.pool[0]))
        return g
