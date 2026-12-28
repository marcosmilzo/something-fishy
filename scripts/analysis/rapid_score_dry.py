"""Does the test of rapid_score.py run through from files to report? A dry run on old games, so mistakes show before the long computing. Its numbers mean nothing.

    uv run python scripts/analysis/rapid_score_dry.py allie FOLDER        # or maia3; FOLDER is a temporary one

The TEST half of rapid_check.py has one game per player: five players of a rating group are put together as one invented account. Prints the report's shape, digits as #.
"""

import contextlib
import io
import json
import re
import sys
from pathlib import Path

import polars as pl
import rapid_check
import rapid_score as run

model, folder = sys.argv[1], Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
d = rapid_check.load().filter(pl.col("part") == "test", pl.col("group") < 4)
people = d.select("player", "group").unique().sort("group", "player").with_columns(account=pl.format("{}-{}", "group", pl.int_range(pl.len()).over("group") // 5))
d = d.join(people.select("player", "account"), on="player", maintain_order="left").with_columns(player=pl.col("account"), clock=pl.col("clock_before"), date=pl.col("game"), time=pl.lit(""))
(folder / "games.json").write_text(json.dumps([{"player": p, "group": g} for p, g in d.select("player", "group").unique().rows()]))
for what, columns in (("engine", ["date", "time", "elo", "clock", "played", "moves", "values"]), ("allie", ["allie"]), ("maia3", ["maia3"])):
    x = d.select("game", "player", "ply", *columns)
    for k in range(run.score.PARTS):
        x[k * len(x) // run.score.PARTS : (k + 1) * len(x) // run.score.PARTS].write_parquet(folder / f"{what}_{k:02d}.parquet")
text = io.StringIO()
with contextlib.redirect_stdout(text):
    run.test(folder, model)
print(re.sub(r"\d", "#", text.getvalue()))
