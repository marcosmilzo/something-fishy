"""Correction layer: turns a human model's chances into chances that hold for honest players of this rating, with this clock.

For every legal move the model's own chance is reweighted and the chances of a position are made to sum to 1 again (a conditional logit):

    log new chance = sum over move facts x situation of weight * fact * situation + constant

Move facts: log of the model's chance (and its square), what the move costs in win probability (and its root), being the engine's first choice,
being outside the engine's five best. Situation: rating, clock left, how hard the position is (the model's own uncorrected stakes).
With all weights zero except 1 on the log chance, nothing changes: the fit is pulled towards that ("no correction").
It never looks at the move played, except when it is fitted.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

SMALLEST = 1e-6
FORMS = {  # which parts of the situation are used, from simple to rich; the choice is made on the fitting players only
    "strength": (["log_chance"], ["one", "rating"]),
    "rating": (None, ["one", "rating", "rating2"]),
    "clock": (None, ["one", "rating", "rating2", "clock", "clock_rating"]),
    "hard": (None, ["one", "rating", "rating2", "clock", "clock_rating", "hard", "hard_rating"]),
}
FACTS = ["log_chance", "log_chance2", "cost", "root_cost", "first", "outside"]


def win(cp) -> np.ndarray:
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


@dataclass
class Options:
    """All legal moves of many positions, one after the other. ``start``: where each position begins."""

    moves: list[str]
    start: np.ndarray
    chance: np.ndarray  # of the human model, sums to 1 per position
    cost: np.ndarray  # points of win probability; a move outside the engine's five costs as much as the fifth
    first: np.ndarray
    outside: np.ndarray
    rating: np.ndarray  # one per position, like clock
    clock: np.ndarray
    played: np.ndarray = field(default_factory=lambda: np.empty(0, int))  # index into moves

    @classmethod
    def read(cls, chances: list[str], engine_moves: list[list[str]], values: list[list[int]], rating, clock, played: list[str] | None = None) -> Options:
        moves, p, cost, first, outside, start, hit = [], [], [], [], [], [], []
        for i, (text, best, v) in enumerate(zip(chances, engine_moves, values, strict=True)):
            model, w = json.loads(text), win(v)
            loss = dict(zip(best, np.maximum(0, w[0] - w), strict=True))
            last, names = loss[best[-1]], list(model)
            if best[0] not in model:
                raise ValueError(f"position {i}: the engine's first choice is not among the model's moves")
            start.append(len(moves))
            if played is not None:
                hit.append(len(moves) + names.index(played[i]))
            q = np.array(list(model.values()))
            moves += names
            p.append(q / q.sum())
            cost += [loss.get(m, last) for m in names]
            first += [m == best[0] for m in names]
            outside += [m not in loss for m in names]
        return cls(moves, np.array(start), np.concatenate(p), np.array(cost), np.array(first, float), np.array(outside, float),
                   np.asarray(rating, float), np.asarray(clock, float), np.array(hit, int))

    @property
    def position(self) -> np.ndarray:
        return np.repeat(np.arange(len(self.start)), np.diff(np.r_[self.start, len(self.moves)]))

    def add(self, x: np.ndarray) -> np.ndarray:
        """Sum over the moves of each position."""
        return np.add.reduceat(x, self.start)

    def stakes(self, chance: np.ndarray | None = None) -> np.ndarray:
        """Points of win probability a typical player would lose here (critical moment score, version 1)."""
        return self.add((self.chance if chance is None else chance) * self.cost)

    def take(self, keep: np.ndarray) -> Options:
        """Only the positions where ``keep`` is true."""
        rows, size = keep[self.position], np.diff(np.r_[self.start, len(self.moves)])[keep]
        new = np.cumsum(rows) - 1
        return Options([m for m, r in zip(self.moves, rows, strict=True) if r], np.r_[0, np.cumsum(size)[:-1]].astype(int), self.chance[rows], self.cost[rows], self.first[rows],
                       self.outside[rows], self.rating[keep], self.clock[keep], new[self.played[keep]] if len(self.played) else self.played)

    def facts(self) -> dict[str, np.ndarray]:
        lp = np.log(np.maximum(self.chance, SMALLEST))
        return {"log_chance": lp, "log_chance2": lp**2 / 10, "cost": self.cost / 10, "root_cost": np.sqrt(self.cost / 10), "first": self.first, "outside": self.outside}

    def situation(self) -> dict[str, np.ndarray]:
        z, t = (np.clip(self.rating, 800, 2600) - 1600) / 400, np.log((np.clip(self.clock, 1, 600) + 5) / 100)
        h = np.log1p(self.stakes()) - 1
        return {"one": np.ones(len(z)), "rating": z, "rating2": z**2, "clock": t, "clock_rating": t * z, "hard": h, "hard_rating": h * z}


@dataclass
class Correction:
    form: str
    pull: float  # how strongly the weights are held near "no correction"
    weights: np.ndarray | None = None

    def _table(self, o: Options) -> np.ndarray:
        names, where = FORMS[self.form]
        facts, situation, pos = o.facts(), o.situation(), o.position
        return np.column_stack([facts[f] * situation[s][pos] for f in names or FACTS for s in where])

    def _none(self, n: int) -> np.ndarray:
        w = np.zeros(n)
        w[0] = 1  # log_chance x one
        return w

    def fit(self, o: Options) -> Correction:
        x, size = self._table(o), np.diff(np.r_[o.start, len(o.moves)])
        none, chosen = self._none(x.shape[1]), x[o.played].sum(0)

        def loss(w):
            s = x @ w
            top = np.maximum.reduceat(s, o.start)
            e = np.exp(s - np.repeat(top, size))
            total = o.add(e)
            value = (np.log(total) + top).sum() - s[o.played].sum() + self.pull * ((w - none) ** 2).sum()
            return value / len(o.start), ((e / np.repeat(total, size)) @ x - chosen + 2 * self.pull * (w - none)) / len(o.start)

        done = minimize(loss, none, jac=True, method="L-BFGS-B", options={"maxiter": 2000, "ftol": 1e-11, "gtol": 1e-7})
        if not done.success:
            raise RuntimeError(done.message)
        self.weights = done.x
        return self

    def chances(self, o: Options) -> np.ndarray:
        s, size = self._table(o) @ self.weights, np.diff(np.r_[o.start, len(o.moves)])
        e = np.exp(s - np.repeat(np.maximum.reduceat(s, o.start), size))
        return e / np.repeat(o.add(e), size)

    def save(self, path: Path, **about) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(about | {"form": self.form, "pull": self.pull, "weights": self.weights.tolist()}, indent=1))

    @classmethod
    def load(cls, path: Path) -> Correction:
        d = json.loads(path.read_text())
        return cls(d["form"], d["pull"], np.array(d["weights"]))


def blitz_chances(o: Options, model: str, folder: Path = Path("models/correction")) -> np.ndarray:
    """The chances to use for blitz, as decided on 2026-12-27: Allie as it is below 2400 and corrected from 2400 up; Maia-3 always corrected."""
    if model not in ("allie", "maia3"):
        raise ValueError(model)
    high = (o.rating >= 2400)[o.position]
    low = o.chance if model == "allie" else Correction.load(folder / "blitz_maia3.json").chances(o)
    return np.where(high, Correction.load(folder / f"blitz_strong_{model}.json").chances(o), low) if high.any() else low
