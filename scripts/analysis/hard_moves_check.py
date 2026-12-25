"""Independent check of docs/hard-moves-by-clock.md, sharing no analysis code with hard_moves_by_clock.py.

1. Are the "only moves" real? Search 150 hard and 150 easier ones again with 1,000,000 nodes instead of 60,000.
2. Recompute how far each model underestimates people, overall and for 2000+ players.
3. Clock effect by simple matching instead of regression: compare players under 60 s with players over 3 minutes
   inside cells of equal model probability and rating, then average.

    uv run python scripts/analysis/hard_moves_check.py            # about 3.5 minutes, nearly all deep search; needs run_hard_moves.sh first
"""

import json
import math
from concurrent.futures import ProcessPoolExecutor

import chess
import chess.engine
import numpy as np
import polars as pl

D = "data/analysis/hard_moves"


def deep(rows):
    out = []
    with chess.engine.SimpleEngine.popen_uci("stockfish") as sf:
        sf.configure({"Threads": 1, "Hash": 64})
        for fen, best in rows:
            a = sf.analyse(chess.Board(fen), chess.engine.Limit(nodes=1_000_000), multipv=2)
            wp = [100 / (1 + math.exp(-0.00368208 * i["score"].relative.score(mate_score=10_000))) for i in a]
            out.append((a[0]["pv"][0].uci() == best, wp[0] - wp[1]))
    return out


def load(speed):
    df = pl.read_parquet(f"{D}/{speed}/only.parquet")
    for m in ("maia1", "maia2", "otter"):
        probs = pl.read_parquet(f"{D}/{speed}/{m}.parquet")[m]
        df = df.with_columns(pl.Series(m, [json.loads(p)[b] for p, b in zip(probs, df["best"], strict=True)]))
    return df.with_columns(ease=(pl.col("maia1") + pl.col("maia2")) / 2)


if __name__ == "__main__":
    rng = np.random.default_rng(1)
    for speed in ("rapid", "blitz"):
        df = load(speed)
        print(f"\n## {speed}: {len(df)} only moves, {(df['ease'] < 0.3).sum()} hard")
        for name, d in (("all", df), ("2000+", df.filter(pl.col("elo") >= 2000))):
            print(f"  {name:<6} n={len(d):<6} found minus expected: " + ", ".join(
                f"{m} {100 * np.average(d['found'].cast(float) - d[m], weights=d['weight']):+.1f}" for m in ("maia1", "maia2", "otter")))
        for name, keep in (("hard", pl.col("ease") < 0.3), ("easier", pl.col("ease") >= 0.3)):
            d = df.filter(keep & ((pl.col("before") < 60) | (pl.col("before") >= 180)))
            cell = (np.floor(d["ease"].to_numpy() * 20) * 100 + np.digitize(d["elo"].to_numpy(), [1200, 1500, 1800, 2000])).astype(int)
            short, found = (d["before"] < 60).to_numpy(), d["found"].to_numpy().astype(float)
            _, game = np.unique(d["game"].to_numpy(), return_inverse=True)

            def effect(w, cell=cell, short=short, found=found):
                n = cell.max() + 1
                a, b = np.bincount(cell[short], w[short], n), np.bincount(cell[~short], w[~short], n)
                fa, fb = np.bincount(cell[short], (w * found)[short], n), np.bincount(cell[~short], (w * found)[~short], n)
                ok = (a > 0) & (b > 0)
                return 100 * np.average(fa[ok] / a[ok] - fb[ok] / b[ok], weights=a[ok])

            sims = [effect(np.bincount(rng.integers(0, game.max() + 1, game.max() + 1), minlength=game.max() + 1)[game].astype(float))
                    for _ in range(1000)]
            print(f"  {name:<6} under 60 s ({short.sum()}) minus over 3 min ({(~short).sum()}), matched: {effect(np.ones(len(d))):+.1f} points "
                  f"(95% {np.percentile(sims, 2.5):+.1f} to {np.percentile(sims, 97.5):+.1f})")
    df = load("rapid")
    for name, keep in (("hard", pl.col("ease") < 0.3), ("easier", pl.col("ease") >= 0.3)):
        rows = list(df.filter(keep).sample(150, seed=1).select("fen", "best").iter_rows())
        with ProcessPoolExecutor(8) as ex:
            res = [x for part in ex.map(deep, [rows[k::8] for k in range(8)]) for x in part]
        same, gap = np.array([r[0] for r in res]), np.array([r[1] for r in res])
        print(f"\nDeep search, {name}: same best move {same.mean():.0%}; still 10+ points ahead {(same & (gap >= 10)).mean():.0%}; 5+ points {(same & (gap >= 5)).mean():.0%}")
