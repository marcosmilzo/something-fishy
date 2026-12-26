"""Does the 300,000-node search bring us closer to Regan's and Chess.com's published numbers for Niemann's events than the quick one?

    uv run python scripts/analysis/niemann_deep_compare.py | tee data/analysis/detectors/niemann_deep_compare.txt

Needs detectors_test.py niemann, run with and without --deep. Same events for both searches; 95% ranges from drawing the events again
4,000 times, both searches on the same draw, so the range of the gain is paired.
"""

import numpy as np
import polars as pl

D = "data/analysis/detectors/niemann_events_"
quick, deep = (pl.read_parquet(f"{D}{x}.parquet") for x in ("quick", "deep"))
both = quick.join(deep, on=["event", "date"], suffix="_deep")
assert len(both) == len(quick) == len(deep)
rng = np.random.default_rng(0)


def r(m, a, b):
    return np.corrcoef(m[:, a], m[:, b])[0, 1]


print("| Ours | Theirs | Events | Quick | Deep | Gain (95%) |\n|---|---|---:|---:|---:|---:|")
for ours, theirs in (("mm", "his_match"), ("mm", "t1"), ("index", "his_roi"), ("index", "overperformance"), ("db", "his_roi"), ("db", "overperformance")):
    m = both.select(ours, f"{ours}_deep", theirs).drop_nulls().to_numpy()
    gain = [r(m[i], 1, 2) - r(m[i], 0, 2) for i in rng.integers(0, len(m), (4000, len(m)))]
    print(f"| {ours} | {theirs} | {len(m)} | {r(m, 0, 2):.2f} | {r(m, 1, 2):.2f} | {r(m, 1, 2) - r(m, 0, 2):+.2f} ({np.percentile(gain, 2.5):+.2f} to {np.percentile(gain, 97.5):+.2f}) |")
