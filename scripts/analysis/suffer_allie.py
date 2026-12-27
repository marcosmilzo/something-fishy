"""How would the opponent reply after each option? Allie's answer, with both clocks, for suffer_full.py.

    sh scripts/locked_run.sh data/analysis/suffer .venv/bin/python scripts/analysis/suffer_allie.py [--threads N] [--try N]

The game up to his move, then the option instead of the move he played, with the clock he really had after his move. Read on the processor.
Checked on the first 40 options: Allie's answer for his own move just before must be the one we already saved for the real game.
--try N: only the first N options, for timing; nothing is saved. Always inside locked_run.sh: it runs the model's own code.
"""

import json
import sys
import time

import chess
import polars as pl
import torch
from allie_predict import MOVE_ID, WEIGHTS, _features, fill, games, header, parse_time_control, reference

number = {k: int(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else None for k in ("--threads", "--try")}
torch.set_num_threads(number["--threads"] or 4)
d = pl.read_parquet("data/analysis/suffer/full_replies.parquet")[: number["--try"]]
known, ref = {(g["game"], str(g["player"])): g for g in games()}, reference.Engine(WEIGHTS, device="cpu").ref
saved = {(a, str(b), c): t for a, b, c, t in pl.read_parquet("data/analysis/allie/chessfraud.parquet").select("game", "player", "ply", "allie").iter_rows()}


def chances(z, moves):
    return z.float().cpu()[[MOVE_ID[m] for m in moves]].softmax(-1).tolist()


start, out, worst = time.time(), [], 0.0
with torch.no_grad():
    for game, player, ply, option, fen in d.select("game", "player", "ply", "option", "fen").iter_rows():
        g = known[game, player]
        base, inc = parse_time_control(g["tc"])
        moves = [*g["moves"][:ply], option]
        clocks = fill([None if c is None else int(c + 0.5) for c in g["clocks"][: ply + 1]], base)
        tokens = header(base, inc, *g["elo"]) + [MOVE_ID[m] for m in moves]
        every = ref.read(tokens, _features(tokens, base, inc, clocks), room=0).every
        if len(out) < 40:
            assert len(every) == len(moves) + 1  # so the last answer is the one after the option
            same = json.loads(saved[game, player, ply])
            worst = max(worst, *(abs(p - q) for p, q in zip(chances(every[-2], same), same.values(), strict=True)))
            assert worst < 0.005, worst
        legal = [x.uci() for x in chess.Board(fen).legal_moves]
        out.append(json.dumps({m: round(p, 6) for m, p in zip(legal, chances(every[-1], legal), strict=True)}))
print(f"{len(out)} options, {(time.time() - start) / len(out):.2f} s each with {torch.get_num_threads()} threads; largest difference from the answers we had {worst:.5f}")
if not number["--try"]:
    d.select("game", "player", "ply", "option").with_columns(allie=pl.Series(out)).write_parquet("data/analysis/suffer/full_allie.parquet")
