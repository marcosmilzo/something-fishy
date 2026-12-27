"""Does the correction layer make the human models right for honest blitz players of every rating? docs/correction-layer.md

    uv run python scripts/analysis/correction_blitz.py choose                  # looks at the fitting players only; saves the layers
    uv run python scripts/analysis/correction_blitz.py test | tee data/analysis/correction/blitz.txt     # the test players

Same games for both: 1,656 trusted Lichess players, one blitz game each (blitz_positions.py), half for fitting, half for testing, by player.
Positions already decided (more than 6 pawns) are left out, as everywhere. ``choose`` picks the form of the layer and how strongly it is held back
by the log loss on left-out fitting players (five groups), and fits it on all of them.

Reading, fixed before the test players were looked at (2026-12-27). Real / expected, 1.00 = right; 95% ranges, whole players drawn again 2,000 times.
Two main numbers in five rating groups, for each model:
  find    how often he plays the engine's first choice
  lose    winning chance lost at hard moments (stakes of 5 points or more, by the corrected model itself)
"Done" (docs/correction-layer.md): 1.00 inside the range in every rating group. With 10 ranges per model, about one miss every second model is luck
even for a perfect layer, so a miss is shown and named, not explained away. A range wider than 0.80 to 1.25 is "too few players to say".
Losses: a move outside the engine's five counts as the fifth, both in what is expected and in what was really lost.
Side numbers: by clock left, by how likely the model says the best move is ("20% means 20%"), and log loss.

``--strong`` (2026-12-27, written before its result): the same with 381 more trusted players from 2400 up (strong_positions.py), split in the same way.
Layers are saved as blitz_strong_<model>.json, output goes to data/analysis/correction/blitz_strong.txt. Only the group from 2400 up decides, both main
numbers: right as it is -> no correction there; right only when corrected -> the layer is used from 2400 up; neither -> "cannot judge" stays.
The 28 old test players of that group were seen before; they are about one in eight of the new test group.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl

from fishy.models.correction import FORMS, Correction, Options

D, KEYS = Path("data/analysis/detectors"), ["game", "player", "ply"]
SAVE, HARD = Path("models/correction"), 5.0
BANDS = [(800, 1200), (1200, 1600), (1600, 2000), (2000, 2400), (2400, 3000)]
MODELS = ("allie", "maia3")


STRONG = "--strong" in sys.argv
LAYER = "blitz_strong" if STRONG else "blitz"


def load(part: str, name: str = "blitz") -> pl.DataFrame:
    d = pl.read_parquet(D / f"{name}.parquet").with_columns(maia3=pl.read_parquet(D / f"human/{name}_maia3.parquet")["maia3"])
    same = pl.read_parquet(D / f"human/{name}_positions.parquet")
    assert (d["game"] == same["game"]).all()
    assert (d["ply"] == same["ply"]).all()
    n = len(d)
    d = d.join(pl.read_parquet(f"data/analysis/allie/{name}.parquet").select(*KEYS, "allie"), on=KEYS, how="inner")
    d = d.join(pl.read_parquet(D / f"{name}_values_300000.parquet").unique(["fen", "played"]), on=["fen", "played"], how="inner")
    assert len(d) == n
    return d.filter(pl.col("part") == part, pl.col("values").list.first().abs() <= 600).sort(KEYS)


def everybody(part: str) -> pl.DataFrame:
    return pl.concat([load(part), load(part, "strong")]).sort(KEYS) if STRONG else load(part)


def options(d: pl.DataFrame, model: str) -> Options:
    return Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock_before"].to_numpy(), d["played"].to_list())


def log_loss(o: Options, chance: np.ndarray) -> np.ndarray:
    return -np.log(np.maximum(chance[o.played], 1e-6))


def left_out(job) -> float:
    o, fold, form, pull = job
    loss = np.empty(len(fold))
    for k in range(5):
        out = o.take(fold == k)
        loss[fold == k] = log_loss(out, Correction(form, pull).fit(o.take(fold != k)).chances(out))
    return loss.mean()


def choose() -> None:
    d = everybody("fit")
    people = d["player"].unique().sort().to_numpy()
    fold = dict(zip(people, np.random.default_rng(0).permutation(len(people)) % 5, strict=True))
    fold = np.array([fold[p] for p in d["player"]])
    print(f"fitting players only: {len(people)}, {len(d)} positions")
    for model in MODELS:
        o = options(d, model)
        print(f"\n{model}: log loss on left-out fitting players; uncorrected {log_loss(o, o.chance).mean():.4f}")
        results = {}
        tries = [(form, pull) for form in FORMS for pull in (1, 10, 100)]
        with ProcessPoolExecutor(6) as pool:
            for t, value in zip(tries, pool.map(left_out, [(o, fold, *t) for t in tries]), strict=True):
                results[t] = value
        for form in FORMS:
            print(f"  {form}: " + ", ".join(f"pull {p}: {results[form, p]:.4f}" for p in (1, 10, 100)), flush=True)
        form, pull = min(results, key=results.get)
        Correction(form, pull).fit(o).save(SAVE / f"{LAYER}_{model}.json", model=model, fitted_on=f"{LAYER}, part fit", positions=len(d), players=len(people))
        print(f"  chosen: {form}, pull {pull}")


def ratio(real, want, who, draws) -> tuple[float, float, float]:
    """Real / expected with its range; ``who``: number of the player of each row; ``draws``: how often each player is drawn, per repetition."""
    r, w = np.bincount(who, real, draws.shape[1]), np.bincount(who, want, draws.shape[1])
    b = (draws @ r) / np.maximum(draws @ w, 1e-9)
    return r.sum() / w.sum(), *np.percentile(b, [2.5, 97.5])


def cell(r) -> str:
    x, lo, hi = r
    return f"{x:.2f} ({lo:.2f} to {hi:.2f})" + (" ?" if lo < 0.8 or hi > 1.25 else "" if lo <= 1 <= hi else " **miss**")


def test() -> None:
    d, rng = everybody("test"), np.random.default_rng(0)
    who = d["player"].rank("dense").to_numpy().astype(int) - 1
    n = who.max() + 1
    draws = rng.multinomial(n, np.ones(n) / n, 2000).astype(float)
    elo, clock = d["elo"].to_numpy(), d["clock_before"].to_numpy()
    print(f"test players: {n}, {len(d)} positions; '?' = range too wide to say, 'miss' = 1.00 outside the range")
    for model in MODELS:
        o = options(d, model)
        new = Correction.load(SAVE / f"{LAYER}_{model}.json").chances(o)
        found, lost = o.first[o.played], o.cost[o.played]
        versions = {"as it is": o.chance, "corrected": new}
        loss = {k: log_loss(o, v) for k, v in versions.items()}
        gain = loss["as it is"] - loss["corrected"]
        b = (draws @ np.bincount(who, gain, n)) / (draws @ np.bincount(who, minlength=n))
        print(f"\n## {model}\nlog loss {loss['as it is'].mean():.4f} -> {loss['corrected'].mean():.4f}, better by {gain.mean():.4f} ({np.percentile(b, 2.5):.4f} to {np.percentile(b, 97.5):.4f})")
        print("\n| Rating | Find, as it is | Find, corrected | Lose at hard moments, as it is | Lose, corrected | Hard moments |\n|---|---:|---:|---:|---:|---:|")
        misses = 0
        for lo, hi in BANDS:
            band, row = (elo >= lo) & (elo < hi), []
            for v in versions.values():
                row.append(cell(ratio(found[band], o.add(v * o.first)[band], who[band], draws)))
            for v in versions.values():
                s = o.stakes(v)
                h = band & (s >= HARD)
                row.append(cell(ratio(lost[h], s[h], who[h], draws)))
            misses += ("miss" in row[1]) + ("miss" in row[3])
            print(f"| {lo}-{hi - 1} | " + " | ".join(row) + f" | {h.sum()} |")
        print(f"corrected: {misses} of 10 main ranges miss 1.00")
        print("\n| Clock left (s) | Find, as it is | Find, corrected | Lose at hard moments, as it is | Lose, corrected | Positions |\n|---|---:|---:|---:|---:|---:|")
        for lo, hi in ((0, 15), (15, 30), (30, 60), (60, 120), (120, 1000)):
            band = (clock >= lo) & (clock < hi)
            row = [cell(ratio(found[band], o.add(v * o.first)[band], who[band], draws)) for v in versions.values()]
            for v in versions.values():
                s = o.stakes(v)
                h = band & (s >= HARD)
                row.append(cell(ratio(lost[h], s[h], who[h], draws)))
            print(f"| {lo}-{hi} | " + " | ".join(row) + f" | {band.sum()} |")
        print("\n| Model's chance of the best move | As it is: said / real | Corrected: said / real, range | Positions, corrected |\n|---|---:|---:|---:|")
        for lo, hi in ((0, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)):
            parts = []
            for v in versions.values():
                p = o.add(v * o.first)
                i = (p >= lo) & (p < hi)
                _, a, c = ratio(found[i], p[i], who[i], draws)
                parts.append(f"{p[i].mean():.1%} / {found[i].mean():.1%}" + (f" ({a * p[i].mean():.1%} to {c * p[i].mean():.1%})" if v is new else ""))
            print(f"| {lo:.0%} to {min(hi, 1):.0%} | {parts[0]} | {parts[1]} | {i.sum()} |")


if __name__ == "__main__":
    {"choose": choose, "test": test}[sys.argv[1]]()
