"""Does the report of rapid_check.py run through before Allie has read the games? Maia-3's answers stand in for Allie's; digits are printed as #.

    uv run python scripts/analysis/rapid_check_dry.py FOLDER        # a temporary one
"""

import contextlib
import io
import re
import sys
from pathlib import Path

import polars as pl

if __name__ == "__main__":  # the helper processes of the fit read this file too
    import rapid_check as run

    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    d = pl.read_parquet(run.D / "human/online_positions.parquet").select("game", "ply").with_columns(allie=pl.read_parquet(run.D / "human/online_maia3.parquet")["maia3"])
    d = d.join(pl.read_parquet(run.D / "online.parquet").select(run.KEYS), on=["game", "ply"])
    d.write_parquet(folder / "allie.parquet")
    run.OUT, run.SAVE, out = folder, folder, io.StringIO()
    with contextlib.redirect_stdout(out):
        run.report()
    print(re.sub(r"\d", "#", out.getvalue()))
