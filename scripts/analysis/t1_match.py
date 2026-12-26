"""Can we reproduce Chess.com's best-move rate (T1) for Niemann's 74 events? Attempt 1: settings we already have.

    uv run python scripts/analysis/t1_match.py

Three searches (20,000 nodes five lines; 100,000 nodes one line; 300,000 nodes five lines), what counts as a match (the first choice only,
or any move within x points of winning chance), and which moves count. For each: average level against theirs, correlation over events,
and typical difference in points. Choosing the best of many settings flatters it, so at the end the whole choice is repeated:
pick the setting on a random half of the events, measure it on the other half, 500 times.
"""

import numpy as np
import polars as pl

rng, D = np.random.default_rng(0), "data/analysis/detectors"


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


d = pl.read_parquet(f"{D}/human/positions.parquet").select("event", "game", "ply", "fen", "played", "n_legal")
quick = pl.read_parquet(f"{D}/niemann.parquet").select("game", "ply", q_best="best", q_top=pl.col("values").list.first(), q_cp="played_cp")
one = pl.read_parquet(f"{D}/niemann_best_100000.parquet")
one = one.select("fen", o_best=next(c for c in one.columns if one[c].dtype == pl.String and c != "fen")).unique("fen")
deep = pl.read_parquet(f"{D}/niemann_values_300000.parquet")
d = d.join(quick, on=["game", "ply"], how="left", maintain_order="left").join(one, on="fen", how="left", maintain_order="left").join(deep, on=["fen", "played"], how="left", maintain_order="left")
assert d.null_count().sum_horizontal()[0] == 0
t = pl.read_csv("data/analysis/niemann/events.csv").join(d.select("event").unique(), on="event").sort("event")
event, theirs, n = d["event"].replace_strict({e: i for i, e in enumerate(t["event"])}).to_numpy(), t["t1"].to_numpy(), len(t)

played = d["played"].to_numpy()
loss_d, loss_q = np.maximum(0, wp(d["values"].list.first()) - wp(d["played_cp"])), np.maximum(0, wp(d["q_top"]) - wp(d["q_cp"]))
first = {"20,000 nodes": d["q_best"].to_numpy() == played, "100,000 nodes": d["o_best"].to_numpy() == played, "300,000 nodes": d["moves"].list.first().to_numpy() == played}
match = dict(first)
for x in (0.25, 0.5, 1, 2):
    match[f"300,000, or within {x} points"] = first["300,000 nodes"] | (loss_d <= x)
match["20,000, or within 0.5 points"] = first["20,000 nodes"] | (loss_q <= 0.5)
match["any of the three searches"] = np.logical_or.reduce(list(first.values()))
match["average of the three"] = np.mean(list(first.values()), 0)

ply, top, legal = d["ply"].to_numpy(), d["values"].list.first().to_numpy(), d["n_legal"].to_numpy()
pieces = np.array([sum(c.isalpha() for c in f.split()[0]) for f in d["fen"]])
count = {"all": ply >= 0, "from move 11": ply >= 20, "from move 13": ply >= 24, "from move 16": ply >= 30, "up to move 40": ply < 80, "up to move 60": ply < 120, "within 3 pawns": abs(top) <= 300, "within 6 pawns": abs(top) <= 600,
         "over 10 pieces": pieces > 10, "over 14 pieces": pieces > 14, "over 14 pieces, within 6 pawns": (pieces > 14) & (abs(top) <= 600), "from move 11, within 6 pawns": (ply >= 20) & (abs(top) <= 600)}

rate = {(m, c): 100 * np.bincount(event[k], v[k].astype(float), n) / np.bincount(event[k], minlength=n) for m, v in match.items() for c, k in count.items()}
corr = {k: np.corrcoef(r, theirs)[0, 1] for k, r in rate.items()}
print(f"{n} events, {len(d)} moves. Chess.com's T1 averages {theirs.mean():.1f}%\n\nAll moves counted:")
for m in match:
    r = rate[m, "all"]
    b = [np.corrcoef(r[i], theirs[i])[0, 1] for i in rng.integers(0, n, (2000, n))]
    print(f"  {m:<32} level {r.mean():.1f}%  correlation {corr[m, 'all']:.2f} ({np.percentile(b, 2.5):.2f} to {np.percentile(b, 97.5):.2f})  typical difference {np.sqrt(((r - theirs) ** 2).mean()):.1f}")
print("\nWhich moves count (100,000 | 300,000 nodes | average of three): correlation, level")
for c, k in count.items():
    print(f"  {c:<32}" + " | ".join(f"{corr[m, c]:.2f}, {rate[m, c].mean():.1f}%" for m in ("100,000 nodes", "300,000 nodes", "average of the three")) + f"   {k.mean():.0%} of moves")
best = sorted(corr, key=corr.get, reverse=True)[:6]
print("\nBest of all", len(corr), "settings:", "; ".join(f"{k[0]} / {k[1]} {corr[k]:.2f}" for k in best))

keys, table, gain = list(rate), np.array(list(rate.values())), []
base = keys.index(("100,000 nodes", "all"))
for _ in range(500):
    i = rng.permutation(n)
    a, b = i[: n // 2], i[n // 2 :]
    pick = np.argmax([np.corrcoef(r[a], theirs[a])[0, 1] for r in table])
    gain.append(np.corrcoef(table[pick][b], theirs[b])[0, 1] - np.corrcoef(table[base][b], theirs[b])[0, 1])
print(f"Fair check: picking the best setting on half the events changes the correlation on the other half by {np.mean(gain):+.3f} (95% of the draws {np.percentile(gain, 2.5):+.2f} to {np.percentile(gain, 97.5):+.2f}) against 100,000 nodes, all moves")

p = theirs / 100
moves = np.bincount(event, minlength=n)
print(f"\nHow close could we get? Two searches of ours against each other: 100,000 and 300,000 nodes correlate {np.corrcoef(rate['100,000 nodes', 'all'], rate['300,000 nodes', 'all'])[0, 1]:.2f}, 20,000 and 300,000 {np.corrcoef(rate['20,000 nodes', 'all'], rate['300,000 nodes', 'all'])[0, 1]:.2f}")
print(f"Typical difference between those: {np.std(rate['100,000 nodes', 'all'] - rate['300,000 nodes', 'all']):.1f} and {np.std(rate['20,000 nodes', 'all'] - rate['300,000 nodes', 'all']):.1f} points; ours against theirs {np.std(rate['100,000 nodes', 'all'] - theirs):.1f}")
missing = np.abs(t["games"].to_numpy() - d.group_by("event").agg(pl.col("game").n_unique()).sort("event")["game"].to_numpy())
gap = rate["100,000 nodes", "all"] - theirs
print(f"Events with all games ({(missing == 0).sum()}): difference {np.std(gap[missing == 0]):.1f}; with games missing or extra ({(missing > 0).sum()}): {np.std(gap[missing > 0]):.1f}")
print("Largest differences:")
for i in np.argsort(-abs(gap - gap.mean()))[:8]:
    print(f"  {t['event'][int(i)][:42]:<42} theirs {theirs[i]:.1f} ours {rate['100,000 nodes', 'all'][i]:.1f}  moves {moves[i]}")
