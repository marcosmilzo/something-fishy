"""Does move evidence with human models notice hidden help over several games earlier than credit above expected? Pilot, 28 trusted players.

    uv run python scripts/analysis/dated_pilot_evidence.py | tee data/analysis/dated_pilot/evidence.txt

Same players, games and made-up help as dated_pilot_change.py part 2: in the player's last N games a share of the moves is replaced by one of the
engine's five that costs at most 3 points of winning chance. The detector knows neither the game it started nor the share. All scores judge the very
same altered games. Help is spread at random, or comes in runs (after a helped move the next one is helped with chance 0.8; same share overall).
Scores: credit above expected (all positions, as before); evidence from Allie as it is, and from Maia-3 corrected (positions not yet decided).

A. Did this player change?    Largest rise after any moment, against his own games before it. Line: 1% of the honest players' games in shuffled order.
B. Is this player unusual?    Compared with other honest players, for the best "from game X until now", X can be the first game: also finds who always
   cheated. Line: 1% of made-up honest histories, put together from single games of other honest blitz players of nearly the same rating. These have no
   personal habits, so the line may be too low; how many of the 28 real players cross it is printed.
Evidence is used at four assumed shares of helped moves (0.1, 0.25, 0.5, 1). A: the best of the four, and the line pays for that choice. B: the average.

Reading, fixed before the run (2026-12-27), told to the owner and agreed. Question A, Allie against credit, random help, difference in players noticed:
  main test: a quarter of the moves over 20 games (credit noticed 54%). Better only if the whole 95% range of the difference is above zero.
  hard test: a tenth of the moves over 50 games (credit noticed 6%). If Allie stays below 20%, light help counts as unsolved.
Everything else is a side result. Ranges: players drawn again 4,000 times.

Added after the first run (2026-12-27), whose light help looked too good (5% -> 98%): helper_realism.py shows that the random helper above is far easier
to see than ChessFraud's real one. Two more honest tests of the same questions, same reading; the claims rest on these, not on the first run:
  --helper person   picks among the near-equal moves as a person would (by Allie's own chances), so it avoids odd moves. Matches real help closely
  --helper real     no made-up move at all: the helped move gets the evidence of a real helped ChessFraud move (3,556 of them), from a position where
                    the first choice was about as easy to find. Positions already decided are left as they were
Limits: made-up help from our own engine search; ratings do not rise with it; 28 players cannot confirm a 1% line.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl
from correction_blitz import load as lichess
from correction_blitz import options as lichess_options
from scipy.special import logsumexp
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold, cross_val_predict

from fishy.models.correction import Correction, Options, win
from fishy.models.human_evidence import RATES, evidence_of_all, move_evidence

D, P, KEYS = "data/analysis/detectors", Path("data/analysis/dated_pilot"), ["game", "player", "ply"]
SHUFFLES, DRAWS, MIN_BEFORE, MIN_AFTER, STAY, NEAR = 400, 20, 20, 5, 0.8, 3
LAYER = Path("models/correction/blitz_maia3.json")
HELPER = sys.argv[sys.argv.index("--helper") + 1] if "--helper" in sys.argv else "random"
SCORES = {"credit": "Credit above expected", "allie": "Allie", "maia3": "Maia-3 corrected"}


def pilot() -> pl.DataFrame:
    d = pl.read_parquet(f"{D}/pilot.parquet").join(pl.read_parquet(f"{D}/pilot_values_300000.parquet"), on=["fen", "played"], how="inner")
    return d.join(pl.read_parquet(P / "games.parquet").select("game", "date", "time"), on="game").sort("player", "date", "time", "game", "ply")


def evidence_table(name: str) -> np.ndarray:
    """Evidence of the move played (column 0) and of the engine's five (1 to 5), then the model's chance of those five, for every pilot position."""
    d = pilot()
    m = pl.concat([pl.read_parquet(f, columns=[*KEYS, name]) for f in sorted((P / name).glob("part_*.parquet"))])
    n = len(d)
    d = d.join(m, on=KEYS, how="inner", maintain_order="left")
    assert len(d) == n, f"{name} not complete"
    o = Options.read(d[name].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
    e = evidence_of_all(o, Correction.load(LAYER).chances(o) if name == "maia3" else None)
    out, ends = np.full((n, 11), np.nan), np.r_[o.start[1:], len(o.moves)]
    out[:, 0] = e[o.played]
    for i, best in enumerate(d["moves"].to_list()):
        where = {m: k for k, m in enumerate(o.moves[o.start[i] : ends[i]], o.start[i])}
        out[i, 1 : 1 + len(best)] = [e[where[m]] for m in best]
        out[i, 6 : 6 + len(best)] = [o.chance[where[m]] for m in best]
    return out


def credit(top, cp):
    return np.exp(-np.maximum(0, win(top) - win(cp)) / 4)


def features(d):
    w = win(np.array([list(v) + [-1000] * (5 - len(v)) for v in d["values"]], float))
    return np.c_[d["elo"].to_numpy(), w[:, 0], np.maximum(0, w[:, :1] - w[:, 1:]), d["n_legal"].to_numpy()]


def shares(e):
    """log(how much likelier with help on a share of the moves) for each assumed share; one row per share."""
    r = np.array(RATES)[:, None]
    return np.log(1 - r + r * np.exp(e))


def rise(s, n, spread):
    """A. s: (versions, games) sums, n: moves per game; largest standardised rise after any moment."""
    a, m = np.cumsum(s, -1), np.cumsum(n, -1)
    c = np.arange(MIN_BEFORE, s.shape[-1] - MIN_AFTER + 1) - 1
    nb, na = np.maximum(m[..., c], 1), np.maximum(m[..., -1:] - m[..., c], 1)
    return (((a[..., -1:] - a[..., c]) / na - a[..., c] / nb) / (spread * np.sqrt(1 / na + 1 / nb))).max(-1)


def score_a(name, s, n, spread):
    return rise(s[0], n, spread[0]) if name == "credit" else np.max([rise(s[k], n, spread[k]) for k in range(len(RATES))], 0)


def score_b(name, s, n, spread):
    """B. s: (shares, versions, games)."""
    tail = np.cumsum(s[..., ::-1], -1)[..., MIN_AFTER - 1 :]
    if name == "credit":
        moves = np.cumsum(n[..., ::-1], -1)[..., MIN_AFTER - 1 :]
        return (tail[0] / (spread[0] * np.sqrt(np.maximum(moves, 1)))).max(-1)
    both = np.moveaxis(tail, 0, -1).reshape(*tail.shape[1:-1], -1)
    return logsumexp(both, -1) - np.log(both.shape[-1])


def main():
    rng = np.random.default_rng(0)
    with ProcessPoolExecutor(2) as pool:
        table = dict(zip(("allie", "maia3"), pool.map(evidence_table, ("allie", "maia3")), strict=True))
    d = pilot()
    top = d["values"].list.first().to_numpy()
    open_ = np.abs(top) <= 600
    blitz = pl.read_parquet(f"{D}/blitz.parquet").join(pl.read_parquet(f"{D}/blitz_values_300000.parquet"), on=["fen", "played"], how="inner").filter(pl.col("elo") < 2400).sort(KEYS)
    assert not set(blitz["player"].str.to_lowercase()) & set(d["player"].str.to_lowercase())
    model = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.05, min_samples_leaf=60, random_state=0)
    x, y = features(blitz), credit(blitz["values"].list.first().to_numpy(), blitz["played_cp"].to_numpy())
    other = {"credit": (blitz, (y - cross_val_predict(model, x, y, groups=blitz["player"].to_numpy(), cv=GroupKFold(5)))[None])}
    want = model.fit(x, y).predict(features(d))
    h = pl.concat([lichess("fit"), lichess("test")]).filter(pl.col("elo") < 2400).sort(KEYS)
    for name in ("allie", "maia3"):
        o = lichess_options(h, name)
        other[name] = (h, shares(move_evidence(o, Correction.load(LAYER).chances(o) if name == "maia3" else None)))

    g = d.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first(), pl.len())
    gid = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    who, elo, G = g["player"].to_numpy(), g["elo"].to_numpy(), len(g)
    players = list(dict.fromkeys(who))
    index = [np.flatnonzero(who == p) for p in players]
    counts = {"credit": np.bincount(gid, minlength=G).astype(float), "allie": np.bincount(gid, open_, G)}
    counts["maia3"] = counts["allie"]
    values = np.array([list(v) + [np.nan] * (5 - len(v)) for v in d["values"]], float)
    allowed = np.nan_to_num(np.nanmax(win(values), 1, keepdims=True) - win(values), nan=99) <= NEAR
    options, choice = allowed.sum(1), np.argsort(~allowed, 1, kind="stable") + 1
    played_cp = d["played_cp"].to_numpy().astype(float)
    rows = np.arange(len(d))
    age = np.concatenate([np.arange(len(i))[::-1] for i in index])[gid]

    first = np.nan_to_num(table["allie"][:, 6])
    weight = np.cumsum(np.where(allowed, np.nan_to_num(table["allie"][:, 6:]) + 1e-9, 0), 1)
    weight /= weight[:, -1:]
    if HELPER == "real":
        true = pl.read_parquet("data/analysis/real_helped_moves.parquet")
        cuts = np.quantile(true["first"], (0.2, 0.4, 0.6, 0.8))
        kind, mine = np.searchsorted(cuts, true["first"].to_numpy()), np.searchsorted(cuts, first)
        same = [np.flatnonzero(kind == k) for k in range(5)]
        sizes = np.array([len(x) for x in same])
        lookup = np.full((5, sizes.max()), -1)
        for k, x in enumerate(same):
            lookup[k, : len(x)] = x
        true = {"credit": true["above"].to_numpy()[None], "allie": shares(true["allie"].to_numpy()), "maia3": shares(true["maia3"].to_numpy())}

    def altered(use):
        """The scores of every move when the moves in ``use`` are helped."""
        if HELPER == "real":
            use = use & open_
            row = lookup[mine, (rng.random(len(d)) * sizes[mine]).astype(int)]
            return {k: np.where(use, true[k][:, row], v) for k, v in honest_moves.items()}
        if HELPER == "person":
            pick = (rng.random(len(d))[:, None] > weight).sum(1) + 1
        else:
            pick = choice[rows, (rng.random(len(d)) * options).astype(int)]
        return per_move(np.where(use, pick, 0))

    def per_move(column):
        """column: 0 = the move really played, 1 to 5 = the engine's. One array (shares, moves) per score."""
        cp = np.where(column == 0, played_cp, values[rows, np.maximum(column, 1) - 1])
        out = {"credit": (credit(top, cp) - want)[None]}
        return out | {k: shares(t[rows, column]) * open_ for k, t in table.items()}

    def per_game(moves):
        return {k: np.array([np.bincount(gid, r, G) for r in v]) for k, v in moves.items()}

    honest_moves = per_move(np.zeros(len(d), int))
    honest = per_game(honest_moves)
    spread_a = {k: [v[0].std()] if k == "credit" else [r[open_].std() for r in v] for k, v in honest_moves.items()}
    line_a, line_b, spread_b = {}, {}, {}
    print(f"{len(players)} players, {G} games, {len(d)} moves, {open_.mean():.0%} of them not yet decided\n")
    print("Honest players in their real order above the line (0.3 expected of 28):")
    for name, label in SCORES.items():
        null_a, null_b = [], []
        t, e = other[name]
        key = t.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
        pool_s, pool_n = np.array([np.bincount(key, r) for r in e]), np.bincount(key).astype(float)
        pool_elo = t.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first())["elo"].to_numpy()
        spread_b[name] = [r.std() for r in e]
        for i in index:
            o = np.argsort(rng.random((SHUFFLES, len(i))), 1)
            null_a.append(score_a(name, honest[name][:, i][:, o], counts[name][i][o], spread_a[name]))
            near = np.argsort(np.abs(pool_elo[None] - elo[i][:, None]), 1)[:, :80]
            o = near[np.arange(len(i)), rng.integers(0, 80, (SHUFFLES, len(i)))]
            null_b.append(score_b(name, pool_s[:, o], pool_n[o], spread_b[name]))
        line_a[name], line_b[name] = np.quantile(np.concatenate(null_a), 0.99), np.quantile(np.concatenate(null_b), 0.99)
        a = [score_a(name, honest[name][:, i], counts[name][i], spread_a[name]) > line_a[name] for i in index]
        b = [score_b(name, honest[name][:, i], counts[name][i], spread_b[name]) > line_b[name] for i in index]
        print(f"  {label}: changed {sum(a)}, unusual {sum(b)}")

    def helped(share, runs):
        if not runs:
            return rng.random(len(d)) < share
        start, r, on, out = share * (1 - STAY) / (1 - share), rng.random(len(d)), False, np.zeros(len(d), bool)
        for j in range(len(d)):
            on = r[j] < (share if j == 0 or gid[j] != gid[j - 1] else STAY if on else start)
            out[j] = on
        return out

    draw = rng.integers(0, len(players), (4000, len(players)))

    def said(v, sign=""):
        lo, hi = np.percentile(100 * v[draw].mean(1), [2.5, 97.5])
        return f"{100 * v.mean():{sign}.0f} ({lo:{sign}.0f} to {hi:{sign}.0f})"

    print(f"\nhelper: {HELPER}")
    for runs in (False, True) if HELPER == "random" else (False,):
        lines = {"A": [], "B": []}
        for games in (5, 10, 20, 30, 50, 100):
            for share in (0.1, 0.25, 0.5):
                seen = {q: {k: np.zeros((DRAWS, len(index))) for k in SCORES} for q in "AB"}
                for j in range(DRAWS):
                    s = per_game(altered(helped(share, runs) & (age < games)))
                    for k in SCORES:
                        for p, i in enumerate(index):
                            if games < 100:
                                seen["A"][k][j, p] = score_a(k, s[k][:, i], counts[k][i], spread_a[k]) > line_a[k]
                            seen["B"][k][j, p] = score_b(k, s[k][:, i], counts[k][i], spread_b[k]) > line_b[k]
                for q in "AB":
                    if q == "A" and games == 100:
                        continue
                    v = {k: x.mean(0) for k, x in seen[q].items()}
                    lines[q].append(f"| {games if games < 100 else 'all'} | {share:.0%} | " + " | ".join(said(x) for x in v.values()) + f" | {said(v['allie'] - v['credit'], '+')} |")
        for q, title in (("A", "Did this player change?"), ("B", "Is this player unusual, compared with others?")):
            print(f"\n## {q}. {title} Help {'in runs' if runs else 'at random moments'}. Players noticed (%)\n| Helped games (the last ones) | Moves helped | " + " | ".join(SCORES.values()) + " | Allie against credit |\n|---:|---:|---:|---:|---:|---:|")
            print("\n".join(lines[q]), flush=True)


if __name__ == "__main__":
    main()
