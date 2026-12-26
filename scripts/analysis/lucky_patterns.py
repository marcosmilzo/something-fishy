"""How many patterns would we "find" by luck alone, and does our correction stop them without losing real ones?

    uv run python scripts/analysis/lucky_patterns.py | tee data/analysis/lucky_patterns.txt

Uses the real structure of ChessFraud's open players (who played how many games, which were helped) with invented variables that are
pure noise, 300 times. Then the same with one real effect among them, of different sizes (in standard deviations).
"""

from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from fishy.eval.patterns import screen

REPEATS, SHUFFLES, NUMBERS, EFFECTS = 300, 300, (1, 20, 100), (0.0, 0.3, 0.5, 0.8)


def one(job):
    seed, number, effect, label, player = job
    x = np.random.default_rng(seed).normal(size=(len(label), number))
    x[:, 0] += effect * label
    r = screen(x, label, player, SHUFFLES, seed)
    return (r["p"] < 0.05).sum(), (r["p_all"] < 0.05).any(), r["p_all"][0] < 0.05


if __name__ == "__main__":
    g = pl.read_parquet("data/analysis/detectors/chessfraud.parquet").group_by("game", maintain_order=True).agg(pl.col("player").first(), pl.col("assisted_game").first())
    label, player = g["assisted_game"].to_numpy().astype(int), g["player"].to_numpy()
    both = sum(0 < label[player == p].mean() < 1 for p in np.unique(player))
    print(f"{len(g)} player-games, {len(np.unique(player))} players, {both} with both kinds of game")
    with ProcessPoolExecutor(3) as ex:
        print("\nPure noise | patterns that look real (p < 0.05) | at least one after our correction")
        for n in NUMBERS:
            r = np.array(list(ex.map(one, [(s, n, 0.0, label, player) for s in range(REPEATS)], chunksize=10)))
            print(f"  {n:>3} variables | {r[:, 0].mean():.1f} on average | {r[:, 1].mean():.0%} of searches")
        print("\nOne real effect among 100 variables: how often do we still find it after the correction?")
        for e in EFFECTS[1:]:
            r = np.array(list(ex.map(one, [(s, 100, e, label, player) for s in range(REPEATS)], chunksize=10)))
            print(f"  {e} standard deviations: {r[:, 2].mean():.0%}")
