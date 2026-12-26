"""Does help come in runs inside a game, or do some games simply have more help? And does the opponent's reply change it?

    uv run python scripts/analysis/help_runs.py | tee data/analysis/help_runs.txt

ChessFraud, open players only, decisions from half-move 21 on, games with some help but not on every decision.
Runs: we shuffle the helped moves inside each game 2,000 times. If help did not come in runs, the real order would look like a shuffled one.
Opponent: winning chance gained by the opponent's reply = chance at my next turn minus chance right after my move (authors' Stockfish 17).
Between games: does help in one game go with help in the player's next game of the same tournament, beyond how often he takes help?
Ranges: 95%, drawing whole players again 4,000 times.
"""

import json
from itertools import pairwise

import numpy as np
import polars as pl

rng = np.random.default_rng(0)
split = json.load(open("configs/chessfraud_split.json"))  # noqa: SIM115
raw = pl.read_parquet("data/external/chessfraud/full.parquet").filter(pl.col("player_id").is_in(split["open"]))
print("columns:", ", ".join(raw.columns))
used = raw.filter("is_used").sort("game_id", "half_move").with_columns(helped=pl.col("is_cheating_move").cast(pl.Float64))
groups = [g["helped"].to_numpy() for _, g in used.group_by("game_id", maintain_order=True)]


def after(gs):
    a, b = np.concatenate([g[:-1] for g in gs]), np.concatenate([g[1:] for g in gs])
    return np.array([b[a == 1].mean(), b[a == 0].mean()])


print("\n1. Is the next decision helped, after a helped / an own one?")
for name, lo, hi in (("all games with some help", 0, 1), ("help on 10-90% of decisions", 0.1, 0.9), ("help on 25-75%", 0.25, 0.75)):
    gs = [g for g in groups if len(g) > 1 and 0 < g.mean() < 1 and lo <= g.mean() <= hi]
    real, fake = after(gs), np.array([after([rng.permutation(g) for g in gs]) for _ in range(2000)])
    print(f"  {name} ({len(gs)} games): real {real[0]:.0%} / {real[1]:.0%}; shuffled inside each game {fake[:, 0].mean():.0%} / {fake[:, 1].mean():.0%}; "
          f"gap {real[0] - real[1]:.0%} against at most {(fake[:, 0] - fake[:, 1]).max():.0%} in 2,000 shuffles")

after_col = next((c for c in ("eval_after", "eval_after_move") if c in used.columns), None)
if after_col:
    ch = lambda c: 100 / (1 + (-0.00368208 * pl.col(c)).exp())
    d = used.with_columns(now=ch("eval_before"), left=ch(after_col)).with_columns(prev=pl.col("helped").shift(1).over("game_id"), gift=pl.col("now") - pl.col("left").shift(1).over("game_id"))
    share = d.group_by("game_id").agg(pl.col("helped").mean().alias("share"))
    d = d.join(share, on="game_id").filter((pl.col("share") > 0) & (pl.col("share") < 1)).drop_nulls(["prev", "gift"])
    print(f"\n2. After the opponent's reply: check of the sign, median change {d['gift'].median():+.1f} points; share within 5 points {(d['gift'].abs() <= 5).mean():.0%}")
    for state, label in ((1, "help continues after a helped move"), (0, "help starts after an own move")):
        print(f"  {label}, by winning chance the reply gave me")
        for lo, hi in pairwise((-101, 2, 10, 101)):
            s = d.filter((pl.col("prev") == state) & (pl.col("gift") >= lo) & (pl.col("gift") < hi))
            g = s.group_by("player_id", maintain_order=True).agg(pl.col("helped").sum().alias("a"), pl.len().alias("b")).select("a", "b").to_numpy()
            b = g[rng.integers(0, len(g), (4000, len(g)))].sum(1)
            r = b[:, 0] / b[:, 1]
            print(f"    {lo:>4} to {hi:<4} {s['helped'].mean():>4.0%} ({np.percentile(r, 2.5):.0%} to {np.percentile(r, 97.5):.0%})  n={len(s)}, {len(g)} players")

order = [c for c in ("round", "round_number", "game_date", "date", "game_start_time", "start_time") if c in raw.columns]
print("\n3. Between games; columns that give the order:", order or "none")
if order:
    pg = raw.group_by("tournament_id", "player_id", "game_id").agg(pl.col("is_cheating_player_game").first().cast(pl.Float64).alias("h"), pl.col(order[0]).first().alias("o")).sort("tournament_id", "player_id", "o")
    seqs = [g["h"].to_numpy() for _, g in pg.group_by("tournament_id", "player_id", maintain_order=True)]
    seqs = [s for s in seqs if 0 < s.mean() < 1]
    real, fake = after(seqs), np.array([after([rng.permutation(s) for s in seqs]) for _ in range(2000)])
    gap = fake[:, 0] - fake[:, 1]
    print(f"  {len(seqs)} player-tournaments with both kinds of game: next game helped {real[0]:.0%} after a helped one, {real[1]:.0%} after an honest one; "
          f"shuffled {fake[:, 0].mean():.0%} / {fake[:, 1].mean():.0%}; gap {real[0] - real[1]:+.0%}, shuffles {np.percentile(gap, 2.5):+.0%} to {np.percentile(gap, 97.5):+.0%}")
