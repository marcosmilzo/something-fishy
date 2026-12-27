"""Which positions did the runs of shown_level_models.py leave out? Reads them, so that every set is complete.

    sh scripts/locked_run.sh data/analysis/shown_level .venv/bin/python scripts/analysis/shown_level_fill.py maia3 SET RAISE

Why: the order of the Lichess positions is not fixed from one start to the next, so a run that was stopped and continued read some twice and left others
out (found 2026-12-27). Every reading carries its game and move, so the existing ones are right. Only Maia-3 needs this: Allie goes game by game in the
fixed order of the files. Saved as part_fill.parquet next to the others.
"""

import sys

import polars as pl

sys.argv = [*sys.argv[:4], "--parts", "0"]
from shown_level_models import KEYS, OUT, answer, rows  # noqa: E402

done = pl.concat([pl.read_parquet(f, columns=KEYS) for f in sorted(OUT.glob("part_*.parquet"))])
have = set(done.iter_rows())
left = [r for r in rows if tuple(r[k] for k in KEYS) not in have]
print(f"{OUT.name}: {len(rows)} positions, {len(have)} read, {len(done) - len(have)} twice, {len(left)} left out")
if left:
    answer(left).write_parquet(OUT / "part_fill.unfinished")
    (OUT / "part_fill.unfinished").rename(OUT / "part_fill.parquet")
    print("filled")
