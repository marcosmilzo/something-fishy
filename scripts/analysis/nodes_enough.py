"""Is a quick engine search enough for the pilot of dated games, or do we need 300,000 nodes?

    uv run python scripts/analysis/nodes_enough.py | tee data/analysis/dated_pilot/nodes_enough.txt

Uses sets already searched both ways: online (rapid, ordinary players; its quick search had only 10,000 nodes, so it is a harder test than 20,000),
masters and Niemann (20,000). The pilot compares months of 10 games, so what counts is a value over 10 games: games are drawn into tens inside
the same 200-point rating band, band averages are taken out, and both searches are compared on the same tens.

Reading, fixed before the run (2026-12-26): quick is enough if, for ordinary players, both values below correlate at least 0.95 between the searches.
  match  share of moves equal to the engine's first choice
  loss   average win probability given away, in points (Lichess's formula)
"""

import numpy as np
import polars as pl

D, ENOUGH = "data/analysis/detectors", 0.95


def win(cp):
    return 100 / (1 + (-0.00368208 * cp).exp())


results = {}
print("| Set | Quick nodes | Moves | Same first choice | Match, quick / deep | Loss, quick / deep | Match: correlation over 10 games | Loss: correlation |\n|---|---:|---:|---:|---:|---:|---:|---:|")
for name, nodes in (("online", 10_000), ("masters", 20_000), ("niemann", 20_000)):
    quick = pl.read_parquet(f"{D}/{name}.parquet").select("game", "player", "elo", "fen", "played", "values", "best", "played_cp")
    deep = pl.read_parquet(f"{D}/{name}_values_300000.parquet").rename({"values": "deep_values", "played_cp": "deep_cp"})
    d = quick.join(deep, on=["fen", "played"], validate="m:1")
    assert d.height == quick.height
    first, top = pl.col("moves").list.first(), pl.col("values").list.first()
    d = d.with_columns(same=pl.col("best") == first, match_q=pl.col("best") == pl.col("played"), match_d=first == pl.col("played"),
                       loss_q=(win(top) - win(pl.col("played_cp"))).clip(0), loss_d=(win(pl.col("deep_values").list.first()) - win(pl.col("deep_cp"))).clip(0))
    values = ["match_q", "match_d", "loss_q", "loss_d"]
    g = d.group_by("game", "player").agg(pl.col("elo").first() // 200, pl.col(values).mean()).sort("game", "player").sample(fraction=1, shuffle=True, seed=0)
    g = g.with_columns(ten=pl.int_range(pl.len()).over("elo") // 10)
    t = g.group_by("elo", "ten").agg(pl.len(), pl.col(values).mean()).filter(pl.col("len") == 10).with_columns(pl.col(values) - pl.col(values).mean().over("elo"))
    r = {v: np.corrcoef(t[f"{v}_q"], t[f"{v}_d"])[0, 1] for v in ("match", "loss")}
    results[name] = r
    m = d.select(pl.col("same", *values).mean()).row(0)
    print(f"| {name} | {nodes:,} | {d.height} | {m[0]:.1%} | {m[1]:.1%} / {m[2]:.1%} | {m[3]:.2f} / {m[4]:.2f} | {r['match']:.3f} ({t.height} tens) | {r['loss']:.3f} |")
ok = min(results["online"].values()) >= ENOUGH
print(f"\n{'QUICK IS ENOUGH' if ok else 'USE 300,000 NODES'} (line: {ENOUGH})")
