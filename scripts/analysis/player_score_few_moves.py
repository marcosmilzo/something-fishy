"""One or two helped moves per game: does reading the moves in order cost anything, and is it different from 2400 up? docs/player-score.md

    uv run python scripts/analysis/player_score_few_moves.py allie | tee data/analysis/player_score/few_moves_allie.txt        # or maia3

Owner's expectation (2026-12-27): very strong players need only one move at the right time, so there is no run of helped moves for order to find.
Player score (src/fishy/models/player_score.py) with and without order; next to them, without order, only the 3 most critical moves of each game.
Accounts of 100 games, help in the last 50:
  pilot      28 real players, 100 dated games each, rated up to about 2430
  2400 up    437 honest games of as many players. Half of them make the line, the other half the accounts, then the other way round. An account is put
             together from the 80 games nearest in rating, so it has no personal habits and games come back more than once: rougher
Cheater: chooses moments and moves with the other human model. 1 or 2 moves per game, at the most critical moments or by feel (chance proportional to the
stakes). "careful": only moves a player of his rating finds at least 1 time in 10; "person": any near-equal move. For comparison: a tenth of the moves, in runs.
Line: 1% of accounts put together from honest players of nearly the same rating.

Reading, fixed before the run (2026-12-27). Number: players noticed with order minus without, average of the four careful cases (1 or 2 moves, both ways to
choose the moment), detector Allie, each group apart. Next to it always the difference for help in runs, so that gain and cost are both seen.
  order loses in a group     the whole 95% range is below zero and the loss is at least 5 points
  from 2400 up it loses      proposed to the owner: no order from 2400 up
  only in the pilot          the price of the owner's decision, written down; no change
  neither                    the decision stands, also from 2400 up as far as this rough test can say
Maia-3 must point the same way, else "not settled". The score with only critical moves is a side result.
Ranges: 95%. Pilot: players drawn again 4,000 times. 2400 up: games of both halves drawn again 100 times, lines made again each time.
"""

import sys

import numpy as np
import polars as pl
from correction_blitz import load
from dated_pilot_evidence import KEYS, NEAR, P, pilot
from selective_cheater import FINDABLE, TOP, rank_in_game

from fishy.models.correction import Options, blitz_chances, win
from fishy.models.human_evidence import evidence_of_all
from fishy.models.player_score import account_score, game_scores

MODEL = sys.argv[1] if len(sys.argv) > 1 else "allie"
OTHER = {"allie": "maia3", "maia3": "allie"}[MODEL]
GAMES, HELPED, NEAREST, DRAWS, REDRAWS, STAY, PART = 100, 50, 80, 10, 100, 0.8, 0.1
SCORES = ("with order", "without order", "only critical moves")
CASES = [(h, k, w) for h in ("careful", "person") for k in (1, 2) for w in ("critical", "by feel")] + [("careful", 0, "in runs"), ("person", 0, "in runs")]
MAIN = [c for c in CASES if c[0] == "careful" and c[1]]
rng = np.random.default_rng(0)


def look(d, model):
    """Stakes of every position; evidence of the move played (column 0) and of the engine's five; the model's chance of those five (6 to 10)."""
    o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
    chance = blitz_chances(o, model)
    e, out, ends = evidence_of_all(o, chance), np.full((len(d), 11), np.nan), np.r_[o.start[1:], len(o.moves)]
    out[:, 0] = e[o.played]
    for i, best in enumerate(d["moves"].to_list()):
        at = {m: k for k, m in enumerate(o.moves[o.start[i] : ends[i]], o.start[i])}
        out[i, 1 : 1 + len(best)] = [e[at[m]] for m in best]
        out[i, 6 : 6 + len(best)] = [chance[at[m]] for m in best]
    return o.stakes(chance), out


