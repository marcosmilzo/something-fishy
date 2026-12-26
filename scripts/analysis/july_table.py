"""The 80,000 Lichess blitz positions of July 2026 used by Allie's authors, as one table: position, ratings, clocks, thinking time, and the
published answers of Allie and Maia-3.

    uv run python scripts/analysis/july_table.py

The choice of positions follows the authors' published rule (allie, MIT: eval/maia3/positions.py: 20,000 per rating band, seed 20260922), written
again here and checked against the game and move numbers stored with their Allie 2.2S scores. Allie did not train on July 2026; Maia-3's training
ends in July 2025. Writes data/analysis/july/positions.parquet.
"""

import re
from pathlib import Path

import numpy as np
import polars as pl
from lichess_test_games import positions, read_games

SRC, OUT = Path("data/external/allie-2.2-data"), Path("data/analysis/july")
BLITZ = (4, 5, 6, 7)

games = [g for g in read_games(SRC / "strat-eval-v1") if np.isin(g["labels"], BLITZ).any()]
picked = [(i, int(m), int(g["labels"][m])) for i, g in enumerate(games) for m in np.flatnonzero(np.isin(g["labels"], BLITZ))]
sel = np.array(picked)
rng = np.random.default_rng(20260922)
keep = np.sort(np.concatenate([rng.choice(np.flatnonzero(sel[:, 2] == c), 20_000, replace=False) for c in BLITZ]))
sel = sel[keep]
stored = np.load(SRC / "maia3-bench/scores/allie-2.2s.npz")
theirs = np.stack([stored[k] for k in ("game", "ply", "cell")], 1)
theirs[:, 0] -= theirs[:, 0].min() - sel[:, 0].min()  # there, games are numbered over all speeds (july_order_look.py)
assert np.array_equal(theirs, sel), "not the same positions as the authors'"
print("same 80,000 positions as the authors', in the same order")

wanted, out = {}, {}
for i, (g, m, _) in enumerate(sel):
    wanted.setdefault(int(g), {})[int(m)] = i
for g, plies in wanted.items():
    for r in positions(games[g], plies):
        out[plies[r["ply"]]] = {"game": g, **r}
d = pl.DataFrame([out[i] for i in range(len(sel))])
for f in ("allie-2.2", "maia3-23m", "maia3-79m", "original-allie"):
    z, name = np.load(SRC / f"maia3-bench/scores/{f}.npz"), re.sub(r"\W", "_", f)
    if "keep" in z:
        assert np.array_equal(z["keep"], keep), f
    d = d.with_columns(pl.Series(f"{name}_loss", z["ce_legal"] if "ce_legal" in z else z["ce"]), pl.Series(f"{name}_top", z["top1"]))
    print(f"{f}: exact move {d[f'{name}_top'].mean():.1%}, log loss {d[f'{name}_loss'].mean():.3f}")
OUT.mkdir(parents=True, exist_ok=True)
d.write_parquet(OUT / "positions.parquet")
print(len(d), "positions,", d["game"].n_unique(), "games")
