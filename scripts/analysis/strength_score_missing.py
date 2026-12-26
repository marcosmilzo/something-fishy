"""What does "our formula explains 74%" mean in points, and what hides in the 26% it misses?

    uv run python scripts/analysis/strength_score_missing.py

Partial credit with 300,000-node values against Chess.com's 74 event scores; every event predicted by a line fitted on the others.
1. Size of the misses in points.   2. What goes with the misses.
3. If Chess.com counted other moves than we do, how far would scores move? Drop a random part of the moves and see.
4. Leaving out kinds of moves on purpose. Many variants on 74 events: a gain of a few points can be luck.
"""

import numpy as np
import polars as pl

rng, D, K = np.random.default_rng(0), "data/analysis/detectors", 4


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


d = pl.read_parquet(f"{D}/human/positions.parquet").join(pl.read_parquet(f"{D}/niemann_values_300000.parquet"), on=["fen", "played"], maintain_order="left")
best = wp(d["values"].list.first().to_numpy())
credit = np.exp(-np.maximum(0, best - wp(d["played_cp"].to_numpy())) / K)
t = pl.read_csv("data/analysis/niemann/events.csv").join(d.group_by("event").agg(pl.len().alias("moves"), pl.col("game").n_unique().alias("our_games")), on="event").sort("event")
event, y, one = d["event"].replace_strict({e: i for i, e in enumerate(t["event"])}).to_numpy(), t["event_strength"].to_numpy(), np.arange(len(t))


def per_event(values, keep=None):
    keep = np.ones(len(d), bool) if keep is None else keep
    return np.bincount(event[keep], values[keep], len(t)) / np.bincount(event[keep], minlength=len(t))


def predict(*cols):
    x, out = np.column_stack([np.ones(len(t)), *cols]), np.zeros(len(t))
    for i in one:
        out[i] = x[i] @ np.linalg.lstsq(x[one != i], y[one != i], rcond=None)[0]
    return out


def explained(p):
    return 1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum()


ours = per_event(credit)
p, usual = predict(ours), predict()
miss = y - p
print(f"Scores run from {y.min():.1f} to {y.max():.1f}, average {y.mean():.1f}. {len(t)} events")
print(f"1. Always guessing the average: typical miss {np.sqrt(((y - usual) ** 2).mean()):.1f} points. Our formula: {np.sqrt((miss ** 2).mean()):.1f}; within 3 points {(abs(miss) <= 3).mean():.0%}, within 5 {(abs(miss) <= 5).mean():.0%}. Explained {explained(p):.0%}")
print("   Largest misses:")
for i in np.argsort(-abs(miss))[:8]:
    print(f"   {t['event'][int(i)][:44]:<44} theirs {y[i]:5.1f} ours {p[i]:5.1f}  games {t['our_games'][int(i)]}/{t['games'][int(i)]:.0f}")

hit = per_event((d["moves"].list.first() == d["played"]).to_numpy().astype(float)) * 100
print("\n2. Correlation of the misses with (0 = no link; 95% range):")
for name, x in (("their match rate minus ours", t["t1"].to_numpy() - hit), ("his rating", t["elo"].to_numpy()), ("his results", t["win_rate"].to_numpy()), ("opponents' rating", t["opp_elo"].to_numpy()),
                ("share of time ahead", t["advantage"].to_numpy()), ("share of level positions", t["even"].to_numpy()), ("moves in the event", t["moves"].to_numpy().astype(float))):
    b = [np.corrcoef(x[i], miss[i])[0, 1] for i in rng.integers(0, len(t), (4000, len(t)))]
    print(f"   {name:<30} {np.corrcoef(x, miss)[0, 1]:+.2f} ({np.percentile(b, 2.5):+.2f} to {np.percentile(b, 97.5):+.2f})")

slope = np.polyfit(ours, y, 1)[0]
print("\n3. Score change when a random part of the moves is not counted (typical, points):")
for share in (0.1, 0.25, 0.5):
    move = [slope * (per_event(credit, rng.random(len(d)) > share) - ours) for _ in range(200)]
    print(f"   {share:.0%} dropped: {np.sqrt(np.mean(np.square(move))):.1f}")

ply, legal, top = d["ply"].to_numpy(), d["n_legal"].to_numpy(), d["values"].list.first().to_numpy()
pieces = np.array([sum(c.isalpha() for c in f.split()[0]) for f in d["fen"]])
gap = np.array([wp(v[0]) - wp(v[1]) if len(v) > 1 else 100 for v in d["values"]])
print("\n4. Share explained when we count only:")
for name, keep in {"all (now)": ply >= 0, "from move 11": ply >= 20, "from move 13": ply >= 24, "from move 16": ply >= 30, "up to move 40": ply < 80, "more than 10 pieces on the board": pieces > 10, "more than 14 pieces": pieces > 14,
                   "within 3 pawns": abs(top) <= 300, "within 6 pawns": abs(top) <= 600, "not lost (above -3 pawns)": top >= -300, "no obvious moves (second best within 10 points)": gap <= 10,
                   "no obvious moves (within 5)": gap <= 5, "choices that matter (gap at least 1 point)": gap >= 1, "at least 10 legal moves": legal >= 10}.items():
    print(f"   {name:<50} {explained(predict(per_event(credit, keep))):.0%}   ({keep.mean():.0%} of moves)")
w = np.minimum(gap, 20) + 0.5
print(f"   all, weighted by how much the choice matters       {explained(predict(np.bincount(event, credit * w) / np.bincount(event, w))):.0%}")
