"""Does the contrast leave honest players alone who are simply much stronger than their account? With real people instead of a simulated one.

    uv run python scripts/analysis/understated_rating.py prepare          # positions with both ratings 400 points lower, for Maia-3
    then, locked in: maia3_predict.py on data/analysis/understated/SET_positions.parquet, and allie_blitz.py --set SET --lower 400 (SET = strong, blitz)
    uv run python scripts/analysis/understated_rating.py | tee data/analysis/understated/result.txt

Follows selective_cheater.py, where a player 400 points stronger was simulated with Maia-3: "all moves" flagged 83% of them (Allie), the contrast 10%.
Here: real trusted Lichess players, one blitz game each, shown to the models with both ratings 400 points too low, as if they played on a low account.
381 players from 2400 up (strong_positions.py) and those of the blitz set from 1200 up, in four groups by true rating. Shown ratings stay below 2400.

Three scores, line and "normal contrast" as in selective_cheater.py, question B (compared with other honest players who really have the shown rating).
Everybody has one game only, so an account of 10, 20 or 50 games is put together from single games of different players of nearly the same true rating
(the nearest 80). Such an account is an average person without personal habits: the share above the line says what happens to a typical strong
player, and hides that some persons differ more. So the average contrast per game is shown too, next to the selective cheaters of the pilot.
Control: the same accounts at their true rating (the reference players themselves), which should stay at 1%.

Reading, fixed before the run (2026-12-27): group from 2400 up, 50 games, contrast. It "leaves them alone" if at most 10% are above the line, with Allie
and with Maia-3 (the same limit as before). Both -> the contrast can be trusted for this; one -> only with that model; none -> it cannot tell them apart.
Everything else is a side result. 95% ranges: strong players drawn again 200 times (line kept).
Limits: 400 points only; the opponents were as strong as the player, on a real low account they would be weaker; blitz.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl
from correction_blitz import KEYS, D
from dated_pilot_evidence import score_b
from selective_cheater import SCORES, TOP, per_game, rank_in_game

from fishy.models.correction import Options, blitz_chances
from fishy.models.human_evidence import evidence_of_all

OUT, LOWER, GROUPS = Path("data/analysis/understated"), 400, [(1200, 1600), (1600, 2000), (2000, 2400), (2400, 2800)]
ACCOUNTS, NEAREST, LENGTHS, REDRAWS = 2000, 80, (10, 20, 50), 200


def positions(name: str, model: str, lower: int) -> pl.DataFrame:
    d = pl.read_parquet(D / f"{name}.parquet")
    if lower:
        d = d.filter(pl.col("elo") >= 1200)
    if model == "maia3":
        chance = pl.read_parquet(OUT / f"{name}_maia3.parquet") if lower else pl.read_parquet(D / f"human/{name}_maia3.parquet")
        same = pl.read_parquet(OUT / f"{name}_positions.parquet") if lower else pl.read_parquet(D / f"human/{name}_positions.parquet")
        assert len(d) == len(chance) and (d["game"] == same["game"]).all() and (d["ply"] == same["ply"]).all()
        d = d.with_columns(chance["maia3"])
    else:
        n = len(d)
        d = d.join(pl.read_parquet(f"data/analysis/allie/{name}{f'_minus{lower}' if lower else ''}.parquet").select(*KEYS, "allie"), on=KEYS, how="inner")
        assert len(d) == n
    n = len(d)
    d = d.join(pl.read_parquet(D / f"{name}_values_300000.parquet").unique(["fen", "played"]), on=["fen", "played"], how="inner")
    assert len(d) == n
    return d.filter(pl.col("values").list.first().abs() <= 600).with_columns(shown=pl.col("elo") - lower).select(*KEYS, "elo", "shown", "clock_before", "played", "moves", "values", model)


def games(job):
    """The three scores per game (sums, units), with the true and the shown rating."""
    model, lower = job
    d = pl.concat([positions(n, model, lower) for n in ("blitz", "strong")]).filter(pl.col("shown") < 2400, pl.col("elo") < 2800).sort(KEYS)
    o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["shown"].to_numpy(), d["clock_before"].to_numpy(), d["played"].to_list())
    chance = blitz_chances(o, model)
    gid = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    open_ = np.ones(len(d), bool)
    high = rank_in_game(o.stakes(chance), gid, open_) < TOP
    g = d.group_by("player", "game", maintain_order=True).agg(pl.col("elo").first(), pl.col("shown").first())
    e = evidence_of_all(o, chance)[o.played]
    return per_game(e, high, open_, gid, len(g)), g["elo"].to_numpy(), g["shown"].to_numpy(), e, high, gid


def prepare():
    OUT.mkdir(exist_ok=True)
    for name in ("strong", "blitz"):
        d = pl.read_parquet(D / f"human/{name}_positions.parquet").filter(pl.col("elo") >= 1200).with_columns(pl.col("elo", "opp_elo") - LOWER)
        d.write_parquet(OUT / f"{name}_positions.parquet")
        print(f"{name}: {len(d)} positions, shown ratings {d['elo'].min()} to {d['elo'].max()}")


def main():
    rng = np.random.default_rng(0)
    jobs = [("allie", 0), ("allie", LOWER), ("maia3", 0), ("maia3", LOWER)]
    with ProcessPoolExecutor(4) as pool:
        data = dict(zip(jobs, pool.map(games, jobs), strict=True))
    for model in ("allie", "maia3"):
        ref, _, ref_elo, *_ = data[model, 0]
        low, true, shown, *_ = data[model, LOWER]
        gap, used = ref["contrast"]
        fit = np.polyfit(ref_elo[used > 0], gap[0][used > 0], 1)

        def centred(scores, elo, fit=fit):
            s, n = scores["contrast"]
            return scores | {"contrast": (np.where(n > 0, s - np.polyval(fit, elo), 0), n)}

        ref, low = centred(ref, ref_elo), centred(low, shown)
        spread = {k: [np.sqrt(np.var(r[n > 0] - n[n > 0] * r.sum() / n.sum()) / n[n > 0].mean()) for r in s] for k, (s, n) in ref.items()}

        def account(scores, elo, targets, length, name, pool=None, spread=spread):
            """Scores of made-up accounts: ``length`` games from the players whose ``elo`` is nearest to each target."""
            pool = np.arange(len(elo)) if pool is None else pool
            near = np.argsort(np.abs(elo[pool][None] - targets[:, None]) + rng.random((len(targets), len(pool))) / 10, 1)[:, :NEAREST]
            pick = pool[near[np.arange(len(targets))[:, None], rng.integers(0, near.shape[1], (len(targets), length))]]
            s, n = scores[name]
            return score_b("credit" if name == "contrast" else "evidence", s[:, pick], n[pick], spread[name])

        print(f"\n# {model}: {len(ref_elo)} reference games, {len(true)} games shown {LOWER} points too low")
        print("| True rating | Shown | Players | Contrast per game, above normal | Evidence per move, all moves |\n|---|---|---:|---:|---:|")
        for a, b in GROUPS:
            i = np.flatnonzero((true >= a) & (true < b))
            draw = i[rng.integers(0, len(i), (4000, len(i)))]
            s, n = low["contrast"]
            c = s[0][draw].sum(1) / n[draw].sum(1)
            t, m = low["all moves"]
            v = t[1][draw].sum(1) / m[draw].sum(1)
            print(f"| {a}-{b - 1} | {a - LOWER}-{b - 1 - LOWER} | {len(i)} | {s[0][i].sum() / n[i].sum():+.3f} ({np.percentile(c, 2.5):+.3f} to {np.percentile(c, 97.5):+.3f}) | {t[1][i].sum() / m[i].sum():+.3f} ({np.percentile(v, 2.5):+.3f} to {np.percentile(v, 97.5):+.3f}) |")
        t, m = ref["all moves"]
        print(f"| reference, really at the shown rating | | {len(ref_elo)} | {ref['contrast'][0].sum() / ref['contrast'][1].sum():+.3f} | {t[1].sum() / m.sum():+.3f} |")
        print("\nAccounts above the 1% line (%)\n| True rating | Games | " + " | ".join(SCORES) + " |\n|---|---:|" + "---:|" * len(SCORES))
        for a, b in GROUPS:
            i = np.flatnonzero((true >= a) & (true < b))
            for length in LENGTHS:
                cells = []
                for name in SCORES:
                    targets = rng.choice(shown[i], ACCOUNTS)
                    line = np.quantile(account(ref, ref_elo, rng.choice(shown[i], 4 * ACCOUNTS), length, name), 0.99)
                    point = (account(low, shown, targets, length, name, i) > line).mean()
                    again = [(account(low, shown, targets[:300], length, name, rng.choice(i, len(i))) > line).mean() for _ in range(REDRAWS)]
                    cells.append(f"{100 * point:.0f} ({100 * np.percentile(again, 2.5):.0f} to {100 * np.percentile(again, 97.5):.0f})")
                    if (a, length, name) == (2400, 50, "contrast"):
                        verdict = f"Reading, {model}: contrast flags {cells[-1]}% from 2400 up after 50 games; at most 10 allowed -> {'left alone' if point <= 0.10 else 'NOT left alone'}"
                print(f"| {a}-{b - 1} | {length} | " + " | ".join(cells) + " |", flush=True)
        print("\n" + verdict)


if __name__ == "__main__":
    prepare() if sys.argv[1:] == ["prepare"] else main()
