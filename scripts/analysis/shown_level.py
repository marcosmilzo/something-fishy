"""Judged at the level he shows: are strong honest players on a low account left alone, and is the selective cheater still noticed?

    sh scripts/analysis/shown_level_run.sh                                             # first: both models at raised ratings
    uv run python scripts/analysis/shown_level.py allie | tee data/analysis/shown_level/allie.txt          # or maia3

The score: src/fishy/models/shown_level.py. Two versions: help possible at the 3 most critical moves of a game ("level, critical"), or at every move ("level, all").
Next to them the three older scores of selective_cheater.py, on the very same accounts of 50 games:
  strong players   as in understated_rating.py: real honest players shown 400 points too low, accounts put together from the nearest 80 of the same group
  cheaters         last 50 games of the 28 pilot players, help on 1 or 2 moves in every game, moments "most critical" or "by feel"; helper "careful" (only
                   moves a player of his rating finds 1 time in 10) or "person". He chooses with the other human model
  honest pilot     the same 28 without help, their own real games
Line: 1% of accounts put together from honest players who really have the shown rating.

Reading, fixed before any result (2026-12-27), "level, critical", 50 games, the same limits the contrast had to meet:
  1. of the strong players from 2400 up at most 10% are above the line, with Allie AND with Maia-3;
  2. of the careful cheaters, 2 moves per game by feel, at least 50% are noticed, with Allie AND with Maia-3.
Both -> it replaces the account's rating in the detector. Only 1 -> it protects honest players but misses too much; only 2 -> no gain.
Everything else is a side result. 95% ranges: strong players drawn again 200 times; pilot players drawn again 4,000 times.
Limits: the ones of selective_cheater.py and understated_rating.py; he is assumed to keep one level through the 50 games.
"""

import sys
from pathlib import Path

import numpy as np
import polars as pl
from correction_blitz import KEYS
from dated_pilot_evidence import NEAR, pilot, score_b
from selective_cheater import FINDABLE, TOP, per_game, rank_in_game, read
from understated_rating import GROUPS, NEAREST, positions

from fishy.models.correction import Options, blitz_chances, win
from fishy.models.human_evidence import MODEL_WRONG, RATES, evidence_of_all
from fishy.models.shown_level import LEVELS, account_score, between, level_shown

MODEL = sys.argv[1] if len(sys.argv) > 1 else "allie"
OTHER = {"allie": "maia3", "maia3": "allie"}[MODEL]  # the cheater chooses with the model the detector does not use
GAMES, ACCOUNTS, REDRAWS, DRAWS = 50, 1000, 200, 10
OUT, SHARE = Path("data/analysis/shown_level"), np.array(RATES)[:, None, None]
OLD, NEW = ["all moves", "critical", "contrast"], ["level, critical", "level, all"]


def raised(name: str, up: int) -> pl.DataFrame:
    old = Path("data/analysis/dated_pilot/maia3_plus400")
    folder = old if (MODEL, name, up) == ("maia3", "pilot", 400) else OUT / f"{MODEL}_{name}_{up}"
    assert folder == old or (folder / "COMPLETE").exists(), f"{folder} not complete"
    d = pl.concat([pl.read_parquet(f, columns=[*KEYS, MODEL]) for f in sorted(folder.glob("part_*.parquet"))]).rename({MODEL: f"up{up}"})
    return d.unique(KEYS, keep="first", maintain_order=True)  # a continued run read some positions twice: shown_level_fill.py


