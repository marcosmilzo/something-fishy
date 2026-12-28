"""Does titled_tuesday_score.py run through from files to report? A dry run on old games, so mistakes show before the long computing. Its numbers mean nothing.

    uv run python scripts/analysis/titled_tuesday_score_dry.py allie FOLDER        # or maia3; FOLDER is a temporary one

Uses the games of the correction's test (2 to 10 per player), cut into the same 12 parts. Prints the report's shape with every digit replaced by #.
"""

import contextlib
import io
import json
import re
import sys
from pathlib import Path

import polars as pl
import titled_tuesday_score as score

folder = Path(sys.argv[2])
folder.mkdir(parents=True, exist_ok=True)
old = score.check.OUT
gs = [g for g in json.loads((old / "correction_games.json").read_text()) if g["group"] < 4]
(folder / "games.json").write_text(json.dumps(gs))
keep = {g["player"] for g in gs}
for what in ("engine", "allie", "maia3"):
    d = pl.read_parquet(old / f"correction_{what}.parquet").filter(pl.col("player").is_in(list(keep)))
    for k in range(score.PARTS):
        d[k * len(d) // score.PARTS : (k + 1) * len(d) // score.PARTS].write_parquet(folder / f"{what}_{k:02d}.parquet")
text = io.StringIO()
with contextlib.redirect_stdout(text):
    score.test(folder, [g[4] for g in score.GROUPS], score.with_layer("titled_tuesday"), "old games, dry run", True)
print(re.sub(r"\d", "#", text.getvalue()))
