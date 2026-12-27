"""How small can the engine search be for the player score? 110 pilot games, searched again with fewer nodes.

    uv run python scripts/analysis/honest_set_nodes.py | tee data/analysis/honest_set/nodes.txt        # about 5 minutes

nodes_enough.py rejected 10,000 and 20,000 nodes for matches and losses. The player score uses the engine differently (it averages over near-equal moves), and
300,000 nodes for the larger honest set would take about two days.
Reading, fixed before the run (2026-12-27): the smallest search is used for which, in single games with Allie's evidence, for the main score AND the score on
the 3 most critical moves
  1. the correlation with 300,000 nodes is at least 0.95 (the line of nodes_enough.py; for sums of independent games it stays about the same), and
  2. the average moves by less than a tenth of the spread between games.
None passes -> 300,000 nodes stay.
Second question: positions that are already decided (more than 600 centipawns) do not count. From which value of a 10,000-node search can a position be
skipped? The lowest limit at which at most 0.5% of the skipped ones are open by the deep search.
"""

import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl
from dated_pilot_evidence import KEYS, P, pilot
from deep_values_pass import work
from scipy.special import logsumexp
from selective_cheater import TOP, rank_in_game

from fishy.models.correction import Options, blitz_chances
from fishy.models.human_evidence import evidence_of_all
from fishy.models.player_score import game_scores


def main():
    Path("data/analysis/honest_set").mkdir(exist_ok=True)
    d = pilot()
    keep = d.select("player", "game").unique(maintain_order=True).sample(110, seed=3)
    d = d.join(keep, on=["player", "game"], how="semi", maintain_order="left")
    d = d.join(pl.concat([pl.read_parquet(f, columns=[*KEYS, "allie"]) for f in sorted((P / "allie").glob("part_*.parquet"))]), on=KEYS, how="inner", maintain_order="left")
    gid = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    rows = d.select("fen", "played").rows()

    def scores(moves, values):
        o = Options.read(d["allie"].to_list(), moves, values, d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
        chance = blitz_chances(o, "allie")
        open_ = np.abs([v[0] for v in values]) <= 600
        e, high = np.where(open_, evidence_of_all(o, chance)[o.played], 0.0), rank_in_game(o.stakes(chance), gid, open_) < TOP
        return [logsumexp(game_scores(x, gid, gid.max() + 1, order), axis=0) for x, order in ((e, True), (np.where(high, e, 0.0), False))], high, open_

    deep, high, open_ = scores(d["moves"].to_list(), d["values"].to_list())
    print(f"{gid.max() + 1} games, {len(d)} positions\n| Nodes | Seconds per 1,000 | Main: correlation | shift (spreads) | Critical moves: correlation | shift | Same critical moves | Passes |\n|---:|---:|---:|---:|---:|---:|---:|---|")
    quick = None
    for nodes in (10_000, 50_000, 100_000):
        start = time.time()
        with ProcessPoolExecutor(8) as ex:
            out = [r for part in ex.map(work, [(rows[k : k + 25], nodes, None) for k in range(0, len(rows), 25)]) for r in part]
        took = (time.time() - start) / len(rows) * 1000
        mine, h, _ = scores([r[2] for r in out], [r[3] for r in out])
        c = [np.corrcoef(a, b)[0, 1] for a, b in zip(mine, deep, strict=True)]
        s = [(a - b).mean() / b.std() for a, b in zip(mine, deep, strict=True)]
        print(f"| {nodes:,} | {took:.0f} | {c[0]:.3f} | {s[0]:+.3f} | {c[1]:.3f} | {s[1]:+.3f} | {(h & high).sum() / high.sum():.0%} | {'yes' if min(c) >= 0.95 and max(map(abs, s)) < 0.1 else 'no'} |", flush=True)
        quick = np.abs([r[3][0] for r in out]) if quick is None else quick
    print(f"\nDecided by the deep search: {(~open_).mean():.0%}\n| Skip above (10,000 nodes) | Positions skipped | Of those open by the deep search |\n|---:|---:|---:|")
    for limit in (600, 650, 700, 750, 800, 900):
        skip = quick > limit
        print(f"| {limit} | {skip.mean():.1%} | {open_[skip].mean():.1%} |")


if __name__ == "__main__":
    main()
