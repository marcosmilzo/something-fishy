"""Reads the Lichess test games of Allie's authors, and draws our own sample to compare Maia-3 and Allie, both run here.

    uv run python scripts/analysis/lichess_test_games.py july         # 40 games of July whose published answers we can compare with ours
    uv run python scripts/analysis/lichess_test_games.py september    # the real test: blitz and rapid, 60 games for each rating band

September 2026 is after the training of both models (Maia-3: July 2025, Allie: August 2026) and no answers of it are published.
Whole games are drawn at random (fixed seed) and every scored move in them counts. Writes data/analysis/lichess_test/NAME.parquet (positions, for
Maia-3) and NAME_games.json (whole games as Allie reads them).
"""

import json
import sys
from pathlib import Path

import chess
import numpy as np
import polars as pl

SRC, OUT = Path("data/external/allie-2.2-data"), Path("data/analysis/lichess_test")
BOS, MOVE, SEED, GAMES_PER_BAND = 2348, 378, 20261226, 60
SECONDS = [0, 15, 30, 45, 60, 90, *range(120, 10801, 60)]
CELLS = {4 * i + k: f"{speed} {band}" for i, speed in enumerate(("bullet", "blitz", "rapid", "classical")) for k, band in enumerate(("under 1400", "1400 to 2000", "2000 to 2400", "2400 and up"))}


def all_moves() -> list[str]:
    """Every queen or knight move and every promotion, in alphabetical order: the order of the move numbers."""
    out, name = set(), chess.square_name
    for a in chess.SQUARES:
        lines = chess.BB_RANK_ATTACKS[a][0] | chess.BB_FILE_ATTACKS[a][0] | chess.BB_DIAG_ATTACKS[a][0]
        out |= {name(a) + name(b) for b in chess.SquareSet(chess.BB_KNIGHT_ATTACKS[a] | lines)}
        if chess.square_rank(a) in (1, 6):
            last = 0 if chess.square_rank(a) == 1 else 7
            out |= {name(a) + name(chess.square(f, last)) + p for f in range(max(chess.square_file(a) - 1, 0), min(chess.square_file(a) + 2, 8)) for p in "bnqr"}
    return sorted(out)


MOVES = all_moves()
assert len(MOVES) == 1968


def read_games(folder: Path) -> list[dict]:
    """Moves, ratings, time control, band of every scored move (-1 or other numbers: not scored) and clocks, with the raw rows for Allie."""
    z = np.load(folder / "strat.npz")
    rows, labels, feats = z["rows"].astype(np.int64), z["labels"].astype(np.int64), np.load(folder / "feats.npz")["feats"].astype(np.int64)
    games = []
    for tok, lab, ft in zip(rows, labels, feats, strict=True):
        starts = [i for i in np.flatnonzero(tok == BOS) if i + 1 < len(tok) and tok[i + 1] != BOS]
        for s, e in zip(starts, [*starts[1:], len(tok)], strict=True):
            mv = tok[s + 11 : e]
            end = np.flatnonzero((mv == 2346) | (mv == 2347))
            n = int(end[0]) if len(end) else len(mv)
            games.append({"moves": [MOVES[k] for k in mv[:n] - MOVE], "elo": [int(tok[s + a : s + a + 4] @ [1000, 100, 10, 1]) for a in (3, 7)], "base": SECONDS[tok[s + 1] - 192], "inc": int(tok[s + 2]) - 10,
                          "labels": lab[s + 11 : s + 11 + n], "clock": ft[s + 10 : s + 10 + n], "tokens": tok[s : s + 11 + n], "feats": ft[s : s + 11 + n]})
    return games


def positions(g: dict, plies) -> list[dict]:
    board, out = chess.Board(), []
    for m, u in enumerate(g["moves"]):
        if m in plies:
            assert chess.Move.from_uci(u) in board.legal_moves
            think = int(g["clock"][m + 2][2]) if m + 2 < len(g["moves"]) else -1  # stored with his next move
            out.append({"ply": m, "fen": board.fen(), "history": " ".join(g["moves"][:m]), "played": u, "elo": g["elo"][m % 2], "opp_elo": g["elo"][1 - m % 2], "base": g["base"], "inc": g["inc"],
                        "clock": int(g["clock"][m][0]), "opp_clock": int(g["clock"][m][1]), "think": think if think >= 0 else None, "n_legal": board.legal_moves.count()})
        board.push_uci(u)
    return out


if __name__ == "__main__":
    name, rng = sys.argv[1], np.random.default_rng(SEED)
    OUT.mkdir(parents=True, exist_ok=True)
    if name == "july":
        games = [g for g in read_games(SRC / "strat-eval-v1") if np.isin(g["labels"], (4, 5, 6, 7)).any()]
        d = pl.read_parquet("data/analysis/july/positions.parquet")
        chosen = sorted(rng.choice(d["game"].unique().sort().to_numpy(), 40, replace=False).tolist())
        d = d.filter(pl.col("game").is_in(chosen))
    else:
        games, chosen = read_games(SRC / "strat-eval-v2"), []
        for c in range(4, 12):
            free = [i for i, g in enumerate(games) if (g["labels"] == c).any() and i not in chosen]
            chosen += rng.choice(free, GAMES_PER_BAND, replace=False).tolist()
        chosen, rows = sorted(chosen), []
        for i in chosen:
            g = games[i]
            plies = set(np.flatnonzero(np.isin(g["labels"], range(4, 12))).tolist())
            rows += [{"game": i, "cell": CELLS[int(g["labels"][r["ply"]])], **r} for r in positions(g, plies)]
        d = pl.DataFrame(rows)
        print(d.group_by("cell").agg(pl.len().alias("positions"), pl.col("game").n_unique().alias("games")).sort("cell"))
    d.write_parquet(OUT / f"{name}.parquet")
    (OUT / f"{name}_games.json").write_text(json.dumps([{"game": i, "moves": games[i]["moves"], "tokens": games[i]["tokens"].tolist(), "feats": games[i]["feats"].tolist()} for i in chosen]))
    print(len(chosen), "games,", len(d), "positions")
