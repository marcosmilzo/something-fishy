"""Benchmark Stockfish feature extraction speed on sample games.

    uv run python scripts/analysis/stockfish_speed.py --games 5 --depth 12
"""

import argparse
import os
import time
from pathlib import Path

import chess.pgn

from fishy.features.engine import analyse_game, open_stockfish


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pgn", type=Path, default=Path("data/raw/sample_2024-01_2000.pgn"))
    ap.add_argument("--games", type=int, default=5)
    ap.add_argument("--depth", type=int, default=12)
    ap.add_argument("--multipv", type=int, default=3)
    args = ap.parse_args()

    with open(args.pgn) as fh:
        games = [chess.pgn.read_game(fh) for _ in range(args.games)]
    cores = os.cpu_count() or 1
    with open_stockfish(threads=1) as eng:
        t = time.time()
        n = sum(len(analyse_game(g, eng, depth=args.depth, multipv=args.multipv)) for g in games)
        dt = time.time() - t
    print(f"{n} moves in {dt:.1f}s -> {n / dt:.1f} moves/s/thread; "
          f"~{len(games) / dt * 3600 * cores:.0f} games/hour on {cores} cores")


if __name__ == "__main__":
    main()