class Set:
    """Honest games with everything needed to insert help. ``d`` sorted by player, game in order of date, ply."""

    def __init__(self, d):
        self.gid = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
        g = d.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first())
        self.who, self.elo, self.n, self.rows = g["player"].to_numpy(), g["elo"].to_numpy(), len(g), np.arange(len(d))
        stakes, self.table = look(d, MODEL)
        self.stakes, other = look(d, OTHER)
        values = np.array([list(v) + [np.nan] * (5 - len(v)) for v in d["values"]], float)
        w = win(values)
        self.open = np.abs(values[:, 0]) <= 600
        self.high = rank_in_game(stakes, self.gid, self.open) < TOP
        near = np.nan_to_num(np.nanmax(w, 1, keepdims=True) - w, nan=99) <= NEAR
        self.first, self.can, self.weight = np.r_[True, self.gid[1:] != self.gid[:-1]], {}, {}
        for helper in ("careful", "person"):
            allowed = near & (np.nan_to_num(other[:, 6:]) >= FINDABLE) if helper == "careful" else near
            weight = np.cumsum(np.where(allowed, np.nan_to_num(other[:, 6:]) + 1e-9, 0), 1)
            self.can[helper], self.weight[helper] = self.open & allowed.any(1), weight / np.maximum(weight[:, -1:], 1e-12)

    def scores(self, e):
        """(habits, games) for each score."""
        e = np.where(self.open, e, 0.0)
        return {"with order": game_scores(e, self.gid, self.n), "without order": game_scores(e, self.gid, self.n, False), "only critical moves": game_scores(np.where(self.high, e, 0.0), self.gid, self.n, False)}

    def helped(self, helper, k, where):
        """Evidence when every game has help of this kind."""
        can = self.can[helper]
        if where == "in runs":
            r, use, on, begin = rng.random(len(can)), np.zeros(len(can), bool), False, PART * (1 - STAY) / (1 - PART)
            for j in range(len(can)):
                on = r[j] < (PART if self.first[j] else STAY if on else begin)
                use[j] = on
            use &= can
        else:
            value = self.stakes if where == "critical" else np.log(np.maximum(self.stakes, 1e-6)) + rng.gumbel(size=len(can))
            use = rank_in_game(value, self.gid, can) < k
            assert np.bincount(self.gid, use).max() <= k
        pick = np.minimum((rng.random(len(can))[:, None] > self.weight[helper]).sum(1) + 1, 5)
        return np.where(use, self.table[self.rows, pick], self.table[:, 0])


def near_games(elo, pool, targets):
    """Accounts: (accounts, games) numbers out of ``pool``, each game one of the nearest in rating to the account's rating."""
    close = np.argsort(np.abs(elo[pool][None] - targets[:, None]) + rng.random((len(targets), len(pool))) / 10, 1)[:, :NEAREST]
    return pool[close[np.arange(len(targets))[:, None], rng.integers(0, close.shape[1], (len(targets), GAMES))]]


def lines(honest, elo, pool, targets, accounts):
    pick = near_games(elo, pool, rng.choice(targets, accounts))
    return {s: np.quantile(account_score(honest[s][:, pick]), 0.99) for s in SCORES}


def report(title, value, again):
    """value: {(case, score): %}, again: the same, redrawn (arrays)."""

    def said(x, b, sign=""):
        lo, hi = np.percentile(b, [2.5, 97.5])
        return f"{x:{sign}.0f} ({lo:{sign}.0f} to {hi:{sign}.0f})"

    print(f"\n## {title}. Players noticed (%)\n| Help in the last {HELPED} of {GAMES} games | {' | '.join(SCORES)} | order: gain or cost |\n|---|---:|---:|---:|---:|")
    for c in [None, *CASES]:
        name = "**none (honest)**" if c is None else f"{c[0]}, {'a tenth of the moves, in runs' if not c[1] else f'{c[1]} per game, {c[2]}'}"
        diff = said(value[c, SCORES[0]] - value[c, SCORES[1]], again[c, SCORES[0]] - again[c, SCORES[1]], "+")
        print(f"| {name} | " + " | ".join(said(value[c, s], again[c, s]) for s in SCORES) + f" | {diff} |")
    d = np.mean([value[c, SCORES[0]] - value[c, SCORES[1]] for c in MAIN])
    b = np.mean([again[c, SCORES[0]] - again[c, SCORES[1]] for c in MAIN], 0)
    print(f"\n**Reading, {title}:** order, average of the four careful cases: {said(d, b, '+')} points -> {'order LOSES' if np.percentile(b, 97.5) < 0 and d <= -5 else 'order does not lose by the rule'}")