class Games:
    """All moves of a set of games at every level: log chance of a move and the evidence it gives. Column 0 = played, 1 to 5 = the engine's five."""

    def __init__(self, d: pl.DataFrame, name: str, five: bool):
        n = len(d)
        for up in (400, 800):
            d = d.join(raised(name, up), on=KEYS, how="inner", maintain_order="left")
        assert len(d) == n, f"{name}: readings missing"
        opts = {}
        for up, column in ((0, MODEL), (400, "up400"), (800, "up800")):
            rating = np.minimum(d["shown"].to_numpy() + up, 2900)
            opts[up] = Options.read(d[column].to_list(), d["moves"].to_list(), d["values"].to_list(), rating, d["clock_before"].to_numpy(), d["played"].to_list())
            assert opts[up].moves == opts[0].moves
        o = opts[0]
        chance = {up: blitz_chances(x, MODEL) for up, x in opts.items()}
        ends, where = np.r_[o.start[1:], len(o.moves)], np.full((n, 6 if five else 1), -1)
        where[:, 0] = o.played
        if five:
            for i, best in enumerate(d["moves"].to_list()):
                at = {m: k for k, m in enumerate(o.moves[o.start[i] : ends[i]], o.start[i])}
                where[i, 1 : 1 + len(best)] = [at[m] for m in best]
        size = np.diff(np.r_[o.start, len(o.moves)])[o.position]
        self.logp, self.evidence = (np.empty((len(LEVELS), *where.shape)) for _ in range(2))
        for k, up in enumerate(LEVELS):
            p = between(chance, up, o.start)
            self.logp[k] = np.log((1 - MODEL_WRONG) * p + MODEL_WRONG / size)[where]
            self.evidence[k] = evidence_of_all(o, p)[where]
        g = d.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first(), pl.col("shown").first())
        self.gid = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
        self.true, self.shown, self.who, self.n = g["elo"].to_numpy(), g["shown"].to_numpy(), g["player"].to_numpy(), len(g)
        self.open = d["values"].list.first().abs().to_numpy() <= 600
        self.high = rank_in_game(o.stakes(chance[0]), self.gid, self.open) < TOP
        self.d = d

    def scores(self, column: np.ndarray, normal: np.ndarray) -> dict:
        """Everything the account scores need, per game, when the moves in ``column`` were played."""
        rows = np.arange(len(self.gid))
        logp, e = self.logp[:, rows, column], self.evidence[:, rows, column]

        def add(x):
            return np.array([np.bincount(self.gid, r, self.n) for r in x.reshape(-1, x.shape[-1])]).reshape(*x.shape[:-1], self.n)

        mix = np.log(1 - SHARE + SHARE * np.exp(e)[None])
        old = per_game(e[0], self.high, self.open, self.gid, self.n, normal)
        return old | {"honest": add(logp * self.open), "level, critical": add(mix * self.high), "level, all": add(mix * self.open)}


def judge(s: dict, pick: np.ndarray, spread: dict) -> dict:
    """Scores of accounts; pick: (accounts, games) = which games each consists of."""
    out = {k: score_b("credit" if k == "contrast" else "evidence", s[k][0][:, pick], s[k][1][pick], spread[k]) for k in OLD}
    return out | {k: account_score(s["honest"][:, pick], s[k][:, :, pick]) for k in NEW}


