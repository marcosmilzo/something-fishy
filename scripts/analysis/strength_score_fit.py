"""What does Chess.com's Strength Score measure? Tests on the 75 over-the-board events in the Niemann report (page 52).

    uv run --script scripts/analysis/niemann_events_ocr.py      # first, creates data/analysis/niemann/events.csv
    uv run python scripts/analysis/strength_score_fit.py

One player, classical games only: this shows how the score behaves here, not its formula.
"""

import numpy as np
import polars as pl

d = pl.read_csv("data/analysis/niemann/events.csv")
y = d["event_strength"].to_numpy()
rng = np.random.default_rng(0)


def fit(cols, target=y):
    x = np.column_stack([np.ones(len(d)), *[d[c].to_numpy() for c in cols]])
    coef, *_ = np.linalg.lstsq(x, target, rcond=None)
    hat = np.diag(x @ np.linalg.pinv(x))
    out = (target - x @ coef) / (1 - hat)  # leave-one-out errors
    return coef, 1 - (out**2).sum() / ((target - target.mean()) ** 2).sum(), np.sqrt((out**2).mean())


print(f"{len(d)} events, {int(d['games'].sum())} games; event strength {y.min()} to {y.max()}, mean {y.mean():.1f}, sd {y.std(ddof=1):.1f}\n")
print("How well is an event's Strength Score predicted (leave-one-out)?")
for name, cols in {
    "engine first-choice match (T1)": ["t1"],
    "win rate": ["win_rate"],
    "opponents' rating": ["opp_elo"],
    "own rating": ["elo"],
    "share of moves while ahead / level": ["advantage", "even"],
    "T1 + ahead / level": ["t1", "advantage", "even"],
    "T1 + ahead / level + own rating": ["t1", "advantage", "even", "elo"],
}.items():
    coef, r2, err = fit(cols)
    print(f"  {name:<36} R2 {r2:5.2f}   typical error {err:4.1f}   coefficients {np.round(coef[1:], 3)}")

coef, *_ = fit(["t1"])
boot = []
for _ in range(2000):
    i = rng.integers(0, len(d), len(d))
    b = np.polyfit(d["t1"].to_numpy()[i], y[i], 1)
    boot.append([b[0], np.polyval(b, 100)])
lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
print(f"\nOne more point of T1 = {coef[1]:.2f} points of strength ({lo[0]:.2f} to {hi[0]:.2f})")
print(f"Straight line extended to T1 = 100%: {coef[0] + 100 * coef[1]:.0f} ({lo[1]:.0f} to {hi[1]:.0f}); far outside the data")

over = d["overperformance"].to_numpy()
elo_slope = np.polyfit(d["elo"].to_numpy(), d["strength_at_time"].to_numpy(), 1)[0]
print(f"\nEvent score minus the player's usual score: mean {over.mean():.2f}, sd {over.std(ddof=1):.2f} over {d['games'].mean():.1f} games on average")
print(f"100 rating points = {100 * elo_slope:.1f} strength points for this player, so one sd = {over.std(ddof=1) / elo_slope:.0f} rating points")
print(f"Largest: {np.sort(over)[::-1][:3]}; {((over / over.std(ddof=1)) > 2).sum()} events above 2 sd")
n = len(over)
sims = rng.normal(0, over.std(ddof=1), (20000, n)).max(1)
print(f"Best of {n} purely random events with this spread: typically {np.median(sims):.1f} (95%: {np.percentile(sims, 2.5):.1f} to {np.percentile(sims, 97.5):.1f})")
moves = d["games"].to_numpy() * 30  # assumption: about 30 counted moves per game
noise = coef[1] * 100 * np.sqrt(0.56 * 0.44 / moves).mean()
print(f"Pure luck in T1 alone (assuming 30 counted moves per game) would give an sd of {noise:.1f}")

# Table 2 of the report (page 9-10): grandmasters who confessed, Niemann excluded
gm = np.array([(2640, 103.27), (2511, 98.05), (2543, 95.421), (2686, 94.69), (2656, 94.64), (2530, 93.14), (2406, 93.14), (2685, 92.81),
               (2651, 92.19), (2591, 92.06), (2523, 91.17), (2580, 90.58), (2646, 89.53), (2548, 88.05), (2451, 86.28), (2616, 85.58),
               (2602, 84.69), (2504, 83.59), (2508, 81.06), (2523, 78.48), (2651, 78.27), (2508, 77.38), (2552, 77.11), (2551, 69.91)])
print(f"\nConfessed grandmasters: {len(gm)}, scores {gm[:, 1].min():.1f} to {gm[:, 1].max():.1f}, median {np.median(gm[:, 1]):.1f}; "
      f"{(gm[:, 1] < 90).sum()} below 90; correlation with rating {np.corrcoef(gm.T)[0, 1]:.2f}")
# Table 1: online games in which cheating was "likely" (event, score, games, likely)
t1 = np.array([(74.04, 9), (78.84, 10), (79.94, 12), (70.96, 14), (74.13, 10), (85.59, 16), (77.2, 8), (76.93, 7), (73.25, 10), (62.87, 6), (77.04, 10)])
print(f"Table 1: {int(t1[:, 1].sum())} games marked as likely cheated, in 11 sets scoring {t1[:, 0].min()} to {t1[:, 0].max()}")
