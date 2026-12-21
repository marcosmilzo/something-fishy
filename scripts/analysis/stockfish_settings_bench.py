"""Benchmark Stockfish analysis settings: speed vs quality, and multi-process scaling.

For a sample of positions from real games, compare settings (depth / node limits, MultiPV)
against a deep reference analysis: positions/second per core, top-1 agreement with the
reference, and mean absolute eval difference. Then measure throughput with N parallel
single-threaded engines (the cheapest way to use many cores).

    uv run python scripts/analysis/stockfish_settings_bench.py --positions 150 --procs 1 4 8 10
"""

import argparse
import random
import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from fishy.features.engine import open_stockfish

SETTINGS = {
    "depth12_mpv3": (chess.engine.Limit(depth=12), 3),
    "depth12_mpv1": (chess.engine.Limit(depth=12), 1),
    "depth10_mpv1": (chess.engine.Limit(depth=10), 1),
    "nodes100k_mpv3": (chess.engine.Limit(nodes=100_000), 3),
    "nodes50k_mpv3": (chess.engine.Limit(nodes=50_000), 3),
    "nodes20k_mpv3": (chess.engine.Limit(nodes=20_000), 3),
    "nodes20k_mpv1": (chess.engine.Limit(nodes=20_000), 1),
    "nodes5k_mpv1": (chess.engine.Limit(nodes=5_000), 1),
}
REFERENCE = chess.engine.Limit(depth=20)
MATE = 1000


def sample_positions(pgn: Path, n: int, seed: int) -> list[str]:
    """Random positions after ply 20 (the part relevant for cheat detection)."""
    fens = []
    with open(pgn) as fh:
        while (g := chess.pgn.read_game(fh)) is not None:
            b = g.board()
            for ply, mv in enumerate(g.mainline_moves(), 1):
                b.push(mv)
                if ply > 20 and not b.is_game_over():
                    fens.append(b.fen())
            if len(fens) > n * 30:
                break
    random.Random(seed).shuffle(fens)
    return fens[:n]


def analyse(eng, fen: str, limit, mpv: int):
    eng.configure({"Clear Hash": None})  # each position independently: no warm-hash advantage
    infos = eng.analyse(chess.Board(fen), limit, multipv=mpv)
    best = infos[0]
    return best["pv"][0].uci(), best["score"].white().score(mate_score=MATE)


def worker(args) -> tuple[int, float]:
    fens, limit, mpv = args
    with open_stockfish(threads=1, hash_mb=64) as eng:
        t = time.perf_counter()
        for f in fens:
            analyse(eng, f, limit, mpv)
        return len(fens), time.perf_counter() - t


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pgn", type=Path, default=Path("data/raw/sample_2024-01_2000.pgn"))
    ap.add_argument("--positions", type=int, default=150)
    ap.add_argument("--procs", type=int, nargs="+", default=[1, 4, 8, 10])
    ap.add_argument("--scaling-setting", default="nodes20k_mpv3")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    fens = sample_positions(args.pgn, args.positions, args.seed)
    print(f"{len(fens)} positions (ply > 20), single thread, hash cleared per position\n")

    with open_stockfish(threads=1, hash_mb=64) as eng:
        t = time.perf_counter()
        ref = [analyse(eng, f, REFERENCE, 1) for f in fens]
        ref_rate = len(fens) / (time.perf_counter() - t)
        print(f"{'setting':<16} {'pos/s/core':>10} {'top1=ref':>9} {'|Δeval| cp':>11}")
        print(f"{'REF depth20':<16} {ref_rate:>10.1f} {'—':>9} {'—':>11}")
        for name, (limit, mpv) in SETTINGS.items():
            t = time.perf_counter()
            res = [analyse(eng, f, limit, mpv) for f in fens]
            rate = len(fens) / (time.perf_counter() - t)
            agree = sum(r[0] == x[0] for r, x in zip(res, ref, strict=True)) / len(fens)
            dev = statistics.median(abs(max(-MATE, min(MATE, r[1])) - max(-MATE, min(MATE, x[1])))
                                    for r, x in zip(res, ref, strict=True))
            print(f"{name:<16} {rate:>10.1f} {agree:>9.0%} {dev:>11.0f}")

    limit, mpv = SETTINGS[args.scaling_setting]
    print(f"\nscaling with N single-threaded engines ({args.scaling_setting}):")
    print(f"{'procs':>5} {'pos/s total':>12} {'games/hour (~35 analysed plies)':>32}")
    for p in args.procs:
        chunks = [(fens[i::p], limit, mpv) for i in range(p)]
        t = time.perf_counter()
        with ProcessPoolExecutor(p) as ex:
            done = sum(n for n, _ in ex.map(worker, chunks))
        total = done / (time.perf_counter() - t)
        print(f"{p:>5} {total:>12.1f} {total * 3600 / 35:>32,.0f}")
    print("\nmedian |Δeval| is in centipawns vs the depth-20 reference; top1=ref is best-move agreement")


if __name__ == "__main__":
    main()
