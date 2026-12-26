"""Which columns do the ChessFraud tables and the Maia-3 predictions have, and do their rows line up?

    uv run python scripts/analysis/schemas_look.py
"""

import polars as pl

for f in ("detectors/chessfraud", "detectors/human/chessfraud_positions", "detectors/human/chessfraud_maia3"):
    d = pl.read_parquet(f"data/analysis/{f}.parquet")
    print(f, len(d), d.schema, "\n")
print(pl.read_parquet("data/tables/chessfraud_moves.parquet").schema)
