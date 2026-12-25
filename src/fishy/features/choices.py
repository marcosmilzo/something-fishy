"""Engine values of the options a player had, for detectors that model the choice between moves.

One row per decision of one player: the values of the engine's five best moves, the value of the move played, and the clock.
The first eight turns, repeated positions and forced moves are left out here; each detector drops decided positions itself.
"""

from __future__ import annotations

from collections.abc import Iterator

import chess
import chess.engine
import chess.pgn

from fishy.features.engine import open_stockfish

MULTIPV = 5
MATE = 1000  # centipawns given to a forced mate
SKIP_PLIES = 16


def decisions(game: chess.pgn.Game, color: chess.Color) -> Iterator[dict]:
    """The player's decisions worth analysing, without engine values."""
    board, clocks, seen = game.board(), {}, set()
    for ply, node in enumerate(game.mainline()):
        move, key = node.move, board._transposition_key()
        if board.turn == color:
            if ply >= SKIP_PLIES and key not in seen and board.legal_moves.count() > 1:
                yield {"ply": ply, "fen": board.fen(), "played": move.uci(), "n_legal": board.legal_moves.count(),
                       "clock_before": clocks.get(ply - 2), "clock_after": node.clock()}
            clocks[ply] = node.clock()
        seen.add(key)
        board.push(move)


def add_values(rows: list[dict], nodes: int, engine: chess.engine.SimpleEngine | None = None) -> list[dict]:
    """Add ``values`` (centipawns for the mover, in the engine's order), ``best``, ``rank`` (1-5, or 0) and ``played_cp``.

    When the search stops half-way through a depth, a later move can carry a slightly higher value than the first.
    The engine's own first choice stays the best move; the detectors treat the difference as zero.
    """
    own = engine is None
    engine = engine or open_stockfish(threads=1, hash_mb=32)

    def cp(info):
        return max(-MATE, min(MATE, info["score"].relative.score(mate_score=MATE)))

    try:
        for r in rows:
            board, played = chess.Board(r["fen"]), chess.Move.from_uci(r["played"])
            lines = engine.analyse(board, chess.engine.Limit(nodes=nodes), multipv=MULTIPV)
            r["values"], moves = [cp(i) for i in lines], [i["pv"][0] for i in lines]
            r["best"], r["rank"] = moves[0].uci(), moves.index(played) + 1 if played in moves else 0
            if r["rank"]:
                r["played_cp"] = r["values"][r["rank"] - 1]
            else:  # outside the five best: search that move alone, and never rate it above the fifth
                alone = engine.analyse(board, chess.engine.Limit(nodes=nodes // MULTIPV), root_moves=[played])
                r["played_cp"] = min(cp(alone), r["values"][-1])
    finally:
        if own:
            engine.quit()
    return rows
