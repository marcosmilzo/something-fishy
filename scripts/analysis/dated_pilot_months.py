"""Does Allie predict the pilot players better in the months it was trained on, and more so than Maia-3?

    uv run python scripts/analysis/dated_pilot_months.py | tee data/analysis/dated_pilot/months.txt

Allie was trained on Lichess up to August 2026 without July; Maia-3 stopped at July 2025, so it saw none of these months and shows how predictable
the months are by themselves. Per player: Allie's lead over Maia-3 (log loss, same moves) in trained months minus the other months.
95% range from drawing the players again 10,000 times. Second look, less open to slow changes over the year: July against June and August only.

Reading, fixed before the run (2026-12-26):
  whole range within -0.02 to +0.02  -> no difference that matters: the honest games of November 2025 can stay
  whole range above 0                -> Allie remembers its training months: newer games needed, the owner decides
  anything else                      -> not settled, say so
For size: on fresh Lichess games Allie's lead over Maia-3 was about 0.1 in the strongest blitz group and smaller elsewhere (docs/allie-test.md).
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

D, KEYS, SMALL = Path("data/analysis/dated_pilot"), ["game", "player", "ply"], 0.02


def answers(name):
    d = pl.concat([pl.read_parquet(f) for f in sorted((D / name).glob("part_*.parquet"))])
    p = [json.loads(x) for x in d[name]]
    return d.select(KEYS).with_columns(pl.Series(f"{name}_loss", [-np.log(max(q[m], 1e-6)) for q, m in zip(p, d["played"], strict=True)]),
                                       pl.Series(f"{name}_top", [max(q, key=q.get) == m for q, m in zip(p, d["played"], strict=True)]))


pos = pl.read_parquet(D / "positions.parquet")
assert set(pos["month"]) == {f"2026-{m:02d}" for m in range(2, 12)}
d = pos.join(answers("allie"), on=KEYS).join(answers("maia3"), on=KEYS).with_columns(lead=pl.col("maia3_loss") - pl.col("allie_loss"))
print(f"{d.height} of {pos.height} positions, {d['player'].n_unique()} players")
if d.height != pos.height and "--trial" not in sys.argv:
    raise SystemExit("not complete: run dated_pilot_models.py again")
d = d.with_columns(trained=~pl.col("month").is_in(["2026-07", "2026-09", "2026-10", "2026-11"]))
print("\n| Month | Allie trained on it | Moves | Allie exact | Maia-3 exact | Allie log loss | Maia-3 log loss | Allie's lead |\n|---|---|---:|---:|---:|---:|---:|---:|")
for r in d.group_by("month", "trained").agg(pl.len(), pl.col("allie_top", "maia3_top", "allie_loss", "maia3_loss", "lead").mean()).sort("month").iter_rows():
    print(f"| {r[0]} | {'yes' if r[1] else 'no'} | {r[2]} | {r[3]:.1%} | {r[4]:.1%} | {r[5]:.3f} | {r[6]:.3f} | {r[7]:.3f} |")
rng = np.random.default_rng(0)
for what, x in (("all months", d), ("July against June and August", d.filter(pl.col("month").is_in(["2026-06", "2026-07", "2026-08"])))):
    print(f"\n{what}: trained months minus the others, per player")
    for col, label in (("lead", "Allie's lead over Maia-3"), ("allie_loss", "Allie's log loss"), ("maia3_loss", "Maia-3's log loss")):
        w = x.group_by("player").agg(pl.col(col).filter(pl.col("trained")).mean().alias("yes"), pl.col(col).filter(~pl.col("trained")).mean().alias("no")).drop_nulls()
        v = (w["yes"] - w["no"]).to_numpy()
        if len(v) < 2:
            continue
        lo, hi = np.percentile(v[rng.integers(0, len(v), (10000, len(v)))].mean(1), [2.5, 97.5])
        verdict = "" if col != "lead" else " -> no difference that matters" if -SMALL < lo and hi < SMALL else " -> better on trained months" if lo > 0 else " -> not settled"
        print(f"  {label}: {v.mean():+.4f} ({lo:+.4f} to {hi:+.4f}), {len(v)} players{verdict}")
