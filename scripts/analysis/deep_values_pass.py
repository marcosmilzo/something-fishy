"""Deeper values for the engine's five best moves and the move played, for scores that give credit to near-equal moves.

    caffeinate -i uv run python scripts/analysis/deep_values_pass.py niemann --nodes 300000     # about 90 minutes

Same idea as detector_positions.py (20,000 nodes), 15 times deeper, with clean engine memory for every position so that a rerun
gives the same answer. Writes data/analysis/detectors/<set>_values_<nodes>.parquet: fen, played, moves, values, played_cp
(centipawns for the mover, mate = 1000). Saves every 1,000 positions; run again to continue.
"""

import argparse
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import chess
import chess.engine
import polars as pl

from fishy.features.engine import open_stockfish

D, LINES = Path("data/analysis/detectors"), 5
SCHEMA = {"fen": pl.String, "played": pl.String, "moves": pl.List(pl.String), "values": pl.List(pl.Int64), "played_cp": pl.Int64}


def cp(info) -> int:
    return max(-1000, min(1000, info["score"].relative.score(mate_score=1000)))


def work(job):
    rows, nodes, program = job
    engine, out = open_stockfish(program, threads=1, hash_mb=128), []
    for fen, played in rows:
        board, move, fresh = chess.Board(fen), chess.Move.from_uci(played), object()
        lines = engine.analyse(board, chess.engine.Limit(nodes=nodes), multipv=LINES, game=fresh)
        moves, values = [i["pv"][0] for i in lines], [cp(i) for i in lines]
        if move in moves:
            own = values[moves.index(move)]
        else:  # outside the five best: searched alone with one line's share, never rated above the fifth
            own = min(values[-1], cp(engine.analyse(board, chess.engine.Limit(nodes=nodes // LINES), root_moves=[move], game=fresh)))
        out.append((fen, played, [m.uci() for m in moves], values, own))
    engine.quit()
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("set", choices=("niemann", "masters", "online", "chessfraud", "blitz", "peers", "pilot", "strong"))
    ap.add_argument("--workers", type=int, default=8, help="processor cores to use")
    ap.add_argument("--nodes", type=int, default=300_000)
    ap.add_argument("--engine", help="another Stockfish program; needs --label")
    ap.add_argument("--label", default="", help="added to the file name, such as sf15")
    ap.add_argument("--save-every", type=int, default=1000, help="positions between two saves")
    ap.add_argument("--limit", type=int, help="only this many positions, for a trial")
    a = ap.parse_args()
    if bool(a.engine) != bool(a.label):
        ap.error("--engine and --label go together, so that two engines never share a file")
    path, start = D / f"{a.set}_values_{a.nodes}{'_' + a.label if a.label else ''}{'_trial' if a.limit else ''}.parquet", time.time()
    done = pl.read_parquet(path) if path.exists() else pl.DataFrame(schema=SCHEMA)
    todo = pl.read_parquet(D / f"{a.set}.parquet").select("fen", "played").unique().sort("fen", "played").join(done, on=["fen", "played"], how="anti")
    todo = todo.sample(fraction=1, shuffle=True, seed=0).rows()[: a.limit]
    with ProcessPoolExecutor(a.workers) as ex:
        # One continuous stream of small jobs: no core waits at the end of a block for the slowest one. Results arrive in the order of todo.
        rows, total = [], len(done) + len(todo)
        for part in ex.map(work, [(todo[k : k + 25], a.nodes, a.engine) for k in range(0, len(todo), 25)]):
            rows += part
            if len(rows) >= a.save_every or len(done) + len(rows) == total:
                done, rows = pl.concat([done, pl.DataFrame(rows, schema=SCHEMA, orient="row")]), []
                done.write_parquet(path)
                print(f"{len(done)} of {total} positions, {time.time() - start:.0f} s", flush=True)
