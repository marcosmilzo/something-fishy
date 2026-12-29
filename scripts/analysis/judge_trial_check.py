"""Are the trial run's model chances, computed locked in with Metal's warnings, the same as those saved for the honest set?

    uv run python scripts/analysis/judge_trial_check.py

Compares, on the positions both have, the chance each model gave to each move. No names printed.
"""

import json
from pathlib import Path

import polars as pl

folder = next(Path("data/analysis/judge").glob("lichess_*"))
name = folder.name.removeprefix("lichess_")
for model in ("allie", "maia3"):
    new = pl.read_parquet(folder / f"{model}.parquet")
    files = [f for f in Path(f"data/analysis/honest_set/{model}").glob("*.parquet") if f.stem.split("_", 1)[1].lower() == name]
    both = new.join(pl.concat([pl.read_parquet(f, columns=["game", "ply", model]) for f in files]), on=["game", "ply"], how="inner")
    gap = [max(abs(x[m] - y[m]) for m in x) for x, y in ((json.loads(a), json.loads(b)) for a, b in zip(both[model], both[f"{model}_right"], strict=True))]
    print(f"{model}: {len(both)} positions in both, largest difference in a chance {max(gap):.5f}" if gap else f"{model}: no positions in common")
