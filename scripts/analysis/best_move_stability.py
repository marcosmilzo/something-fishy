"""Is "the engine's best move" stable at our small search budget? It decides the match rate, so noise there spoils every detector.

    uv run python scripts/analysis/best_move_stability.py      # about 2 minutes on 8 cores

1. Two runs of detector_positions.py on the same positions of Niemann's games (20,000 nodes, five lines): how often do they agree?
   Needs a kept copy of an earlier run, data/analysis/detectors/niemann_run1.parquet.
2. 400 random positions: agreement of several budgets with a search of 2,000,000 nodes, and the time each takes.
"""

import time
from concurrent.futures import ProcessPoolExecutor

import chess
import chess.engine
import numpy as np
import polars as pl

from fishy.features.engine import open_stockfish

D = "data/analysis/detectors"
BUDGETS = [(20_000, 5), (20_000, 1), (100_000, 5), (100_000, 1), (300_000, 1), (2_000_000, 1)]


def search(job):
    fens, nodes, lines = job
    engine, start, out = open_stockfish(threads=1, hash_mb=64), time.time(), []
    for fen in fens:
        info = engine.analyse(chess.Board(fen), chess.engine.Limit(nodes=nodes), multipv=lines, game=object())  # a new game each time: clean memory
        out.append(info[0]["pv"][0].uci())
    engine.quit()
    return out, time.time() - start


if __name__ == "__main__":
    a, b = (pl.read_parquet(f"{D}/{f}.parquet") for f in ("niemann_run1", "niemann"))
    both = a.join(b.select("event", "ply", "fen", "played", "best", "rank", "values"), on=["event", "ply", "fen", "played"], suffix="_2").unique(["event", "ply", "fen"])
    same = (both["best"] == both["best_2"]).mean()
    print(f"1. {len(both)} positions searched twice: same best move in {same:.1%}")
    t = both.group_by("event").agg(pl.len(), (pl.col("rank") == 1).mean().alias("a"), (pl.col("rank_2") == 1).mean().alias("b")).filter(pl.col("len") >= 100)
    diff = (t["a"] - t["b"]).to_numpy() * 100
    print(f"   match rate per event ({len(t)} events): correlation of the two runs {np.corrcoef(t['a'], t['b'])[0, 1]:.2f}, typical difference {diff.std():.1f} points, largest {np.abs(diff).max():.1f}")

    d = b.filter(pl.col("values").list.first().abs() <= 300).sample(400, seed=0)
    fens, played, found = d["fen"].to_list(), d["played"].to_list(), {}
    with ProcessPoolExecutor(8) as ex:
        for nodes, lines in BUDGETS:
            parts = list(ex.map(search, [(fens[i::8], nodes, lines) for i in range(8)]))
            best = [""] * len(fens)
            for i, (moves, _) in enumerate(parts):
                best[i::8] = moves
            found[nodes, lines] = best, sum(s for _, s in parts) / len(fens)
    deep = found[BUDGETS[-1]][0]
    print("\n2. | Nodes | Lines | Same best move as 2,000,000 nodes | He played it | Seconds per position |\n   |---:|---:|---:|---:|---:|")
    for (nodes, lines), (best, sec) in found.items():
        print(f"   | {nodes:,} | {lines} | {np.mean([x == y for x, y in zip(best, deep, strict=True)]):.1%} | {np.mean([x == y for x, y in zip(best, played, strict=True)]):.1%} | {sec:.3f} |")
