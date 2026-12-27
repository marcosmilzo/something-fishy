"""Why does the trap work? Engine lines behind the sample positions of suffer_sample.py that are shown to the owner as boards.

    uv run python scripts/analysis/suffer_boards.py | tee data/analysis/suffer/boards.txt

For each: his move, the human reply, and Stockfish's best continuation (2 million positions), next to the line after the best reply. Winning chances are his.
"""

import chess
import chess.engine
import numpy as np
import polars as pl

from fishy.features.engine import open_stockfish
from fishy.models.correction import win

SHOW = {10: [("g6f6", "g2g3"), ("g6f6", "a4a5"), ("f8f4", None)], 12: [("g2h1", "d3f2"), ("g2h1", "e5e4"), ("c6b4", None)], 7: [("b5a5", "c4d5"), ("b5a5", "e1e8"), ("b5b4", None)],
        50: [("f1e1", "g4f5"), ("f1e1", "d2d4"), ("f1f4", None)], 16: [("f6f5", "e4e5"), ("f6f5", "e4f5"), ("d6e7", None)], 2: [("f6f5", "e3e4"), ("f6f5", "h4h6")]}
d, e = pl.read_parquet("data/analysis/suffer/sample.parquet"), open_stockfish(threads=4, hash_mb=128)
for i, lines in SHOW.items():
    r = d.row(i, named=True)
    assert r["id"] == i
    print(f"\nid {i} {r['fen']} rating {r['elo']} opponent {r['opp_elo']} played {r['played']}\n{chess.Board(r['fen'])}")
    for move, reply in lines:
        b = chess.Board(r["fen"])
        me, text = b.turn, []
        for m in [move, reply]:
            if m:
                text.append(b.san(chess.Move.from_uci(m)))
                b.push_uci(m)
        x = e.analyse(b, chess.engine.Limit(nodes=2_000_000))
        w = float(win(np.array([float(x["score"].pov(me).score(mate_score=1000))]))[0])
        print(f"  {' '.join(text)} | {w:.0f}% | {b.variation_san(x['pv'][:8])}")
e.quit()
