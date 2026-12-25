"""Can we rebuild Chess.com's Strength Score from the moves? Three versions, tested on events they have not seen.

    uv run python scripts/analysis/best_move_pass.py niemann --nodes 100000     # first
    uv run python scripts/analysis/strength_score_versions.py

Versions: best move only (T1), partial credit for near-equal moves, average loss. Each is one number per event; a straight line
turns it into a score. Tests: leave one event out, and the stricter leave one YEAR out. His play and his scores both rise with the
years, so "his rating alone" is the bar to beat. The second target, event score minus usual score, has no such trend.
"""

import numpy as np
import polars as pl

rng = np.random.default_rng(0)
D = "data/analysis/detectors"
wp = lambda cp: 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))  # Lichess's win probability

d = pl.read_parquet(f"{D}/niemann.parquet").join(pl.read_parquet(f"{D}/niemann_best_100000.parquet"), on="fen", how="left")
assert d["deep_best"].null_count() == 0
top, hit = d["values"].list.first().to_numpy(), (d["played"] == d["deep_best"]).to_numpy()
loss = np.where(hit, 0, np.maximum(0, wp(top) - wp(d["played_cp"].to_numpy())))  # in win-probability points
d = d.with_columns(hit=pl.Series(hit.astype(float)), shallow=(pl.col("rank") == 1).cast(pl.Float64), loss=pl.Series(loss), cp=pl.col("deep_cp").fill_null(0),
                   **{f"credit{k}": pl.Series(np.exp(-loss / k)) for k in (1, 2, 4, 8)})
events = pl.read_csv("data/analysis/niemann/events.csv").with_columns(year=pl.concat_str("date", "event", separator=" ", ignore_nulls=True).str.extract(r"(20\d\d)\.\d\d\.\d\d").cast(pl.Int64))


def table(rows: pl.DataFrame) -> pl.DataFrame:
    g = rows.group_by("event").agg(pl.len().alias("n"), pl.col("hit", "shallow", "loss", "credit1", "credit2", "credit4", "credit8").mean(),
                                   (pl.col("cp") > 100).mean().alias("ahead"), (pl.col("cp").abs() <= 100).mean().alias("level"))
    return events.join(g, on="event").sort("event")


def ci(a, b, n=4000):
    i = rng.integers(0, len(a), (n, len(a)))
    return np.percentile([np.corrcoef(a[k], b[k])[0, 1] for k in i], [2.5, 97.5])


print(f"{len(d)} decisions, {d['event'].n_unique()} events; best move played {hit.mean():.1%} (five-line search: {d['shallow'].mean():.1%})\n")
print("1. Which moves does Chess.com count? Our match rate against its T1, by rule\n\n| Rule | Moves | Our mean | Its mean | Correlation (95%) |\n|---|---:|---:|---:|---|")
rules = {"old search, all moves": (pl.lit(True), "shallow"), "all moves after turn 8": (pl.lit(True), "hit"), "not decided: within 3 pawns": (pl.col("cp").abs() <= 300, "hit"),
         "within 6 pawns": (pl.col("cp").abs() <= 600, "hit"), "after turn 10": (pl.col("ply") >= 20, "hit"), "after turn 12": (pl.col("ply") >= 24, "hit"),
         "after turn 10, within 6 pawns": ((pl.col("ply") >= 20) & (pl.col("cp").abs() <= 600), "hit")}
for name, (keep, col) in rules.items():
    t = table(d.filter(keep))
    a, b = t[col].to_numpy() * 100, t["t1"].to_numpy()
    lo, hi = ci(a, b)
    print(f"| {name} | {t['n'].sum()} | {a.mean():.1f}% | {b.mean():.1f}% | {np.corrcoef(a, b)[0, 1]:.2f} ({lo:.2f} to {hi:.2f}) |")
noise = np.sqrt((t["t1"] / 100 * (1 - t["t1"] / 100) / t["n"]).mean()) * 100
print(f"For scale: luck alone moves an event's rate by {noise:.1f} points; Chess.com's rates have a spread of {t['t1'].std():.1f}")

t = table(d)
assert t["year"].null_count() == 0  # a few rows have their date only inside the event's name
year = t["year"].to_numpy()
print("Events per year:", dict(zip(*(x.tolist() for x in np.unique(year, return_counts=True)), strict=True)))


def held_out(cols, y, groups):
    x, out = np.column_stack([np.ones(len(t)), *[t[c].to_numpy() for c in cols]]), np.full(len(t), np.nan)
    for g in np.unique(groups):
        new = groups == g
        out[new] = x[new] @ np.linalg.lstsq(x[~new], y[~new], rcond=None)[0]
    assert not np.isnan(out).any()
    return out


versions = {"his rating alone (the bar to beat)": ["elo"], "A. best move only": ["hit"], "B. partial credit (1 point)": ["credit1"], "B. partial credit (2 points)": ["credit2"],
            "B. partial credit (4 points)": ["credit4"], "B. partial credit (8 points)": ["credit8"], "C. average loss": ["loss"], "A + how often ahead or level": ["hit", "ahead", "level"],
            "B (4) + how often ahead or level": ["credit4", "ahead", "level"], "C + how often ahead or level": ["loss", "ahead", "level"], "A + C": ["hit", "loss"],
            "A + C + rating": ["hit", "loss", "elo"], "Chess.com's own T1": ["t1"], "Chess.com's own T1 + C": ["t1", "loss"]}
for target, label in (("event_strength", "2. Strength Score of the event"), ("overperformance", "3. Score minus his usual score")):
    y = t[target].to_numpy()
    total = ((y - y.mean()) ** 2).sum()
    print(f"\n{label} (mean {y.mean():.1f}, spread {y.std(ddof=1):.1f}): share explained on unseen events\n\n| Version | One event left out (95%) | One year left out | Typical error |\n|---|---|---:|---:|")
    for name, cols in versions.items():
        e1, e2 = y - held_out(cols, y, np.arange(len(t))), y - held_out(cols, y, year)
        i = rng.integers(0, len(y), (4000, len(y)))
        boot = 1 - (e1[i] ** 2).sum(1) / ((y[i] - y[i].mean(1, keepdims=True)) ** 2).sum(1)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        print(f"| {name} | {1 - (e1**2).sum() / total:.0%} ({lo:.0%} to {hi:.0%}) | {1 - (e2**2).sum() / total:.0%} | {np.sqrt((e1**2).mean()):.1f} |")

print("\n4. Strength Score, one event left out: is the first really better than the second? Difference in share explained (95%)")
y = t["event_strength"].to_numpy()
i = rng.integers(0, len(y), (4000, len(y)))
var = ((y[i] - y[i].mean(1, keepdims=True)) ** 2).sum(1)
for a, b in (("B. partial credit (4 points)", "A. best move only"), ("B. partial credit (4 points)", "his rating alone (the bar to beat)"),
             ("B. partial credit (4 points)", "C. average loss"), ("B (4) + how often ahead or level", "B. partial credit (4 points)"), ("Chess.com's own T1 + C", "Chess.com's own T1")):
    ea, eb = (y - held_out(versions[k], y, np.arange(len(t))) for k in (a, b))
    lo, hi = np.percentile(((eb[i] ** 2).sum(1) - (ea[i] ** 2).sum(1)) / var, [2.5, 97.5])
    print(f"  {a} over {b}: {((eb**2).sum() - (ea**2).sum()) / ((y - y.mean()) ** 2).sum():+.0%} ({lo:+.0%} to {hi:+.0%})")
