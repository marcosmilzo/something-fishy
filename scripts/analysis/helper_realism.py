"""Is the made-up help in our tests as easy to see as real help? Evidence per move with Allie: ChessFraud's helped moves against several made-up helpers.

    uv run python scripts/analysis/helper_realism.py | tee data/analysis/helper_realism.txt

Written after dated_pilot_evidence.py gave results too good to believe (light help 5% -> 98% noticed), before seeing these numbers (2026-12-27).
Suspicion: our helper picks at random among the engine's near-equal moves, also ones no person would think of, and always from the detector's own list.
All on the same ChessFraud positions where help was really used (32 open players, below 2400, not yet decided). Also writes the real helped moves to
data/analysis/real_helped_moves.parquet: their evidence and Allie's chance of the first choice, for dated_pilot_evidence.py --helper real.
"""

from pathlib import Path

import numpy as np
import polars as pl
from correction_blitz import options

from fishy.models.correction import Correction, win
from fishy.models.human_evidence import evidence_of_all

KEYS, rng = ["game", "player", "ply"], np.random.default_rng(0)
allie = pl.read_parquet("data/analysis/allie/chessfraud.parquet").with_columns(pl.col("player").cast(pl.String)).select(*KEYS, "allie")
d = pl.read_parquet("data/tables/chessfraud_moves.parquet").filter(pl.col("skipped").is_null(), pl.col("elo") < 2400).join(allie, on=KEYS).sort(KEYS)
above = pl.read_parquet("data/analysis/help_on_off_moves.parquet").select(*KEYS, "above")
o, m = options(d, "allie"), options(d, "maia3")
e = evidence_of_all(o)
em = evidence_of_all(m, Correction.load(Path("models/correction/blitz_maia3.json")).chances(m))
helped, game = d["helped"].to_numpy(), d["helped_game"].to_numpy()
ends = np.r_[o.start[1:], len(o.moves)]
rows = {k: [] for k in ("random near-equal move (used so far)", "always the first choice", "near-equal move, as a person would choose")}
for i in map(int, np.flatnonzero(helped)):
    where = {mv: k for k, mv in enumerate(o.moves[o.start[i] : ends[i]], o.start[i])}
    w = win(d["values"][i].to_numpy())
    near = [where[mv] for mv, x in zip(d["moves"][i], w, strict=True) if w.max() - x <= 3]
    p = o.chance[near] + 1e-9
    for name, k in zip(rows, (rng.choice(near), where[d["moves"][i][0]], rng.choice(near, p=p / p.sum())), strict=True):
        rows[name].append(k)
groups = {"honest games": o.played[~game], "own moves in helped games": o.played[game & ~helped], "**helped moves, real**": o.played[helped]} | {f"made up: {k}": np.array(v) for k, v in rows.items()}
print("| Moves | n | Evidence, average | middle | strong (above 2) | against help (below -2) | Allie's chance under 1% | not among our five |\n|---|---:|---:|---:|---:|---:|---:|---:|")
for name, k in groups.items():
    x = e[k]
    print(f"| {name} | {len(k)} | {x.mean():+.2f} | {np.median(x):+.2f} | {(x > 2).mean():.0%} | {(x < -2).mean():.0%} | {(o.chance[k] < 0.01).mean():.0%} | {o.outside[k].mean():.0%} |")
out = d.select(*KEYS).with_columns(allie=pl.Series(e[o.played]), maia3=pl.Series(em[m.played]), first=pl.Series(o.add(o.chance * o.first)), stakes=pl.Series(o.stakes()), helped=pl.Series(helped))
out.filter("helped").join(above, on=KEYS, how="inner").write_parquet("data/analysis/real_helped_moves.parquet")
print(f"\nreal helped moves saved: {out.filter('helped').join(above, on=KEYS, how='inner').height} of {helped.sum()}")
