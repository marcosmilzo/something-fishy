"""Allie 2.2 on ChessFraud's open players: its chance for every legal move, expected thinking time and win / draw / loss.

    python3 ~/.claude/hooks/download_guard.py check models/allie                                                  # before any use
    sh scripts/locked_run.sh --test
    sh scripts/locked_run.sh data/analysis/allie .venv/bin/python scripts/analysis/allie_predict.py --check       # same as the authors' own answers?
    sh scripts/locked_run.sh data/analysis/allie .venv/bin/python scripts/analysis/allie_predict.py [--games N] [--cpu]

Always inside locked_run.sh. Uses only the authors' lichess/ code in plain PyTorch, no search. A game is read once: the model cannot see later moves,
so one reading gives the answer at every move. The clocks are both players'. ChessFraud stores each side's clock in that side's own rows, so for some
opponents that means rows of locked players: only their clock is read, which the open player saw during the game.
Trained by its authors on Lichess, May 2017 to August 2026 without July 2026. ChessFraud was not played on Lichess.
Writes data/analysis/allie/chessfraud.parquet, one row per move of the player.
"""

import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import chess
import polars as pl
import torch

sys.path.insert(0, "models/allie/code/src")
from allie.lichess import reference
from allie.lichess.api import Allie, _features, parse_time_control
from allie.lichess.behaviour import CENTRES
from allie.lichess.tokens import HEADER, MOVE_ID, fill, header

OUT, WEIGHTS = Path("data/analysis/allie"), "models/allie/model.safetensors"
torch.set_num_threads(2)


def games():
    full = pl.read_parquet("data/external/chessfraud/full.parquet")
    clock = {(g[:-2], h): c for g, h, c in full.select("game_id", "half_move", "clock_remaining_time").iter_rows()}
    mine = full.filter(pl.col("player_id").is_in(json.loads(Path("configs/chessfraud_split.json").read_text())["open"])).sort("game_id", "half_move")
    for (g,), d in mine.group_by("game_id", maintain_order=True):
        r, board, moves = d.to_dicts(), chess.Board(), []
        for x in r:
            if board.fen() != x["position_before"]:  # the opponent's move in between
                found = [m for m in board.legal_moves if (board.push(m), board.fen() == x["position_before"], board.pop())[1]]
                assert len(found) == 1, (g, x["half_move"])
                moves.append(found[0].uci())
                board.push(found[0])
            moves.append(x["move_player"])
            board.push_uci(x["move_player"])
        white = r[0]["player_color"] == "white"
        elo = (r[0]["player_elo"], r[0]["opponent_elo"])
        yield dict(game=g, player=r[0]["player_id"], moves=moves, clocks=[clock.get((g[:-2], i + 1)) for i in range(len(moves))], tc=r[0]["time_control"],
                   elo=elo if white else elo[::-1], side=0 if white else 1)


@torch.no_grad()
def read(ref, g):
    base, inc = parse_time_control(g["tc"])
    clocks = fill([None if c is None else int(c + 0.5) for c in g["clocks"]], base)
    tokens = header(base, inc, *g["elo"]) + [MOVE_ID[m] for m in g["moves"]]
    z = ref.read(tokens, _features(tokens, base, inc, clocks), room=0).every.float().cpu()
    board, out = chess.Board(), []
    for ply, m in enumerate(g["moves"]):
        if ply % 2 == g["side"]:
            legal = [x.uci() for x in board.legal_moves]
            p = z[ply][[MOVE_ID[x] for x in legal]].softmax(-1).tolist()
            seconds = z[ply][reference.TIME].softmax(-1).numpy()
            out.append(dict(game=g["game"], player=g["player"], ply=ply, played=m, allie=json.dumps({a: round(b, 6) for a, b in zip(legal, p, strict=True)}),
                            think_expected=float(seconds @ CENTRES), think_bins=seconds.tolist(), wdl=z[ply][reference.WDL].softmax(-1).tolist(), opponent_clock_known=ply == 0 or g["clocks"][ply - 1] is not None))
        board.push_uci(m)
    return out


if __name__ == "__main__":
    start, all_games = time.time(), list(games())
    known = sum(c is not None for g in all_games for c in g["clocks"]) / sum(len(g["moves"]) for g in all_games)
    print(f"{len(all_games)} player-games, clock known for {known:.1%} of all moves")
    net = reference.Engine(WEIGHTS, device="cpu" if "--cpu" in sys.argv else "mps")
    print(f"model loaded, {time.time() - start:.0f} s")
    if "--check" in sys.argv:
        g, worst = all_games[5], 0.0
        ours, authors = read(net.ref, g), Allie(SimpleNamespace(net=net))
        for r in ours[4:24:4]:
            k = r["ply"]
            a = authors.analyze(g["moves"][:k], *g["elo"], g["tc"], g["clocks"][:k])
            worst = max(worst, *(abs(a["moves"][m] - p) for m, p in json.loads(r["allie"]).items()), abs(a["think_time"] - r["think_expected"]) / 100)
        print(f"largest difference from the authors' own answers: {worst:.6f}, {time.time() - start:.0f} s")
        assert worst < 0.005
        raise SystemExit
    n = int(sys.argv[sys.argv.index("--games") + 1]) if "--games" in sys.argv else None
    start, rows = time.time(), []
    for g in all_games[:n]:
        rows += read(net.ref, g)
    d = pl.DataFrame(rows)
    d.write_parquet(OUT / ("chessfraud.parquet" if n is None else f"trial_{'cpu' if '--cpu' in sys.argv else 'mps'}.parquet"))
    top = sum(max(p := json.loads(a), key=p.get) == m for a, m in d.select("allie", "played").iter_rows()) / len(d)
    both = [OUT / f"trial_{x}.parquet" for x in ("cpu", "mps")]
    if n and all(b.exists() for b in both):
        a, b = (pl.read_parquet(x) for x in both)
        gap = [abs(json.loads(x)[k] - v) for x, y in zip(a["allie"], b["allie"], strict=True) for k, v in json.loads(y).items()]
        print(f"processor against graphics chip: largest difference {max(gap):.5f}")
    print(f"{d['game'].n_unique()} games, {len(d)} moves, exact move {top:.1%}, {time.time() - start:.0f} s")
