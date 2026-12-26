"""How much does an honest player change from month to month, and after how many helped games would we see a change?

    uv run python scripts/analysis/dated_pilot_change.py | tee data/analysis/dated_pilot/change.txt       # --trial while searches still run
    ... --planted 0.05      adds a made-up monthly change of that size: does part 1 find it?

28 trusted players, 10 blitz games in each of 10 months. Three measures per move, each compared with what is expected in that position:
  credit above expected   partial credit minus what honest blitz players of that rating earn in such a position (model fitted on the
                          blitz set, other players, with the rating at that moment)
  first choice vs Allie   played the engine's first choice (1 or 0) minus the chance Allie gives that move; same with Maia-3 next to it.
                          No correction layer yet, so its level means nothing; only a player's change over time is used.

Part 1, change: are two games of the same player more alike when played on the same day, or in the same month, than in different months?
The likeness (covariance) is given as a typical size: how far a player's level moves for that reason, in the units of the measure.
95% ranges from drawing the players again 4,000 times.
Reading, fixed before the run (2026-12-26), for the month: whole range above 0 -> honest players do change by month, and a detector must allow for it;
whole range below the luck of a month's 10 games -> any monthly change is smaller than luck; both can be true; neither -> not settled.

Part 2, detection: from a chosen game on, a share of the moves is replaced by one of the engine's five that costs at most 3 points of winning chance.
Score: largest rise after any moment, compared with the player's own games before it; all moments are tried, so the search is paid for.
Line: 1% of honest players, from the same games in shuffled order. Check: how many of the 28 real, unshuffled players cross it.
Limits: made-up help spread at random, ratings do not rise with it, only the comparison with the own past; 28 players cannot check 1% directly.
"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingRegressor

D, P, KEYS, RATE, VARIED = "data/analysis/detectors", Path("data/analysis/dated_pilot"), ["game", "player", "ply"], 4, 3
TRIAL, SHUFFLES, DRAWS = "--trial" in sys.argv, 400, 20
PLANTED = float(sys.argv[sys.argv.index("--planted") + 1]) if "--planted" in sys.argv else 0
MODELS = {"allie": "first choice vs Allie", "maia3": "first choice vs Maia-3"}
if TRIAL:  # Allie finishes last
    del MODELS["allie"]
rng = np.random.default_rng(0)


def wp(cp):
    return 100 / (1 + np.exp(-0.00368208 * np.asarray(cp, float)))


def credit(top, cp):
    return np.exp(-np.maximum(0, wp(top) - wp(cp)) / RATE)


def features(d):
    """Rating, how good the position is, what the other four moves cost, number of legal moves (as in strength_score_detector.py)."""
    w = wp(np.array([list(v) + [-1000] * (5 - len(v)) for v in d["values"]], float))
    return np.c_[d["elo"].to_numpy(), w[:, 0], np.maximum(0, w[:, :1] - w[:, 1:]), d["n_legal"].to_numpy()]


def with_values(name):
    d = pl.read_parquet(f"{D}/{name}.parquet").drop("values", "best", "rank", "played_cp", "moves", strict=False)
    out = d.join(pl.read_parquet(f"{D}/{name}_values_300000.parquet"), on=["fen", "played"], how="left", maintain_order="left")
    missing = out["values"].null_count()
    print(f"{name}: {len(out)} decisions, {missing} without engine values")
    if missing and not TRIAL:
        raise SystemExit("engine search not complete")
    return out.drop_nulls("values")


blitz, d = with_values("blitz"), with_values("pilot")
assert not set(blitz["player"].str.to_lowercase()) & set(d["player"].str.to_lowercase()), "the model must not have seen the pilot players"
for name in MODELS:
    m = pl.concat([pl.read_parquet(f, columns=[*KEYS, name]) for f in sorted((P / name).glob("part_*.parquet"))])
    n = len(d)
    d = d.join(m, on=KEYS, how="inner", maintain_order="left")
    print(f"{name}: {len(d)} of {n}")
    if len(d) != n and not TRIAL:
        raise SystemExit(f"{name} not complete")
order = pl.read_parquet(P / "games.parquet").select("game", "date", "time")
d = d.join(order, on="game", maintain_order="left").sort("player", "date", "time", "game", "ply")

top = d["values"].list.first().to_numpy()
fit = HistGradientBoostingRegressor(max_iter=150, learning_rate=0.05, min_samples_leaf=60, random_state=0)
fit.fit(features(blitz), credit(blitz["values"].list.first().to_numpy(), blitz["played_cp"].to_numpy()))
expected = {"credit above expected": fit.predict(features(d))}
best = d["moves"].list.first().to_list()
for name, label in MODELS.items():
    expected[label] = np.array([json.loads(p).get(b, 0.0) for p, b in zip(d[name], best, strict=True)])


def measure(hit, cp):
    c = credit(top, cp)
    return {k: (c if k.startswith("credit") else hit) - e for k, e in expected.items()}


honest = measure((d["played"] == d["moves"].list.first()).to_numpy().astype(float), d["played_cp"].to_numpy())
g = d.group_by("player", "game", maintain_order=True).agg(pl.col("month").first(), pl.col("date").first(), pl.len())
gid = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
size, who = g["len"].to_numpy().astype(float), g["player"].to_numpy()
players = list(dict.fromkeys(who))
month = np.array([int(m[5:]) for m in g["month"]])
if PLANTED:
    shift = {k: rng.normal(0, PLANTED) for k in g.select("player", "month").unique(maintain_order=True).iter_rows()}
    extra = np.array([shift[k] for k in g.select("player", "month").iter_rows()])[gid]
    honest = {k: x + extra for k, x in honest.items()}
print(f"\n{len(players)} players, {len(g)} games, {len(d)} moves\n\n## 1. Does an honest player change?")
print("| Measure | One game, luck and form | A month's 10 games, luck | Same day, beyond the month | Same month, beyond other months |\n|---|---:|---:|---:|---:|")


def likeness(x):
    """Per player: weighted sums of products of two games' departures from the player's level, for three kinds of pairs."""
    s, out = np.bincount(gid, x), []
    for p in players:
        i = np.flatnonzero(who == p)
        r, n, day = s[i] - size[i] * s[i].sum() / size[i].sum(), size[i], g["date"].to_numpy()[i]
        a, b = np.triu_indices(len(i), 1)
        kind = np.where(day[a] == day[b], 0, np.where(month[i][a] == month[i][b], 1, 2))
        gap = np.abs(month[i][a] - month[i][b])
        out.append([[(r[a] * r[b])[k].sum(), (n[a] * n[b])[k].sum()] for k in [kind == 0, kind == 1, kind == 2, *[gap == j for j in range(1, 10)]]]
                   + [[(r**2).sum(), (n**2).sum()]])
    return np.array(out)


def root(v):
    """Typical size from a covariance; a negative one (pure luck) keeps its sign."""
    return np.sign(v) * np.sqrt(np.abs(v))


drawn = rng.integers(0, len(players), (4000, len(players)))
gaps = {}
for label, x in honest.items():
    q = likeness(x)

    def cov(q=q, i=slice(None)):
        t = q[i].sum(0)
        return t[:, 0] / np.maximum(t[:, 1], 1)

    point, draws = cov(), np.array([cov(i=i) for i in drawn])
    luck = np.sqrt(point[-1] / 10)
    cells = []
    for a, b in ((0, 1), (1, 2)):
        lo, hi = np.percentile(root(draws[:, a] - draws[:, b]), [2.5, 97.5])
        cells.append(f"{root(point[a] - point[b]):+.3f} ({lo:+.3f} to {hi:+.3f})")
    said = [t for t, yes in (("honest players change by month", lo > 0), ("monthly change smaller than luck", hi < luck)) if yes]
    print(f"| {label} | {np.sqrt(point[-1]):.3f} | {luck:.3f} | {cells[0]} | {cells[1]} -> {'; '.join(said) or 'not settled'} |")
    gaps[label] = point[3:-1]
print("\nLikeness of two games by months between them (covariance x 10,000; falling = slow drift):")
for label, v in gaps.items():
    print(f"  {label}: " + "  ".join(f"{k + 1}: {10000 * c:+.1f}" for k, c in enumerate(v)))
print("\nOne player's months apart from his own level, typical size: " + "; ".join(
    f"{label} {np.sqrt(np.mean([(np.average(np.bincount(gid, x)[i] / size[i], weights=size[i]) - np.average((np.bincount(gid, x) / size)[who == p], weights=size[who == p])) ** 2 for p in players for m in sorted(set(month)) if len(i := np.flatnonzero((who == p) & (month == m)))])):.3f}"
    for label, x in honest.items()))

print("\n## 2. After how many helped games is a change seen? (1% of honest players flagged)")
MIN_BEFORE, MIN_AFTER = 20, 5


def rise(s, n, spread):
    """Largest rise after any moment. s, n: (versions, games) sums and moves per game, in order of time."""
    a, m = np.cumsum(s, 1), np.cumsum(n, 1)
    c = np.arange(MIN_BEFORE, s.shape[1] - MIN_AFTER + 1) - 1
    before, after, nb, na = a[:, c], a[:, -1:] - a[:, c], m[:, c], m[:, -1:] - m[:, c]
    nb, na = np.maximum(nb, 1), np.maximum(na, 1)
    return ((after / na - before / nb) / (spread * np.sqrt(1 / na + 1 / nb))).max(1)


index = [i for p in players if len(i := np.flatnonzero(who == p)) >= MIN_BEFORE + MIN_AFTER]
lines = {}
for label, x in honest.items():
    s, spread = np.bincount(gid, x), x.std()
    null = []
    for i in index:
        o = np.argsort(rng.random((SHUFFLES, len(i))), 1)
        null.append(rise(s[i][o], size[i][o], spread))
    cut = np.quantile(np.concatenate(null), 0.99)
    real = [float(rise(s[i][None], size[i][None], spread)[0]) for i in index]
    lines[label] = (spread, cut)
    print(f"  {label}: line {cut:.2f}; honest players in real order above it: {sum(r > cut for r in real)} of {len(real)} (0.3 expected), highest {max(real):.2f}")
table = [dict(zip(m, v, strict=True)) for m, v in zip(d["moves"], d["values"], strict=True)]
near = [[m for m, v in t.items() if wp(max(t[b], v)) - wp(v) <= VARIED] for t, b in zip(table, best, strict=True)]
hit0, cp0 = (d["played"] == d["moves"].list.first()).to_numpy(), d["played_cp"].to_numpy()
age = np.concatenate([np.arange(k)[::-1] for k in [(who == p).sum() for p in players]])[gid]  # 0 = the player's last game
print("\n| Helped games (the last ones) | Moves helped | " + " | ".join(honest) + " |\n|---:|---:|" + "---:|" * len(honest))
for games in (5, 10, 20, 30, 50):
    for share in (0.1, 0.25, 0.5):
        seen = {k: np.zeros((DRAWS, len(index))) for k in honest}
        for j in range(DRAWS):
            use = (rng.random(len(d)) < share) & (age < games)
            pick = [n[int(r * len(n))] for n, r in zip(near, rng.random(len(d)), strict=True)]
            hit = np.where(use, [p == b for p, b in zip(pick, best, strict=True)], hit0).astype(float)
            cp = np.where(use, [t[p] for t, p in zip(table, pick, strict=True)], cp0)
            for label, x in measure(hit, cp).items():
                s = np.bincount(gid, x)
                seen[label][j] = [rise(s[i][None], size[i][None], lines[label][0])[0] > lines[label][1] for i in index]
        cells = []
        for v in seen.values():
            per = v.mean(0)
            lo, hi = np.percentile(per[rng.integers(0, len(per), (4000, len(per)))].mean(1), [2.5, 97.5])
            cells.append(f"{per.mean():.0%} ({lo:.0%}-{hi:.0%})")
        print(f"| {games} | {share:.0%} | " + " | ".join(cells) + " |")
