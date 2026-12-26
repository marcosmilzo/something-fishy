"""What is in ChessFraud, and how did the volunteers use the engine? Open players only (configs/chessfraud_split.json).

    uv run python scripts/analysis/chessfraud_describe.py | tee data/analysis/chessfraud_describe.txt

Decisions = moves from half-move 21 on (the authors' "is_used"). Winning chances come from the authors' Stockfish 17 values.
Ranges: 95%, drawing whole players again 4,000 times, because the moves of one player are not independent.
"""

import json
from itertools import pairwise

import numpy as np
import polars as pl

rng = np.random.default_rng(0)
split = json.load(open("configs/chessfraud_split.json"))  # noqa: SIM115
df = pl.read_parquet("data/external/chessfraud/full.parquet").filter(pl.col("player_id").is_in(split["open"]))
df = df.with_columns(chance=100 / (1 + (-0.00368208 * pl.col("eval_before")).exp()), helped=pl.col("is_cheating_move").cast(pl.Float64), hint=pl.col("player_hint_shown").cast(pl.Float64))
used = df.filter("is_used")
games = used.group_by("game_id", maintain_order=True).agg(pl.col("player_id", "player_elo", "is_cheating_player_game", "assistance_search_depth").first(), pl.len().alias("n"), pl.col("helped").mean().alias("share"), pl.col("helped").sum().alias("k"))
print(f"{df['player_id'].n_unique()} players, {df['game_id'].n_unique()} player-games ({len(games)} with decisions), {len(df)} moves, {len(used)} decisions")
allg = df.group_by("game_id").agg(pl.col("is_cheating_player_game").first(), pl.len().alias("moves"), pl.col("helped").sum().alias("k"))
print(f"assisted: {allg['is_cheating_player_game'].mean():.1%} of player-games, {df['helped'].mean():.1%} of moves, {used['helped'].mean():.1%} of decisions")
print(f"label check: honest games with an assisted move {allg.filter(~pl.col('is_cheating_player_game'))['k'].gt(0).sum()}; assisted games without one {allg.filter('is_cheating_player_game')['k'].eq(0).sum()}")

print("\nPlayers: rating, player-games, assisted, share of decisions assisted in those games")
per = games.group_by("player_id", maintain_order=True).agg(pl.col("player_elo").mean(), pl.len().alias("games"), pl.col("is_cheating_player_game").mean().alias("assisted"),
                                      pl.col("share").filter(pl.col("is_cheating_player_game")).mean().alias("share")).sort("player_elo")
for x in per.iter_rows(named=True):
    print(f"  {x['player_elo']:>5.0f} {x['games']:>4} {x['assisted']:>5.0%} {x['share'] if x['share'] is not None else float('nan'):>5.0%}")
k = per.drop_nulls().filter(pl.col("share").is_not_nan())


def corr(a, b):
    v = k.select(a, b).to_numpy()
    boot = [np.corrcoef(v[i].T)[0, 1] for i in rng.integers(0, len(v), (4000, len(v)))]
    return f"{np.corrcoef(v.T)[0, 1]:+.2f} ({np.nanpercentile(boot, 2.5):+.2f} to {np.nanpercentile(boot, 97.5):+.2f}), {len(v)} players"


print("Correlation of rating with: share of games assisted", corr("player_elo", "assisted"), "| share of decisions assisted in those games", corr("player_elo", "share"))

c = games.filter(pl.col("is_cheating_player_game"))
print("\nAssisted games by share of decisions assisted: " + "; ".join(f"{lo:.0%}-{hi:.0%}: {((c['share'] >= lo) & (c['share'] < hi + (hi == 1))).sum()}" for lo, hi in ((0, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 0.75), (0.75, 1.0))))

inside = used.filter(pl.col("is_cheating_player_game")).sort("game_id", "half_move").with_columns(before=pl.col("helped").shift(1).over("game_id"), previous=pl.col("chance").shift(1).over("game_id"))
print(f"\nInside assisted games: after an assisted move the next is assisted {inside.filter(pl.col('before') == 1)['helped'].mean():.0%}, after an own move {inside.filter(pl.col('before') == 0)['helped'].mean():.0%}")
start = inside.filter(pl.col("before") == 0)  # decisions where help could start


def table(name, col, cuts):
    print(f"\nHelp starts, by {name} (decisions after an own move, assisted games)")
    for lo, hi in pairwise(cuts):
        s = start.filter((pl.col(col) >= lo) & (pl.col(col) < hi))
        g = s.group_by("player_id", maintain_order=True).agg(pl.col("helped").sum().alias("a"), pl.len().alias("b")).select("a", "b").to_numpy()
        if len(g) < 5:
            continue
        i = rng.integers(0, len(g), (4000, len(g)))
        b = g[i].sum(1)
        print(f"  {lo:>5} to {hi:<5} {s['helped'].mean():>4.0%} ({np.percentile(b[:, 0] / b[:, 1], 2.5):.0%} to {np.percentile(b[:, 0] / b[:, 1], 97.5):.0%})  n={len(s)}")


table("winning chance before the move", "chance", (0, 20, 40, 60, 80, 101))
table("half-move", "half_move", (21, 31, 41, 61, 81, 400))
table("clock left in seconds", "clock_remaining_time", (0, 30, 60, 120, 180, 301))
start = start.with_columns(fall=pl.col("previous") - pl.col("chance"))
table("winning chance lost since the previous turn", "fall", (-101, -5, 5, 15, 101))

print("\nMatches with Stockfish 17 depth 15, and think time (median seconds), decisions")
for name, s in (("honest games", used.filter(~pl.col("is_cheating_player_game"))), ("own moves in assisted games", inside.filter(pl.col("helped") == 0)), ("assisted moves", inside.filter(pl.col("helped") == 1))):
    print(f"  {name}: {(s['move_player'] == s['move_stockfish_15']).mean():.1%}, {s['move_thinking_time'].median():.1f} s, loss {s['normalized_centipawn_loss'].mean() * 100:.1f} points, n={len(s)}")
r = df.filter(pl.col("helped") == 1)["assistance_line_rank"].drop_nulls()
print("Line followed: " + ", ".join(f"{i}: {(r == i).mean():.0%}" for i in range(1, 6)), f"(known for {len(r)} of {int(df['helped'].sum())} assisted moves)")
