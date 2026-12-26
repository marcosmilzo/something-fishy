"""Does our Strength Score formula, fitted on Niemann only, reproduce Chess.com's scores of 11 other players?

    uv run python scripts/analysis/peer_strength_test.py | tee data/analysis/detectors/peer_strength.txt
    uv run python scripts/analysis/peer_strength_test.py --check        # same code on Niemann's own events: must give the known numbers

Written and committed before the engine search. Everything is frozen on Niemann's 74 events: rate 4, from move 9, and the straight line.
Main question: share of the differences between tournament scores explained by the frozen formula (100% perfect, 0% = no better than
giving everyone the average of these tournaments). Compared with: his rating alone and best-move rate, their lines also fitted on Niemann only.
Second question: inside one player, does it follow his good and bad tournaments? (each player's own average taken out)
Success: main share clearly above 0 and above rating alone, ranges included. Ranges: 95%, drawing players and then tournaments again, 4,000 times.
"""

import argparse

import numpy as np
import polars as pl

D, RATE = "data/analysis/detectors", 4
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--check", action="store_true")
a = ap.parse_args()
rng = np.random.default_rng(0)


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


def table(positions, values, scores):
    d = pl.read_parquet(positions).join(pl.read_parquet(values), on=["fen", "played"], how="left", maintain_order="left")
    d = d.drop("values", "best", "rank", "played_cp", strict=False).rename({"values_right": "values", "played_cp_right": "played_cp"}) if "values_right" in d.columns else d
    print(f"{len(d)} decisions, {d['values'].null_count()} without a value")
    d = d.drop_nulls("values")
    loss = np.maximum(0, wp(d["values"].list.first()) - wp(d["played_cp"]))
    d = d.with_columns(credit=pl.Series(np.exp(-loss / RATE)), first=pl.col("moves").list.first() == pl.col("played"))
    return d.group_by("event").agg(pl.col("credit").mean(), pl.col("first").mean(), pl.col("elo").mean(), moves=pl.len()).join(scores, on="event").sort("event")


hans = table(f"{D}/human/positions.parquet", f"{D}/niemann_values_300000.parquet",
             pl.read_csv("data/analysis/niemann/events.csv").select("event", "event_strength").with_columns(player=pl.lit("Niemann")))
lines = {k: np.polyfit(hans[k], hans["event_strength"], 1) for k in ("credit", "first", "elo")}
print("Frozen formula: score = {1:.1f} + {0:.1f} x average credit".format(*lines["credit"]))
t = hans if a.check else table(f"{D}/peers.parquet", f"{D}/peers_values_300000.parquet",
                               pl.read_csv("data/analysis/niemann/peer_events.csv").select("event", "event_strength", "player"))
t = t.drop_nulls("elo")
y, who = t["event_strength"].to_numpy(), t["player"].to_numpy()
names = sorted(set(who))
guess = {k: np.polyval(lines[k], t[k].to_numpy()) for k in lines}
groups = [np.where(who == n)[0] for n in names]
draws = [np.concatenate([rng.choice(groups[g], len(groups[g])) for g in rng.integers(0, len(names), len(names))]) for _ in range(4000)]


def share(g, i):
    return 1 - ((y[i] - g[i]) ** 2).sum() / ((y[i] - y[i].mean()) ** 2).sum()


def corr(g, i):
    return np.corrcoef(g[i], y[i])[0, 1]


def inside(g, i):
    u, v = g[i].astype(float).copy(), y[i].copy()
    for n in set(who[i]):
        k = who[i] == n
        u[k] -= u[k].mean()
        v[k] -= v[k].mean()
    return np.corrcoef(u, v)[0, 1]


def show(f, g, pct):
    v = np.percentile([f(g, i) for i in draws], [2.5, 97.5])
    return f"{f(g, slice(None)):{pct}} ({v[0]:{pct}} to {v[1]:{pct}})"


print(f"\n{len(t)} tournaments, {len(names)} players, {t['moves'].sum()} moves\n")
print("| Line fitted on Niemann only | Share explained | Correlation | Correlation inside a player | Average error (ours - theirs) | Typical error |\n|---|---:|---:|---:|---:|---:|")
for k, label in (("credit", "**Our formula**"), ("first", "Best-move rate"), ("elo", "His rating alone")):
    g = guess[k]
    print(f"| {label} | {show(share, g, '.0%')} | {show(corr, g, '.2f')} | {show(inside, g, '.2f')} | {(g - y).mean():+.1f} | {np.sqrt(((g - y) ** 2).mean()):.1f} |")
for other in ("first", "elo"):
    diff = [share(guess["credit"], i) - share(guess[other], i) for i in draws]
    lo, hi = np.percentile(diff, [2.5, 97.5])
    print(f"formula minus {other}: {share(guess['credit'], slice(None)) - share(guess[other], slice(None)):+.0%} ({lo:+.0%} to {hi:+.0%})")
print("\nPer player: tournaments, average error, correlation")
for n, i in zip(names, groups):
    print(f"  {n:15} {len(i):3} {(guess['credit'] - y)[i].mean():+5.1f}  {corr(guess['credit'], i):.2f}")
worst = np.argsort(-np.abs(guess["credit"] - y))[:5]
print("Largest misses:", [(t["event"][int(i)][:60], round(float(guess["credit"][i]), 1), float(y[i])) for i in worst])