def main():
    columns = [*KEYS, "elo", "clock", "played", "moves", "values", "allie", "maia3"]
    pool = pl.concat([load(part, name) for part in ("fit", "test") for name in ("blitz", "strong")]).rename({"clock_before": "clock"}).select(columns).sort("player", "game", "ply")
    honest = Set(pool)
    base = honest.scores(honest.table[:, 0])

    d = pilot()
    for m in ("allie", "maia3"):
        n = len(d)
        d = d.join(pl.concat([pl.read_parquet(f, columns=[*KEYS, m]) for f in sorted((P / m).glob("part_*.parquet"))]), on=KEYS, how="inner", maintain_order="left")
        assert len(d) == n
    real = Set(d.select(columns))
    index = [np.flatnonzero(real.who == p) for p in dict.fromkeys(real.who)]
    age = np.concatenate([np.arange(len(i))[::-1] for i in index])
    line = {}
    for s in SCORES:
        made = []
        for i in index:
            close = np.argsort(np.abs(honest.elo[None] - real.elo[i][:, None]), 1, kind="stable")[:, :NEAREST]
            made.append(account_score(base[s][:, close[np.arange(len(i)), rng.integers(0, NEAREST, (300, len(i)))]]))
        line[s] = np.quantile(np.concatenate(made), 0.99)
    own = real.scores(real.table[:, 0])
    print(f"# Detector {MODEL}, the cheater chooses with {OTHER}")
    seen = {(None, s): np.array([100.0 * (account_score(own[s][:, None, i])[0] > line[s]) for i in index]) for s in SCORES}
    for c in CASES:
        for _ in range(DRAWS):
            x = real.scores(real.helped(*c))
            for s in SCORES:
                y = np.where(age < HELPED, x[s], own[s])
                seen.setdefault((c, s), np.zeros(len(index)))
                seen[c, s] += [100 * (account_score(y[:, None, i])[0] > line[s]) / DRAWS for i in index]
    draw = rng.integers(0, len(index), (4000, len(index)))
    report(f"Pilot, {len(index)} real players", {k: v.mean() for k, v in seen.items()}, {k: v[draw].mean(1) for k, v in seen.items()})

    strong = np.flatnonzero(honest.elo >= 2400)
    top = Set(pool.filter(pl.col("elo") >= 2400))
    assert (top.who == honest.who[strong]).all()
    assert len(set(top.who)) == top.n
    base = top.scores(top.table[:, 0])
    help_ = {c: [top.scores(top.helped(*c)) for _ in range(DRAWS)] for c in CASES}
    order = rng.permutation(top.n)
    halves = order[: top.n // 2], order[top.n // 2 :]

    def measure(sets, accounts, made_up):
        out = {}
        for a, b in (sets, sets[::-1]):  # a makes the line, b the accounts
            cut = lines(base, top.elo, a, top.elo[b], made_up)
            pick = near_games(top.elo, b, rng.choice(top.elo[b], accounts))
            for c in [None, *CASES]:
                for s in SCORES:
                    own_, new = base[s][:, pick], base[s][:, pick] if c is None else None
                    if c is not None:
                        new = own_.copy()
                        which = rng.integers(0, DRAWS)
                        new[..., -HELPED:] = help_[c][which][s][:, pick[:, -HELPED:]]
                    out[c, s] = out.get((c, s), 0) + 50 * (account_score(new) > cut[s]).mean()
        return out

    first = [measure(halves, 500, 4000) for _ in range(4)]
    value = {k: np.mean([f[k] for f in first]) for k in first[0]}
    redrawn = [measure(tuple(rng.choice(h, len(h)) for h in halves), 200, 1500) for _ in range(REDRAWS)]
    report(f"From 2400 up, {top.n} games", value, {k: np.array([r[k] for r in redrawn]) for k in value})
    print(f"Median rating of these games: {np.median(top.elo):.0f}, highest {top.elo.max()}")


if __name__ == "__main__":
    main()
