"""One deeper search per position for the best move only, for a trustworthy match rate (T1).

    uv run python scripts/analysis/best_move_pass.py niemann --nodes 100000      # about 35 minutes for 22,313 positions

Adds to detector_positions.py, whose five-line search is too shallow to name the best move (see best_move_stability.py).
Writes data/analysis/detectors/<set>_best_<nodes>.parquet: fen, deep_best, deep_cp. Saves as it goes; run again to continue.
"""

import argparse
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import chess
import chess.engine
import polars as pl

from fishy.features.engine import open_stockfish

D = Path("data/analysis/detectors")


def work(job):
    fens, nodes = job
    engine, out = open_stockfish(threads=1, hash_mb=64), []
    for fen in fens:
        info = engine.analyse(chess.Board(fen), chess.engine.Limit(nodes=nodes), game=object())
        out.append((fen, info["pv"][0].uci(), info["score"].relative.score(mate_score=1000)))
    engine.quit()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("set", choices=("niemann", "masters", "online"))
    ap.add_argument("--nodes", type=int, default=100_000)
    a = ap.parse_args()
    path, start = D / f"{a.set}_best_{a.nodes}.parquet", time.time()
    done = pl.read_parquet(path) if path.exists() else pl.DataFrame(schema={"fen": pl.String, "deep_best": pl.String, "deep_cp": pl.Int64})
    todo = pl.read_parquet(D / f"{a.set}.parquet")["fen"].unique().sort().to_frame().join(done, on="fen", how="anti")["fen"].to_list()
    with ProcessPoolExecutor(8) as ex:
        for i in range(0, len(todo), 2000):
            block = todo[i : i + 2000]
            rows = [r for part in ex.map(work, [(block[k : k + 50], a.nodes) for k in range(0, len(block), 50)]) for r in part]
            done = pl.concat([done, pl.DataFrame(rows, schema=done.schema, orient="row")])
            done.write_parquet(path)
            print(f"{len(done)} positions, {time.time() - start:.0f} s", flush=True)
