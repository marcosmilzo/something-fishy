"""Allie and Maia-3 on the pilot of dated games, saved in parts so that an interrupted run continues where it stopped.

    sh scripts/locked_run.sh data/analysis/dated_pilot .venv/bin/python scripts/analysis/dated_pilot_models.py maia3     # or allie; --parts N for a trial

    ... dated_pilot_models.py maia3 --stronger 400     what would a player 400 points stronger do in the same positions? Writes to maia3_plus400/

Always inside locked_run.sh (docs/security.md). Needs dated_pilot_games.py. Same reading of the models as allie_predict.py and maia3_predict.py.
Writes data/analysis/dated_pilot/MODEL/part_NNN.parquet: Allie 20 games a part (all moves of the player), Maia-3 2,500 positions a part.
"""

import json
import sys
import time
from pathlib import Path

import polars as pl

D, name, start = Path("data/analysis/dated_pilot"), sys.argv[1], time.time()
limit = int(sys.argv[sys.argv.index("--parts") + 1]) if "--parts" in sys.argv else None
stronger = int(sys.argv[sys.argv.index("--stronger") + 1]) if "--stronger" in sys.argv else 0
assert not stronger or name == "maia3"
folder = f"{name}_plus{stronger}" if stronger else name
SIZE = {"allie": 20, "maia3": 2500}[name]
source = pl.read_parquet(D / ("games.parquet" if name == "allie" else "positions.parquet"))
if stronger:
    source = source.with_columns(pl.col("elo") + stronger)

if name == "allie":
    from allie_predict import WEIGHTS, read, reference

    net = reference.Engine(WEIGHTS, device="mps").ref

    def answer(part):
        rows = []
        for g in part.iter_rows(named=True):
            rows += read(net, {**g, "elo": (g["white_elo"], g["black_elo"])})
        return pl.DataFrame(rows)
else:
    from maia3_predict import predict

    def answer(part):
        return part.select("game", "player", "ply", "played").with_columns(pl.Series("maia3", [json.dumps(p) for p in predict(part.to_dicts(), "mps")]))

(D / folder).mkdir(exist_ok=True)
parts = range(0, source.height, SIZE)[:limit]
for k, first in enumerate(parts):
    path = D / folder / f"part_{k:03d}.parquet"
    if path.exists():
        continue
    unfinished = path.with_suffix(".unfinished")
    answer(source[first : first + SIZE]).write_parquet(unfinished)
    unfinished.rename(path)  # a part exists only when it is whole
    print(f"{name}: part {k + 1} of {len(parts)}, {time.time() - start:.0f} s", flush=True)
