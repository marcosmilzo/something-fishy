"""Per-move engine features with Stockfish (centipawn loss, best-move and top-k match)."""

from __future__ import annotations

import shutil
from dataclasses import dataclass

import chess
import chess.engine
import chess.pgn

MATE_CP = 1000  # cap mate scores when computing centipawn loss


@dataclass
class MoveFeatures:
    ply: int
    color: str  # "white" / "black"
    move: str  # UCI
    best_move: str
    eval_before_cp: int  # from the mover's point of view
    cp_loss: int
    top1_match: bool
    topk_rank: int | None  # 1-based rank of played move among multipv lines, None if outside
    n_legal: int


def open_stockfish(path: str | None = None, threads: int = 1, hash_mb: int = 128) -> chess.engine.SimpleEngine:
    exe = path or shutil.which("stockfish")
    if exe is None:
        raise FileNotFoundError("stockfish not on PATH (brew install stockfish)")
    eng = chess.engine.SimpleEngine.popen_uci(exe, timeout=60)  # 10 s, the default, was once too short on a busy Mac and stopped a long run
    eng.configure({"Threads": threads, "Hash": hash_mb})
    return eng


def _cp(score: chess.engine.PovScore, color: chess.Color) -> int:
    return score.pov(color).score(mate_score=MATE_CP)


def analyse_game(
    game: chess.pgn.Game,
    engine: chess.engine.SimpleEngine,
    depth: int = 12,
    multipv: int = 3,
    skip_opening_plies: int = 0,
) -> list[MoveFeatures]:
    """Analyse every move of ``game``. Depth is low by default to keep local runs cheap."""
    out: list[MoveFeatures] = []
    board = game.board()
    limit = chess.engine.Limit(depth=depth)
    for ply, node in enumerate(game.mainline(), start=1):
        move = node.move
        mover = board.turn
        if ply > skip_opening_plies:
            infos = engine.analyse(board, limit, multipv=multipv)
            ranked = [i["pv"][0] for i in infos if i.get("pv")]
            best_cp = _cp(infos[0]["score"], mover)
            if move in ranked:
                played_cp = _cp(infos[ranked.index(move)]["score"], mover)
            else:
                board.push(move)
                after = engine.analyse(board, limit)
                board.pop()
                played_cp = _cp(after["score"], mover)
            out.append(MoveFeatures(
                ply=ply,
                color="white" if mover == chess.WHITE else "black",
                move=move.uci(),
                best_move=ranked[0].uci(),
                eval_before_cp=best_cp,
                cp_loss=max(0, best_cp - played_cp),
                top1_match=move == ranked[0],
                topk_rank=ranked.index(move) + 1 if move in ranked else None,
                n_legal=board.legal_moves.count(),
            ))
        board.push(move)
    return out
