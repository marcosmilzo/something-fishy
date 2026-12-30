"""Which real positions show what a critical moment is? For the bonus track of the documentary (docs/post/documentary.md).

    uv run python scripts/analysis/documentary_critical.py      # writes data/analysis/documentary_critical.json, prints the candidates

Only the 32 open ChessFraud players, rated 2000 or more in that game. Whether somebody had help is not read. Three kinds, the first of each is used:
  obvious: one move is far better, and nearly everybody finds it (nothing at stake, because nobody goes wrong). No capture and no way out of a check:
           taking a queen was too simple an example (the owner, 2026-12-30)
  defend:  he is not better; one move holds, and the move most people would play loses a lot
  punish:  one hidden move wins, and the move most people would play lets it go
Chance of a move: mean of Allie and Maia-3 at the player's rating. Winning chance: Stockfish, 300,000 positions. The usual move must be among the engine's five moves,
so that its value is known. The positions are PICKED because they are clear: examples, not a result. Quiet best moves (no capture, no check) are preferred for the last two.
"""

import json
import math
from pathlib import Path

import chess
import polars as pl

from fishy.models import verdict as v

OPEN, OUT = Path("data/analysis/final_test/open"), Path("data/analysis/documentary_critical.json")
PIN = "4k2r/pp1b1ppp/4p3/3pP3/5PP1/P2R4/4K2P/7R b k - 0 19"  # chosen by hand from the list: the bishop pins the rook to the king, an idea most players know


def win(cp: float) -> float:
    return 100 / (1 + math.exp(-0.00368208 * cp))


def main() -> None:
    d = pl.read_parquet(OPEN / "engine.parquet")
    for m in v.MODELS:
        d = d.join(pl.read_parquet(OPEN / f"{m}.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    found = {"obvious": [], "defend": [], "punish": []}
    for r in d.filter(pl.col("elo") >= 2000, pl.col("values").list.first().abs() <= 400).iter_rows(named=True):
        a, b = json.loads(r["allie"]), json.loads(r["maia3"])
        chance = {m: 50 * (a.get(m, 0) + b.get(m, 0)) for m in set(a) | set(b)}
        value = {m: win(x) for m, x in zip(r["moves"], r["values"], strict=False)}
        best, usual, board = r["moves"][0], max(chance, key=chance.get), chess.Board(r["fen"])
        if usual not in value or len(value) < 3:
            continue
        others = sorted(value.values())[-2]
        move = chess.Move.from_uci(best)
        item = {"fen": r["fen"], "rating": int(r["elo"]), "best": best, "best_san": board.san(move), "find": round(chance[best], 1), "win": round(value[best]), "usual": usual,
                "usual_san": board.san(chess.Move.from_uci(usual)), "play": round(chance[usual], 1), "then": round(value[usual])}
        quiet = not board.is_capture(move) and not board.gives_check(move)
        gap, only = value[best] - value[usual], value[best] - others
        if best == usual and chance[best] >= 90 and only >= 25 and quiet and not board.is_check() and board.legal_moves.count() >= 20 and 35 <= value[best] <= 80:
            found["obvious"].append((only, item))
        elif best != usual and value[best] <= 55 and chance[best] <= 12 and chance[usual] >= 40 and gap >= 18 and only >= 12:
            found["defend"].append((gap + 15 * quiet, item))
        elif best != usual and value[best] >= 60 and chance[best] <= 15 and chance[usual] >= 25 and gap >= 12 and only >= 8:  # clear chances to punish are rarer
            found["punish"].append((gap + 15 * quiet, item))
    for kind, some in found.items():
        some.sort(key=lambda x: -x[0])
        print(f"\n{kind}: {len(some)} found")
        for _, item in some[: 12 if kind == "obvious" else 3]:
            print(item)
    pin = next(x for x in found["obvious"] if x[1]["fen"] == PIN)
    OUT.write_text(json.dumps({k: (pin if k == "obvious" else some[0])[1] for k, some in found.items()}))


if __name__ == "__main__":
    main()
