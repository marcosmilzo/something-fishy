"""The 80,000 Lichess blitz positions of July 2026 used by Allie's authors, as one table: position, ratings, clocks, thinking time, and the
published answers of Allie and Maia-3.

    uv run python scripts/analysis/july_table.py

The choice of positions follows the authors' published rule (allie, MIT: eval/maia3/positions.py: 20,000 per rating band, seed 20260922), written
again here and checked against the game and move numbers stored with their Allie 2.2S scores. Allie did not train on July 2026; Maia-3's training
ends in July 2025. Writes data/analysis/july/positions.parquet.
"""

import re
from pathlib import Path

import chess
import numpy as np
import polars as pl

SRC, OUT = Path("data/external/allie-2.2-data"), Path("data/analysis/july")
BLITZ, BOS, MOVE = (4, 5, 6, 7), 2348, 378
SECONDS = [0, 15, 30, 45, 60, 90, *range(120, 10801, 60)]


def all_moves() -> list[str]:
    """Every queen or knight move and every promotion, in alphabetical order: the order of the move numbers."""
    out, name = set(), chess.square_name
    for a in chess.SQUARES:
        for b in chess.SquareSet(chess.BB_KNIGHT_ATTACKS[a] | chess.Board(None).attacks_mask(a)) | chess.SquareSet(chess.BB_RANK_ATTACKS[a][0] | chess.BB_FILE_ATTACKS[a][0] | chess.BB_DIAG_ATTACKS[a][0]):
            out.add(name(a) + name(b))
        if chess.square_rank(a) in (1, 6):
            last = 0 if chess.square_rank(a) == 1 else 7
            out |= {name(a) + name(chess.square(f, last)) + p for f in range(max(chess.square_file(a) - 1, 0), min(chess.square_file(a) + 2, 8)) for p in "bnqr"}
    return sorted(out)


MOVES = all_moves()
assert len(MOVES) == 1968
rows, labels = (np.load(SRC / "strat-eval-v1/strat.npz")[k].astype(np.int64) for k in ("rows", "labels"))
feats = np.load(SRC / "strat-eval-v1/feats.npz")["feats"].astype(np.int64)
games, picked = [], []
for tok, lab, ft in zip(rows, labels, feats, strict=True):
    starts = [i for i in np.flatnonzero(tok == BOS) if i + 1 < len(tok) and tok[i + 1] != BOS]
    for s, e in zip(starts, [*starts[1:], len(tok)], strict=True):
        mv = tok[s + 11 : e]
        end = np.flatnonzero((mv == 2346) | (mv == 2347))
        mv = mv[: end[0]] if len(end) else mv
        lb = lab[s + 11 : s + 11 + len(mv)]
        if not np.isin(lb, BLITZ).any():
            continue
        elo = [int(tok[s + a : s + a + 4] @ [1000, 100, 10, 1]) for a in (3, 7)]
        clock = ft[s + 10 : s + 10 + len(mv)]
        picked += [(len(games), int(m), int(lb[m])) for m in np.flatnonzero(np.isin(lb, BLITZ))]
        games.append((mv - MOVE, elo, SECONDS[tok[s + 1] - 192], int(tok[s + 2]) - 10, clock))
sel = np.array(picked)
rng = np.random.default_rng(20260922)
keep = np.sort(np.concatenate([rng.choice(np.flatnonzero(sel[:, 2] == c), 20_000, replace=False) for c in BLITZ]))
sel = sel[keep]
stored = np.load(SRC / "maia3-bench/scores/allie-2.2s.npz")
theirs = np.stack([stored[k] for k in ("game", "ply", "cell")], 1)
theirs[:, 0] -= theirs[:, 0].min() - sel[:, 0].min()  # there, games are numbered over all speeds (july_order_look.py)
assert np.array_equal(theirs, sel), "not the same positions as the authors'"
print("same 80,000 positions as the authors', in the same order")

wanted, out = {}, {}
for i, (g, m, _) in enumerate(sel):
    wanted.setdefault(int(g), {})[int(m)] = i
for g, plies in wanted.items():
    mv, elo, base, inc, clock = games[g]
    board, ucis = chess.Board(), [MOVES[k] for k in mv]
    for m, u in enumerate(ucis):
        if m in plies:
            assert chess.Move.from_uci(u) in board.legal_moves
            think = int(clock[m + 2][2]) if m + 2 < len(mv) else -1  # stored with his next move
            out[plies[m]] = {"game": g, "ply": m, "fen": board.fen(), "history": " ".join(ucis[:m]), "played": u, "elo": elo[m % 2], "opp_elo": elo[1 - m % 2], "base": base, "inc": inc,
                             "clock": int(clock[m][0]), "opp_clock": int(clock[m][1]), "think": think if think >= 0 else None, "n_legal": board.legal_moves.count()}
        board.push_uci(u)
d = pl.DataFrame([out[i] for i in range(len(sel))])
for f in ("allie-2.2", "maia3-23m", "maia3-79m", "original-allie"):
    z, name = np.load(SRC / f"maia3-bench/scores/{f}.npz"), re.sub(r"\W", "_", f)
    if "keep" in z:
        assert np.array_equal(z["keep"], keep), f
    d = d.with_columns(pl.Series(f"{name}_loss", z["ce_legal"] if "ce_legal" in z else z["ce"]), pl.Series(f"{name}_top", z["top1"]))
    print(f"{f}: exact move {d[f'{name}_top'].mean():.1%}, log loss {d[f'{name}_loss'].mean():.3f}")
OUT.mkdir(parents=True, exist_ok=True)
d.write_parquet(OUT / "positions.parquet")
print(len(d), "positions,", d["game"].n_unique(), "games")
