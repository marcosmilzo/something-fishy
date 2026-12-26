"""Can Maia-3 replace Maia-1 in the chess pro? Three checks.

    uv run python scripts/analysis/chess_pro_maia3.py | tee data/analysis/chess_pro_maia3.txt

1. Who predicts real players' moves better? The rapid positions of human_models_by_clock.py, answers already saved. "No history" is the chess
   pro's usual case: a single position. 95% ranges: whole games drawn again 1,000 times. Maia-1 was given the earlier moves in those runs (it was not in the chess pro).
2. Does the new one-position route (fishy.features.human.human_chances) give the same answers as the big runs, with and without history?
3. How different are the answers on the 20 positions of the chess pro test (docs/chess-pro-test/key.json holds Maia-1's)?
"""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import chess
import numpy as np
import polars as pl

from fishy.features.human import human_chances

H = Path("data/analysis/human_models")
d = pl.read_parquet(H / "positions.parquet")
names = {"maia1": "Maia-1", "maia3_no_history": "Maia-3, single position", "maia3": "Maia-3, with earlier moves"}
got = {n: [json.loads(x) for x in pl.read_parquet(H / f"{n}.parquet")[n]] for n in names}
rng = np.random.default_rng(0)
played, elo, game = d["played"].to_list(), d["elo"].to_numpy(), d["game"].to_numpy()
hit = {n: np.array([max(p, key=p.get) == m for p, m in zip(ps, played, strict=True)]) for n, ps in got.items()}
loss = {n: np.array([-np.log(max(p[m], 1e-4)) for p, m in zip(ps, played, strict=True)]) for n, ps in got.items()}
print("| Rating | Positions | " + " | ".join(f"{x}: exact / log loss" for x in names.values()) + " | Gain in log loss, single position (95%) |\n|---|---:|---:|---:|---:|---:|")
for lo, hi in ((0, 4000), (0, 1100), (1100, 2000), (2000, 4000)):
    k = np.flatnonzero((elo >= lo) & (elo < hi))
    if not len(k):
        continue
    gap = loss["maia1"][k] - loss["maia3_no_history"][k]
    g = np.unique(game[k], return_inverse=True)[1]
    total, size = np.bincount(g, gap), np.bincount(g)  # per game
    boot = [total[i].sum() / size[i].sum() for i in rng.integers(0, len(size), (1000, len(size)))]
    print(f"| {lo}-{hi - 1} | {len(k)} | " + " | ".join(f"{hit[n][k].mean():.1%} / {loss[n][k].mean():.3f}" for n in names)
          + f" | {gap.mean():+.3f} ({np.percentile(boot, 2.5):+.3f} to {np.percentile(boot, 97.5):+.3f}) |")

same = d.with_row_index("row").filter(pl.col("elo") == pl.col("opp_elo"))  # the chess pro gives both players one rating
rows = same.sample(4, seed=0).to_dicts()


def route(r):
    full = chess.Board()
    for m in r["history"].split():
        full.push_uci(m)
    single = chess.Board(r["fen"])
    return [max(abs(p - got[n][r["row"]][m.uci()]) for m, p in human_chances(b, int(r["elo"])).items()) for n, b in (("maia3", full), ("maia3_no_history", single))]


with ThreadPoolExecutor(2) as ex:
    gaps = np.array(list(ex.map(route, rows)))
    print(f"\nNew route against the big runs, {len(rows)} positions: largest difference {gaps[:, 0].max():.4f} with earlier moves, {gaps[:, 1].max():.4f} without")
    key = json.loads(Path("docs/chess-pro-test/key.json").read_text())
    new = list(ex.map(lambda q: human_chances(chess.Board(q["fen"]), q["rating"]), key))
print("\n| Position | Rating | Best move | Maia-1 | Maia-3 | Most likely, Maia-1 | Most likely, Maia-3 |\n|---:|---:|---|---:|---:|---|---|")
diff, top = [], 0
for q, p in zip(key, new, strict=True):
    b, old = chess.Board(q["fen"]), q["maia"]
    best, a, c = chess.Move.from_uci(q["best"]), max(old, key=old.get), next(iter(p))
    diff.append(abs(p[best] - old[q["best"]]))
    top += a == c.uci()
    print(f"| {q['id']} | {q['rating']} | {b.san(best)} | {old[q['best']]:.0%} | {p[best]:.0%} | {b.san(chess.Move.from_uci(a))} | {b.san(c)} |")
print(f"\nSame most likely move in {top} of {len(key)}; chance of the best move differs by {np.median(diff):.0%} (median), at most {max(diff):.0%}")
