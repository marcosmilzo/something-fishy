"""Did we tune the Strength Score to today's Stockfish, so that Stockfish 15 had no fair chance?

    uv run python scripts/analysis/engine_overfit_check.py | tee data/analysis/detectors/engine_overfit.txt

The rate at which credit falls (4) and the first counted move (9) were chosen with today's engine. Here each engine chooses its own, out
of 60 combinations, and the choice is made again for every left-out event without looking at it. If 74% came from tuning, today's
engine falls when it has to choose blindly; if Stockfish 15 was only handicapped by our settings, it rises.
Then: fitted on a random half of the events and tested on the other half, 2,000 times. Ranges: 95%, drawing events again 4,000 times.
"""

import numpy as np
import polars as pl

rng, D = np.random.default_rng(0), "data/analysis/detectors"
RATES, STARTS = (1, 1.5, 2, 3, 4, 5, 6, 8, 12, 20), (9, 11, 13, 16, 20, 25)


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


base = pl.read_parquet(f"{D}/human/positions.parquet").select("event", "fen", "played", "ply")
t = pl.read_csv("data/analysis/niemann/events.csv").join(base.select("event").unique(), on="event").sort("event")
n, y = len(t), t["event_strength"].to_numpy().astype(float)
event, turn = base["event"].replace_strict({e: i for i, e in enumerate(t["event"])}).to_numpy(), base["ply"].to_numpy() // 2 + 1
draws = rng.integers(0, n, (4000, n))


def features(name):
    d = base.join(pl.read_parquet(f"{D}/{name}.parquet"), on=["fen", "played"], how="left", maintain_order="left")
    assert d["values"].null_count() == 0
    lost, out = np.maximum(0, wp(d["values"].list.first()) - wp(d["played_cp"])), []
    for s in STARTS:
        k = turn >= s
        for r in RATES:
            out.append(np.bincount(event[k], np.exp(-lost[k] / r), n) / np.bincount(event[k], minlength=n))
    return np.array(out).T


def predict(x, y, xs):
    """Line through (x, y) for every column at once, used on xs."""
    mx, my = x.mean(0), y.mean()
    b = ((x - mx) * (y - my)[:, None]).sum(0) / ((x - mx) ** 2).sum(0)
    return my + b * (xs - mx)


def loo_errors(x, y):
    return np.array([y[i] - predict(np.delete(x, i, 0), np.delete(y, i), x[i]) for i in range(len(y))])


def explained(err):
    v = 1 - (err[draws] ** 2).sum(1) / ((y[draws] - y[draws].mean(1, keepdims=True)) ** 2).sum(1)
    return f"{1 - (err ** 2).sum() / ((y - y.mean()) ** 2).sum():.0%} ({np.percentile(v, 2.5):.0%} to {np.percentile(v, 97.5):.0%})"


names = [f"rate {r}, from move {s}" for s in STARTS for r in RATES]
ours = names.index("rate 4, from move 9")
sets = {"Stockfish today": features("niemann_values_300000"), "Stockfish 15 (2022)": features("niemann_values_300000_sf15")}
print(f"{n} events\n| Engine | Our setting | Chooses its own, blindly | Best setting with hindsight |\n|---|---:|---:|---|")
for k, x in sets.items():
    e = loo_errors(x, y)
    blind = np.empty(n)
    for i in range(n):
        keep = np.arange(n) != i
        j = (loo_errors(x[keep], y[keep]) ** 2).sum(0).argmin()
        blind[i] = y[i] - predict(x[keep], y[keep], x[i])[j]
    best = (e**2).sum(0).argmin()
    print(f"| {k} | {explained(e[:, ours])} | {explained(blind)} | {names[best]}: {explained(e[:, best])} |")
print("\nHalf of the events to choose and fit, the other half to test (2,000 random halves): share explained on the test half, median and middle 95%")
res = {k: [] for k in sets}
for _ in range(2000):
    p = rng.permutation(n)
    a, b = p[: n // 2], p[n // 2 :]
    for k, x in sets.items():
        j = ((y[a][:, None] - predict(x[a], y[a], x[a])) ** 2).sum(0).argmin()
        err = y[b] - predict(x[a], y[a], x[b])[:, j]
        res[k].append(1 - (err**2).sum() / ((y[b] - y[b].mean()) ** 2).sum())
for k, v in res.items():
    print(f"  {k}: {np.median(v):.0%} ({np.percentile(v, 2.5):.0%} to {np.percentile(v, 97.5):.0%})")
print(f"  today's engine is better in {np.mean(np.array(res['Stockfish today']) > np.array(res['Stockfish 15 (2022)'])):.0%} of the halves")
