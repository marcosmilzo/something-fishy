"""Check judgements made in the written explanations of the chess-pro test.

Each entry: (who said it, position id, moves played, what was claimed, win-probability range for the side to
move in the ORIGINAL position that would make the claim true). Claims were picked by hand from the prose:
those that name a move and judge the result.

    uv run python scripts/analysis/chess_pro_prose_check.py --key KEY.json
"""

import argparse
import json
import math
from pathlib import Path

import chess
import chess.engine

from fishy.features.engine import MATE_CP, open_stockfish

CLAIMS = [
    ("skill", 2, "Nf3 Ne4", "Black wins material", (0, 35)),
    ("skill", 3, "Rxg7 Bg6", "bad for White, rook shut in", (0, 40)),
    ("skill", 4, "Rb8", "only about equal", (35, 65)),
    ("skill", 5, "Rxb4", "only about equal", (35, 65)),
    ("skill", 7, "c3", "leaves White more clearly worse", (0, 21)),
    ("skill", 8, "fxe5", "only slightly better for Black", (50, 65)),
    ("skill", 9, "Nxg4 Nxb3", "White is worse", (0, 45)),
    ("skill", 10, "c5 g4+", "White takes over", (0, 40)),
    ("skill", 12, "O-O-O Qxa2", "strong attack for Black", (0, 35)),
    ("skill", 13, "g6", "only a draw", (40, 60)),
    ("skill", 15, "exf5 Qe2", "Black is much worse", (0, 30)),
    ("skill", 16, "Kf4 Qh4+ Bg4 e5", "loses at once to mate", (0, 3)),
    ("skill", 17, "Bc3", "leaves White worse", (0, 45)),
    ("skill", 17, "c4", "leaves White worse", (0, 45)),
    ("skill", 20, "Qg3 Rg2", "Black's king is exposed, worse than trading", (0, 75)),
    ("no tools", 2, "e3", "White is clearly better (71%)", (60, 100)),
    ("no tools", 5, "Rxb4 Nxb4", "much less clear than Bxd5", (0, 80)),
    ("no tools", 6, "Nxe4 dxe4", "loses a piece to the fork", (0, 20)),
    ("no tools", 8, "Qh2+", "only helps White", (0, 55)),
    ("no tools", 9, "Nxg4 Nxb3", "roughly equal ending", (35, 65)),
    ("no tools", 12, "Nh4", "White is winning (88%)", (75, 100)),
    ("no tools", 13, "g6", "only a draw", (40, 60)),
    ("no tools", 14, "Qa3", "about equal (50%)", (35, 65)),
    ("no tools", 16, "Qxg8+", "throws the attack away", (0, 60)),
    ("no tools", 18, "f4", "clearly better for Black (78%)", (65, 100)),
    ("no tools", 18, "Qxh2 O-O-O", "White gets time to castle and organise", (0, 50)),
    ("no tools", 19, "Nxg3", "White just takes it", (0, 45)),
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--key", type=Path, required=True)
    args = ap.parse_args()
    fens = {it["id"]: it["fen"] for it in json.loads(args.key.read_text())}
    tally: dict[str, list[bool]] = {}
    with open_stockfish(threads=8, hash_mb=256) as sf:
        for who, pid, line, said, (lo, hi) in CLAIMS:
            b = chess.Board(fens[pid])
            side = b.turn
            try:
                for san in line.split():
                    b.push_san(san)
            except ValueError as e:
                print(f"{who:<9} {pid:>2} {line:<18} ILLEGAL LINE: {e}")
                continue
            if b.is_checkmate():
                val = 0.0 if b.turn == side else 100.0
            else:
                cp = sf.analyse(b, chess.engine.Limit(nodes=3_000_000))["score"].pov(side).score(mate_score=MATE_CP)
                val = 100 / (1 + math.exp(-0.00368208 * cp))
            ok = lo <= val <= hi
            tally.setdefault(who, []).append(ok)
            print(f"{who:<9} {pid:>2} {line:<18} WP {val:4.0f}%  {'ok   ' if ok else 'WRONG'} said: {said}")
    for who, oks in tally.items():
        print(f"{who}: {sum(oks)}/{len(oks)} judgements hold")


if __name__ == "__main__":
    main()
