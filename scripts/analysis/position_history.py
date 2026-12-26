"""The moves that led to every decision, which the human models need, for our two sets.

    uv run python scripts/analysis/position_history.py chessfraud        # and: online
    uv run python scripts/analysis/maia3_predict.py data/analysis/detectors/human/chessfraud_positions.parquet data/analysis/detectors/human/chessfraud_maia3.parquet

chessfraud: only the open players' own rows are used; the opponent's move is the one legal move that links two of their positions.
online: from the PGN of November 2025, after Maia-3's training period. Every history is replayed and must reach the stored position.
Rows and order are those of data/analysis/detectors/<set>.parquet (online: without computers).
"""

import argparse
import json

import chess
import chess.pgn
import polars as pl

D = "data/analysis/detectors"


def linking_move(before: chess.Board, after_fen: str) -> str:
    """The legal move that turns one position into the other (pieces, side to move, castling)."""
    want = after_fen.split()[:3]
    for m in before.legal_moves:
        before.push(m)
        same = before.fen().split()[:3] == want
        before.pop()
        if same:
            return m.uci()
    raise ValueError(f"no legal move from {before.fen()} to {after_fen}")


def chessfraud() -> dict[str, list[str]]:
    split = json.load(open("configs/chessfraud_split.json"))  # noqa: SIM115
    raw = pl.read_parquet("data/external/chessfraud/full.parquet").filter(pl.col("player_id").is_in(split["open"])).sort("game_id", "half_move")
    out = {}
    for (game,), g in raw.group_by(["game_id"], maintain_order=True):
        board, line = chess.Board(), []
        for before, move in g.select("position_before", "move_player").iter_rows():
            if board.fen().split()[:3] != before.split()[:3]:
                line.append(linking_move(board, before))
                board.push_uci(line[-1])
            line.append(move)
            board.push_uci(move)
        out[game] = line
    return out


def online() -> dict[str, list[str]]:
    out = {}
    with open("data/raw/sample_2025-11_20000_rapid.pgn") as f:
        while (g := chess.pgn.read_game(f)) is not None:
            out[g.headers["Site"]] = [m.uci() for m in g.mainline_moves()]
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("set", choices=("chessfraud", "online"))
    name = ap.parse_args().set
    if name == "online":
        from detectors_test import load

        d, lines = load("online"), online()
    else:
        d, lines = pl.read_parquet(f"{D}/chessfraud.parquet"), chessfraud()
    rows, bad = [], 0
    for r in d.select("game", "ply", "fen", "played", "elo", "opp_elo").iter_rows(named=True):
        h, b = lines[r["game"]][: r["ply"]], chess.Board()
        for m in h:
            b.push_uci(m)
        assert b.fen().split()[:3] == r["fen"].split()[:3], (r, b.fen())
        bad += b.fen() != r["fen"]
        rows.append({**r, "stored_fen": r["fen"], "fen": b.fen(), "history": " ".join(h)})
    pl.DataFrame(rows).write_parquet(f"{D}/human/{name}_positions.parquet")
    print(f"{name}: {len(rows)} positions, {len(lines)} games replayed; counters or en passant written differently in {bad}")
