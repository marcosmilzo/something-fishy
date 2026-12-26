"""The chess pro's check: does a player go wrong at hard moments as often as people of this level do?

    uv run python scripts/analysis/fails_enough.py | tee data/analysis/fails_enough.txt

Hard moment = a typical player of this rating would lose 5 points of win probability or more there on average (stakes, Maia-3 and
Stockfish; never looks at the move played). Needs both tables of build_tables.py.
1. Honest Lichess rapid players: do they lose what Maia-3 expects? If not, honest players of some ratings would look suspicious:
   the reason for the correction layer. 2. ChessFraud, open players: do helped games lose less than expected, compared with honest ones?
The score of a game is (expected - lost) at its hard moments, added up, divided by the root of their number. Between players and
ratings the expected loss is corrected with a line fitted on honest Lichess players. Ranges: 95%, drawing whole players again 2,000 times.
"""

import numpy as np
import polars as pl

rng = np.random.default_rng(0)
HARD = 5.0


def load(name):
    return pl.read_parquet(f"data/tables/{name}_moves.parquet").filter(pl.col("skipped").is_null())


def spread(d, f):
    parts = d.sort("player", "game", "ply").partition_by("player")
    v = [f(pl.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])) for _ in range(300)] if len(parts) < 100 else None
    if v is None:  # many players: add up per player first, which gives the same answer much faster
        g = d.group_by("player").agg(pl.col("lost").sum(), pl.col("stakes").sum(), pl.len()).sort("player").select("lost", "stakes", "len").to_numpy()
        s = np.array([g[rng.integers(0, len(g), len(g))].sum(0) for _ in range(2000)])
        v = s[:, 0] / s[:, 1]
    return f"{np.nanpercentile(v, 2.5):.2f} to {np.nanpercentile(v, 97.5):.2f}"


def ratio(d):
    return d["lost"].sum() / d["stakes"].sum()


def auc(bad, good):
    return ((bad[:, None] > good).mean() + (bad[:, None] >= good).mean()) / 2


honest, real = load("online"), load("chessfraud")
print("1. Honest Lichess rapid players: points really lost / points Maia-3 expects (1.00 = exactly right, lower = better than expected)")
print("| Rating | All moments | Hard moments | Hard moments, n |\n|---|---:|---:|---:|")
for lo, hi in ((800, 1200), (1200, 1600), (1600, 2000), (2000, 2900)):
    a = honest.filter(pl.col("elo").is_between(lo, hi - 1))
    h = a.filter(pl.col("stakes") >= HARD)
    if len(h) < 30:
        print(f"| {lo}-{hi - 1} | too few hard moments | | {len(h)} |")
        continue
    print(f"| {lo}-{hi - 1} | {ratio(a):.2f} ({spread(a, ratio)}) | {ratio(h):.2f} ({spread(h, ratio)}) | {len(h)} |")

h = honest.filter(pl.col("stakes") >= HARD)
line = np.linalg.lstsq(np.c_[h["stakes"], h["stakes"] * h["elo"] / 1000], h["lost"].to_numpy(), rcond=None)[0]
expected = pl.col("stakes") * (line[0] + line[1] * pl.col("elo") / 1000)

print("\n2. ChessFraud, open players: points lost / corrected expectation")
real = real.with_columns(want=expected)
share = real.group_by("game", "player", maintain_order=True).agg(pl.col("helped").cast(pl.Float64).mean().alias("share"))
real = real.join(share, on=["game", "player"], maintain_order="left").filter(pl.col("helped_game") | (pl.col("share") == 0))
hard = real.filter(pl.col("stakes") >= HARD)
for name, s in (("honest games", hard.filter(~pl.col("helped_game"))), ("own moves in helped games", hard.filter(pl.col("helped_game") & ~pl.col("helped"))), ("helped moves", hard.filter("helped"))):
    f = lambda d: d["lost"].sum() / d["want"].sum()
    print(f"  {name}: {f(s):.2f} ({spread(s, f)}), {len(s)} hard moments")

games = hard.group_by("game", "player", maintain_order=True).agg(((pl.col("want") - pl.col("lost")).sum() / pl.len().sqrt()).alias("score"), pl.len().alias("n"), pl.col("helped_game").first(), pl.col("share").first())
games.write_parquet("data/analysis/fails_enough_games.parquet")
print(f"\n3. Alone, does it separate helped from honest games? {len(games)} of {real.select('game', 'player').n_unique()} player-games have a hard moment, {games['n'].median():.0f} on average (median)")
for k in (1, 4):
    g = games.filter(pl.col("n") >= k)
    parts = g.sort("player", "game").partition_by("player")

    def f(d):
        return auc(d.filter("helped_game")["score"].to_numpy(), d.filter(~pl.col("helped_game"))["score"].to_numpy())

    v = [f(pl.concat([parts[i] for i in rng.integers(0, len(parts), len(parts))])) for _ in range(2000)]
    print(f"  at least {k} hard moment(s): AUC {f(g):.0%} ({np.percentile(v, 2.5):.0%} to {np.percentile(v, 97.5):.0%}), {g['helped_game'].sum()} helped and {(~g['helped_game']).sum()} honest games")
