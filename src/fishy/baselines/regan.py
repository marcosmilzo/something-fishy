"""Ken Regan's choice model and cheating test, rebuilt from his papers. His own program is not public.

From Regan & Biswas, "Psychometric Modeling of Decision Making Via Game Play" (2013): equations 4-8 and section VII.
See docs/literature/regan-ipr.md. The idea: engine values alone give the chance that a player of a given rating picks each
move; compare how often he found the best move, and how much he lost, with what those chances predict.

Where we differ from him, because his details are unpublished or too slow for us:
- five moves are searched, not all; the values of the others are extrapolated (idea from the ChessForensics paper);
- error is averaged on the scaled values (his "ASD"), not on raw pawns;
- s and c are straight lines in rating, fitted to our own honest players and engine settings;
- the final number merges the two tests; his recipe for his public screening index (ROI) is not published.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import polars as pl
from scipy.optimize import least_squares

MAX_ADVANTAGE = 300  # centipawns; more decided positions are not counted
SIGMA_MM, SIGMA_ASD = 1.15, 1.4  # his allowance for moves that are not independent and for model error
MAX_LOSS = 6.0  # pawns


def scale(pawns: np.ndarray) -> np.ndarray:
    """People notice a difference less when one side is far ahead: the integral of 1/(1+|z|)."""
    return np.sign(pawns) * np.log1p(np.abs(pawns))


@dataclass
class Decisions:
    """Scaled loss of every legal move (rows: decisions, best move first, inf = no such move) and of the move played."""

    loss: np.ndarray
    played: np.ndarray
    best: np.ndarray  # did he play the engine's first choice?
    elo: np.ndarray

    def __len__(self) -> int:
        return len(self.played)

    def take(self, i: np.ndarray) -> Decisions:
        return Decisions(self.loss[i], self.played[i], self.best[i], self.elo[i])


def counted(df: pl.DataFrame) -> pl.DataFrame:
    return df.filter(pl.col("values").list.first().abs() <= MAX_ADVANTAGE)


def prepare(df: pl.DataFrame) -> Decisions:
    """From the rows of ``features.choices`` (already passed through ``counted``)."""
    n, width = len(df), int(df["n_legal"].max())
    loss = np.full((n, width), np.inf)
    top = np.array([v[0] / 100 for v in df["values"]])
    for i, (values, legal) in enumerate(zip(df["values"], df["n_legal"], strict=True)):
        d = np.maximum.accumulate(np.maximum(0, (values[0] - np.array(values)) / 100))
        k = min(len(d), legal)
        loss[i, :k] = d[:k]
        if legal > k:
            step = max(0.05, d[k - 1] - d[k - 2]) if k > 1 else 0.05
            loss[i, k:legal] = d[k - 1] + step * np.arange(1, legal - k + 1)
    played = np.maximum(0, top - df["played_cp"].to_numpy() / 100)

    def scaled(x, t):
        return scale(t) - scale(t - np.minimum(x, MAX_LOSS))

    return Decisions(np.where(np.isfinite(loss), scaled(loss, top[:, None]), np.inf), scaled(played, top),
                     (df["rank"] == 1).to_numpy(), df["elo"].to_numpy().astype(float))


def probabilities(loss: np.ndarray, s: np.ndarray | float, c: np.ndarray | float) -> np.ndarray:
    """Equation 7: p_i = p_0 ** exp((loss_i / s) ** c), with p_0 set so that each row adds up to 1."""
    s, c = (np.broadcast_to(np.asarray(x, float), len(loss))[:, None] for x in (s, c))
    real = np.isfinite(loss)
    alpha = np.where(real, np.exp(np.minimum((np.where(real, loss, 0) / s) ** c, 50)), np.inf)
    log_p0 = -np.log(real.sum(1, keepdims=True))  # from here Newton's method climbs to the answer safely
    for _ in range(60):
        p = np.where(real, np.exp(np.where(real, alpha, 0) * log_p0), 0)
        slope = np.where(real, np.where(real, alpha, 0) * p, 0).sum(1, keepdims=True)
        step = (p.sum(1, keepdims=True) - 1) / slope
        log_p0 = np.minimum(log_p0 - step, -1e-12)
        if np.abs(step).max() < 1e-10:
            break
    return np.where(real, np.exp(np.where(real, alpha, 0) * log_p0), 0)


def projections(d: Decisions, s, c) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each decision: chance of the best move, expected scaled loss, and its variance."""
    p, loss = probabilities(d.loss, s, c), np.where(np.isfinite(d.loss), d.loss, 0)
    mean = (p * loss).sum(1)
    return p[:, 0], mean, (p * loss**2).sum(1) - mean**2


def fit_sc(d: Decisions) -> tuple[float, float]:
    """Regan's "FF" fit: choose s and c so that best-move rate and average loss are exactly reproduced."""

    def miss(q):
        p, e, v = projections(d, *np.exp(q))
        return [(p.sum() - d.best.sum()) / np.sqrt((p * (1 - p)).sum() + 1e-9), (e.sum() - d.played.sum()) / np.sqrt(v.sum() + 1e-9)]

    fit = least_squares(miss, np.log([0.1, 0.5]), bounds=(np.log([0.002, 0.1]), np.log([3, 3])), diff_step=1e-3)
    return tuple(np.exp(fit.x))


