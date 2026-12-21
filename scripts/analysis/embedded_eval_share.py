"""Share of sample games that carry embedded Lichess %eval annotations, and how they differ.

    uv run python scripts/analysis/embedded_eval_share.py
"""

import argparse
from pathlib import Path

import polars as pl


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", type=Path, default=Path("data/raw/sample_2024-01_2000.parquet"))
    args = ap.parse_args()
    df = pl.read_parquet(args.parquet).with_columns(
        ((pl.col("white_elo") + pl.col("black_elo")) / 2).alias("avg_elo"))
    print(f"games: {df.height}, with %eval: {df['has_eval'].sum()} ({df['has_eval'].mean():.1%})")
    print(df.group_by("has_eval").agg(
        pl.len().alias("games"),
        pl.col("avg_elo").mean().round(0),
        pl.col("plies").mean().round(1),
        (pl.col("event") == "Rated Rapid game").mean().round(3).alias("share_rapid"),
    ).sort("has_eval"))


if __name__ == "__main__":
    main()
