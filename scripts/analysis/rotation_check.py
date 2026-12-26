"""How strict is our rule "find on three groups of players, check on the fourth, take turns"? What passes by luck, and what do we miss?

    uv run python scripts/analysis/rotation_check.py | tee data/analysis/rotation_check.txt

Like lucky_patterns.py: the real structure of ChessFraud's open players and the fixed groups, with 100 invented variables. 200 searches each.
"""

import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl

from fishy.eval.patterns import rotate

REPEATS = 200


def one(job):
    seed, effect, label, player, group = job
    x = np.random.default_rng(seed).normal(size=(len(label), 100))
    x[:, 0] += effect * label
    r = rotate(x, label, player, group, 200, seed)
    return r["confirmed"][0], r["confirmed"][1:].any()


if __name__ == "__main__":
    g = pl.read_parquet("data/analysis/detectors/chessfraud.parquet").group_by("game", maintain_order=True).agg(pl.col("player").first(), pl.col("assisted_game").first())
    where = {p: i for i, part in enumerate(json.load(open("configs/chessfraud_rotation.json"))["groups"]) for p in part}  # noqa: SIM115
    label, player = g["assisted_game"].to_numpy().astype(int), g["player"].to_numpy()
    group = np.array([where[p] for p in player])
    print("Real effect (standard deviations) | confirmed | a meaningless variable confirmed too")
    with ProcessPoolExecutor(3) as ex:
        for e in (0.0, 0.3, 0.5, 0.8):
            r = np.array(list(ex.map(one, [(s, e, label, player, group) for s in range(REPEATS)], chunksize=10)))
            print(f"  {e} | {r[:, 0].mean():.0%} | {r[:, 1].mean():.1%} of {REPEATS} searches")