@dataclass
class ReganModel:
    s_line: np.ndarray = field(default_factory=lambda: np.zeros(2))  # slope, intercept of log s against rating
    c_line: np.ndarray = field(default_factory=lambda: np.zeros(2))
    ipr_line: np.ndarray = field(default_factory=lambda: np.zeros(2))  # rating from the average loss on the reference positions
    sigma: tuple[float, float] = (SIGMA_MM, SIGMA_ASD)
    offset: tuple[float, float] = (0.0, 0.0)
    corr: float = 0.0
    bands: list[dict] = field(default_factory=list)
    reference: Decisions | None = None

    @classmethod
    def fit(cls, honest: pl.DataFrame, width: int = 200, seed: int = 0) -> ReganModel:
        """``honest`` needs columns ``game`` and ``player`` besides those of ``features.choices``."""
        honest = counted(honest)
        d, m = prepare(honest), cls()
        band = (d.elo // width * width).astype(int)
        for b in np.unique(band):
            i = np.flatnonzero(band == b)
            if len(i) >= 500:
                s, c = fit_sc(d.take(i))
                m.bands.append({"band": int(b), "elo": d.elo[i].mean(), "n": len(i), "s": s, "c": c, "mm": d.best[i].mean(), "asd": d.played[i].mean()})
        elo, w = np.array([b["elo"] for b in m.bands]), np.sqrt([b["n"] for b in m.bands])
        m.s_line = np.polyfit(elo, np.log([b["s"] for b in m.bands]), 1, w=w)
        m.c_line = np.polyfit(elo, [b["c"] for b in m.bands], 1, w=w)
        m.reference = d.take(np.random.default_rng(seed).choice(len(d), min(3000, len(d)), replace=False))
        losses = [projections(m.reference, *m.skill(e))[1].mean() for e in elo]
        m.ipr_line = np.polyfit(losses, elo, 1)
        m._calibrate(honest)
        return m

    def skill(self, elo):
        """s and c expected at this rating."""
        return np.exp(np.polyval(self.s_line, elo)), np.clip(np.polyval(self.c_line, elo), 0.1, 3)

    def _calibrate(self, honest: pl.DataFrame) -> None:
        """Replace his 1.15 and 1.4 by the spread our own honest player-games really show."""
        self.sigma, self.offset, self.corr = (1.0, 1.0), (0.0, 0.0), 0.0
        z = self.score(honest, ["game", "player"], min_moves=10)
        a, b = z["z_mm"].to_numpy(), z["z_asd"].to_numpy()
        self.sigma, self.offset = (a.std(), b.std()), (a.mean(), b.mean())
        self.corr = float(np.corrcoef(a, b)[0, 1])

    def score(self, df: pl.DataFrame, by: list[str], min_moves: int = 10, ipr: bool = False) -> pl.DataFrame:
        """One row per group. Positive z: closer to the engine than expected at that rating. ``index`` = 50 + 5 z, like Regan's ROI."""
        df = counted(df)
        d = prepare(df)
        p, e, v = projections(d, *self.skill(d.elo))
        t = df.select(by).with_columns(row=pl.Series(np.arange(len(df))), hit=pl.Series(d.best.astype(float)), p=pl.Series(p), pv=pl.Series(p * (1 - p)),
                                       loss=pl.Series(d.played), e=pl.Series(e), v=pl.Series(v), elo=pl.Series(d.elo))
        g = t.group_by(by, maintain_order=True).agg(pl.len().alias("moves"), pl.col("elo").mean(), pl.col("hit").mean().alias("mm"), pl.col("p").mean().alias("mm_expected"),
                                                    pl.col("loss").mean().alias("asd"), pl.col("e").mean().alias("asd_expected"),
                                                    ((pl.col("hit") - pl.col("p")).sum() / pl.col("pv").sum().sqrt()).alias("raw_mm"),
                                                    ((pl.col("e") - pl.col("loss")).sum() / pl.col("v").sum().sqrt()).alias("raw_asd"), pl.col("row"))
        g = g.filter(pl.col("moves") >= min_moves).with_columns(
            z_mm=(pl.col("raw_mm") - self.offset[0]) / self.sigma[0], z_asd=(pl.col("raw_asd") - self.offset[1]) / self.sigma[1])
        g = g.with_columns(z=(pl.col("z_mm") + pl.col("z_asd")) / np.sqrt(2 + 2 * self.corr)).with_columns(index=50 + 5 * pl.col("z"))
        if ipr:
            g = g.with_columns(ipr=pl.Series([self.ipr(d.take(np.array(r))) for r in g["row"].to_list()]))
        return g.drop("row", "raw_mm", "raw_asd")

    def ipr(self, d: Decisions) -> float:
        """Intrinsic Performance Rating: the rating whose play these moves look like (section VII). Noisy below about 200 moves."""
        return float(np.polyval(self.ipr_line, projections(self.reference, *fit_sc(d))[1].mean()))
