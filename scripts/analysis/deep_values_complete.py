"""Is a finished deep search complete: every position of the set searched once, with a usable value for each?

    uv run python scripts/analysis/deep_values_complete.py blitz        # or peers, masters, niemann, online, chessfraud, pilot
"""

import sys

import polars as pl

name = sys.argv[1]
D, KEYS = "data/analysis/detectors", ["fen", "played"]
wanted = pl.read_parquet(f"{D}/{name}.parquet").select(KEYS).unique()
got = pl.read_parquet(f"{D}/{name}_values_300000.parquet")
problems = {
    "missing": wanted.join(got, on=KEYS, how="anti").height,
    "not in the set": got.join(wanted, on=KEYS, how="anti").height,
    "searched twice": got.height - got.select(KEYS).unique().height,
    "empty values": got.filter(pl.any_horizontal(pl.all().is_null()) | (pl.col("values").list.len() == 0)).height,
    "moves and values differ in number": got.filter(pl.col("moves").list.len() != pl.col("values").list.len()).height,
    "outside -1000 to 1000": got.filter(pl.col("played_cp").abs() > 1000).height,
    "played move above the best": got.filter(pl.col("played_cp") > pl.col("values").list.max()).height,
}
print(f"{name}: {wanted.height} positions wanted, {got.height} searched")
for what, n in problems.items():
    print(f"  {what}: {n}")
print("COMPLETE" if not any(problems.values()) else "NOT COMPLETE")