def main():
    rng = np.random.default_rng(0)
    honest = Games(pl.concat([positions(n, MODEL, 0) for n in ("blitz", "strong")]).filter(pl.col("shown") < 2400).sort(KEYS), "honest", False)
    low = Games(pl.concat([positions(n, MODEL, 400) for n in ("blitz", "strong")]).filter(pl.col("shown") < 2400, pl.col("elo") < 2800).sort(KEYS), "understated", False)
    whole = pilot()
    last = whole.select("player", "game").unique(maintain_order=True).group_by("player", maintain_order=True).tail(GAMES)
    keep = whole.with_row_index("row").join(last, on=["player", "game"], how="semi", maintain_order="left")["row"].to_numpy()
    base = pl.concat([pl.read_parquet(f, columns=[*KEYS, MODEL]) for f in sorted(Path(f"data/analysis/dated_pilot/{MODEL}").glob("part_*.parquet"))])
    d = whole[keep].join(base, on=KEYS, how="inner", maintain_order="left").with_columns(shown=pl.col("elo")).rename({"clock": "clock_before"})
    real = Games(d, "pilot", True)
    other_stakes, other = (x[keep] for x in read(OTHER))

    raw = honest.scores(np.zeros(len(honest.gid), int), np.zeros(honest.n))["contrast"]
    fit = np.polyfit(honest.shown[raw[1] > 0], raw[0][0][raw[1] > 0], 1)
    ref, strong = (x.scores(np.zeros(len(x.gid), int), np.polyval(fit, x.shown)) for x in (honest, low))
    spread = {k: [np.sqrt(np.var(r[n > 0] - n[n > 0] * r.sum() / n.sum()) / n[n > 0].mean()) for r in s] for k, (s, n) in ((k, ref[k]) for k in OLD)}
    names = NEW + OLD

    def draw(ratings, targets, pool):
        near = np.argsort(np.abs(ratings[pool][None] - targets[:, None]) + rng.random((len(targets), len(pool))) / 10, 1)[:, :NEAREST]
        return pool[near[np.arange(len(targets))[:, None], rng.integers(0, near.shape[1], (len(targets), GAMES))]]

    def line(targets):
        got = [judge(ref, draw(honest.shown, rng.choice(targets, ACCOUNTS), np.arange(honest.n)), spread) for _ in range(6)]
        return {k: np.quantile(np.concatenate([x[k] for x in got]), 0.99) for k in names}, got[0]

    print(f"# {MODEL}, cheater chooses with {OTHER}: {honest.n} reference games, {low.n} games shown 400 points too low, {real.n} pilot games")
    print("\n## Strong honest players on a low account: above the 1% line (%), 50 games\n| True rating | Level found above the account | " + " | ".join(names) + " |\n|---|---:|" + "---:|" * len(names))
    verdict = {}
    for a, b in GROUPS:
        i = np.flatnonzero((low.true >= a) & (low.true < b))
        cut, _ = line(low.shown[i])
        pick = draw(low.shown, rng.choice(low.shown[i], ACCOUNTS), i)
        got = judge(strong, pick, spread)
        again = [judge(strong, draw(low.shown, rng.choice(low.shown[i], 100), rng.choice(i, len(i))), spread) for _ in range(REDRAWS)]
        cells = []
        for k in names:
            x = [100 * (r[k] > cut[k]).mean() for r in again]
            cells.append(f"{100 * (got[k] > cut[k]).mean():.0f} ({np.percentile(x, 2.5):.0f} to {np.percentile(x, 97.5):.0f})")
        verdict[a] = 100 * (got["level, critical"] > cut["level, critical"]).mean()
        print(f"| {a}-{b - 1} | {level_shown(strong['honest'][:, pick]).mean():+.0f} | " + " | ".join(cells) + " |", flush=True)

    index = np.array([np.flatnonzero(real.who == p) for p in dict.fromkeys(real.who)], dtype=object)
    short = [len(i) for i in index]
    assert min(short) == GAMES, short
    pick = np.stack(list(index)).astype(int)
    cut, reference = line(real.shown)
    normal = np.polyval(fit, real.shown)
    print(f"\nlevel found for the reference accounts: {level_shown(ref['honest'][:, draw(honest.shown, rng.choice(real.shown, ACCOUNTS), np.arange(honest.n))]).mean():+.0f}")
    w = win(np.array([list(v) + [np.nan] * (5 - len(v)) for v in real.d["values"]], float))
    fine = np.nan_to_num(np.nanmax(w, 1, keepdims=True) - w, nan=99) <= NEAR
    boot = rng.integers(0, len(pick), (4000, len(pick)))

    def said(v):
        lo, hi = np.percentile(100 * v[boot].mean(1), [2.5, 97.5])
        return f"{100 * v.mean():.0f} ({lo:.0f} to {hi:.0f})"

    print("\n## The 28 pilot players, last 50 games: above the 1% line (%)\n| What happens | Level found above the account | " + " | ".join(names) + " |\n|---|---:|" + "---:|" * len(names))
    s = real.scores(np.zeros(len(real.gid), int), normal)
    got = judge(s, pick, spread)
    print(f"| honest, their real games | {level_shown(s['honest'][:, pick]).mean():+.0f} | " + " | ".join(said(got[k] > cut[k]) for k in names) + " |")
    for helper in ("careful", "person"):
        ok = fine & (np.nan_to_num(other[:, 6:]) >= FINDABLE) if helper == "careful" else fine
        weight = np.cumsum(np.where(ok, np.nan_to_num(other[:, 6:]) + 1e-9, 0), 1)
        weight /= np.maximum(weight[:, -1:], 1e-12)
        possible = real.open & ok.any(1)
        for k in (1, 2):
            for where in ("most critical", "by feel"):
                seen, found = {n: [] for n in names}, []
                for _ in range(DRAWS):
                    noise = rng.gumbel(size=len(w)) if where == "by feel" else 0
                    use = rank_in_game(np.log(np.maximum(other_stakes, 1e-6)) + noise, real.gid, possible) < k
                    move = np.minimum((rng.random(len(w))[:, None] > weight).sum(1) + 1, 5)
                    s = real.scores(np.where(use, move, 0), normal)
                    got = judge(s, pick, spread)
                    found.append(level_shown(s["honest"][:, pick]).mean())
                    for n in names:
                        seen[n].append(got[n] > cut[n])
                rate = {n: np.mean(v, 0) for n, v in seen.items()}
                if (helper, k, where) == ("careful", 2, "by feel"):
                    verdict["cheater"] = 100 * rate["level, critical"].mean()
                print(f"| {helper}, {k} per game, {where} | {np.mean(found):+.0f} | " + " | ".join(said(rate[n]) for n in names) + " |", flush=True)
    print(f"\nReading, {MODEL}: 1. strong players from 2400 up flagged {verdict[2400]:.0f}% (at most 10): {'met' if verdict[2400] <= 10 else 'NOT met'}. "
          f"2. careful cheaters noticed {verdict['cheater']:.0f}% (at least 50): {'met' if verdict['cheater'] >= 50 else 'NOT met'}.")
    assert set(reference) == set(names)


if __name__ == "__main__":
    main()
