"""Composite critical score, part 3 "choosing how to suffer": the values for the real test (help_starts_suffer.py). Definitions: suffer_sample.py.

    sh scripts/analysis/suffer_full_run.sh        all steps in order, continues where it stopped

    ... suffer_full.py prepare     positions and options
    ... suffer_full.py engine      Stockfish, 300,000 positions per search, one thread each, all cores

Positions: ChessFraud's 32 open players, the moments of help_starts.py (helped games, his previous move was his own, position can be judged) where he is worse
but not lost (winning chance 10 to 40) from move 8 on.
Changed against the sample, before any result: the move he played is NOT added to the options (his own weak moves would raise the score exactly where nobody
helped); only the engine's five moves that cost at most 10 points count. And the replies come from Allie, who knows the clock, as well as from Maia-3.
The engine values every reply that is likely with either model (95% covered, 8 at most from each).
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess
import chess.engine
import numpy as np
import polars as pl
from suffer_sample import COST, likely

from fishy.features.engine import open_stockfish
from fishy.models.correction import win

OUT, NODES, WORKERS = Path("data/analysis/suffer"), 300_000, 10


def moments():
    """All moments where help can start, with stakes and whether part 3 applies."""
    m = pl.read_parquet("data/tables/chessfraud_moves.parquet").sort("game", "player", "ply")
    s = pl.read_parquet("data/analysis/correction/chessfraud_stakes.parquet").select("game", "player", "ply", pl.col("stakes_allie").alias("s"))
    m = m.with_columns(free=~pl.col("helped").shift(1).over("game", "player")).join(s, on=["game", "player", "ply"], how="left", maintain_order="left")
    d = m.filter(pl.col("free"), pl.col("helped_game"), pl.col("helped").any().over("game", "player"), pl.col("s").is_not_null())
    return d.with_columns(worse=pl.col("before").is_between(10, 40) & (pl.col("ply") >= 14))


def prepare():
    h = pl.read_parquet("data/analysis/detectors/human/chessfraud_positions.parquet").select("game", "ply", "history").unique(["game", "ply"])
    d = moments().filter("worse")
    n = len(d)
    d = d.join(h, on=["game", "ply"], how="inner", maintain_order="left")
    assert len(d) == n
    rows = []
    for r in d.to_dicts():
        w = win(np.array(r["values"], float))
        good = [m for m, x in zip(r["moves"], w, strict=True) if w.max() - x <= COST]
        for m in good if len(good) > 1 else []:
            b = chess.Board(r["fen"])
            b.push_uci(m)
            if not b.is_game_over():
                rows.append({"game": r["game"], "player": r["player"], "ply": r["ply"], "option": m, "fen": b.fen(), "history": f"{r['history']} {m}".strip(), "elo": r["opp_elo"],
                             "opp_elo": r["elo"], "played": next(iter(b.legal_moves)).uci()})  # "played" only because maia3_predict.py wants one; it means nothing
    pl.DataFrame(rows).write_parquet(OUT / "full_replies.parquet")
    print(f"{n} moments where he is worse, {len(rows)} options to look behind")


def engine():
    d = pl.read_parquet(OUT / "full_replies.parquet")
    a, m = (pl.read_parquet(OUT / f"full_{x}.parquet") for x in ("allie", "maia3"))
    assert len(a) == len(m) == len(d) and (a["option"] == d["option"]).all() and (a["ply"] == d["ply"]).all()
    d = d.with_columns(a["allie"], m["maia3"])
    jobs = [(fen, sorted(set(likely(json.loads(x))) | set(likely(json.loads(y))))) for fen, x, y in d.select("fen", "allie", "maia3").iter_rows()]
    begin = time.time()

    def work(part):
        e, out = open_stockfish(threads=1, hash_mb=64), {}
        for i in part:
            b = chess.Board(jobs[i][0])
            e.configure({"Clear Hash": None})
            found = e.analyse(b, chess.engine.Limit(nodes=NODES), multipv=len(jobs[i][1]), root_moves=[chess.Move.from_uci(q) for q in jobs[i][1]])
            out[i] = json.dumps({x["pv"][0].uci(): x["score"].pov(not b.turn).score(mate_score=1000) for x in found})
        e.quit()
        return out

    with ThreadPoolExecutor(WORKERS) as pool:
        got = {k: v for part in pool.map(work, [range(w, len(jobs), WORKERS) for w in range(WORKERS)]) for k, v in part.items()}
    d.with_columns(cp=pl.Series([got[i] for i in range(len(jobs))])).write_parquet(OUT / "full_values.parquet")
    print(f"{len(jobs)} searches, {time.time() - begin:.0f} s")


if __name__ == "__main__":
    {"prepare": prepare, "engine": engine}[sys.argv[1]]()
