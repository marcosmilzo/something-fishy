"""Can a correction of its own make Allie and Maia-3 fit strong titled players in Titled Tuesday? docs/correction-layer.md

    uv run python scripts/analysis/titled_tuesday_correction.py choose                                                            # the games for the test
    uv run python scripts/analysis/titled_tuesday_correction.py fit | tee data/analysis/titled_tuesday/correction_fit.txt         # looks at the fitting players only
    sh scripts/locked_run.sh data/analysis/titled_tuesday .venv/bin/python scripts/analysis/titled_tuesday_correction.py allie    # then maia3
    caffeinate -i nice -n 5 uv run python scripts/analysis/titled_tuesday_correction.py engine
    uv run python scripts/analysis/titled_tuesday_correction.py test | tee data/analysis/titled_tuesday/correction.txt

Only for titled players in 5-minute events like these (the owner, 2026-12-28): it says nothing about ordinary Chess.com players, other time controls or casual games.
How: a second layer of the same kind (src/fishy/models/correction.py) on top of blitz_chances(), the correction learned on Lichess. It is pulled towards changing
nothing. The Lichess layer treats everybody from 2600 up alike; this one uses the Chess.com rating, 2000 to 3800, by moving it down 1200 points. The models are asked
with the rating as it is. Form and pull are chosen by the log loss on left-out fitting players (five groups); if none beats the Lichess layer alone, nothing is added.
FIT: the players of titled_tuesday_check.py with the games computed there: all of them below 3200; from 3200 up only the 39 of its TUNE half.
TEST, games used nowhere before: below 3200 new players, at most 120 per group, two games each (three from 3000 to 3199); from 3200 up the 39 players of the TEST half
with ten unused games each. There are no other players from 3200 up: their old games were looked at in the first check, but nothing was ever fitted on them.

Reading, fixed before the fit and before any test game was computed (2026-12-28). As in the first check, every rating group is judged alone:
  1. Real / expected (1.00 = right, 95% range, players drawn again 2,000 times), find = plays the engine's first choice, lose = winning chance lost at hard moments
     (stakes of 5 points or more). A model PASSES in a group if 1.00 is inside both ranges and both ranges lie within 0.80 to 1.25, with at least 15 players.
  2. Both models pass -> our score may be tested on titled players of this group in these events. One -> not settled. None -> it judges nobody there.
  3. The fit is not repeated after looking at the test. A miss is named, not explained away; with 20 ranges about one is luck even if all is right.
  Above 1.00 for "find" is the dangerous direction: honest players would look suspicious.
Limits: Proctor makes honest play likely, not certain, and the layer learns whatever these players do; few players from 3200 up.
"""

import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import polars as pl
import titled_tuesday_check as check
from correction_blitz import HARD, SAVE, left_out, log_loss, ratio
from honest_set_run import KEYS, positions, save
from titled_tuesday_check import ACCOUNTS, FEW, GROUPS, OUT

from fishy.models.correction import FORMS, Correction, Options, blitz_chances

NEW, MODELS, PULLS, DOWN = OUT / "correction_games.json", ("allie", "maia3"), (1, 10, 100, 1000), 1200
WANTED = ((120, 2), (120, 2), (120, 2), (120, 3), (39, 10))  # players at most and games each, per rating group


def choose() -> None:
    rng, accounts, before, seen = random.Random(20261228), json.loads(ACCOUNTS.read_text()), check.games(), check.events()
    part, used = {g["player"]: g["part"] for g in before}, {g["game"] for g in before}
    names, out, full = sorted(n for n in seen if not accounts[n]["status"].startswith(("closed", "not found"))), [], [0] * len(GROUPS)
    rng.shuffle(names)
    for name in names:
        top = max(g[("white", "black")[s]]["rating"] for g, s in seen[name])
        group = next(i for i, (lo, hi, *_) in enumerate(GROUPS) if lo <= top < hi)
        if full[group] == WANTED[group][0] or part.get(name) != ("test" if group == len(GROUPS) - 1 else None):
            continue
        rng.shuffle(seen[name])
        mine = []
        for g, side in seen[name]:
            r = None if g["url"].rsplit("/", 1)[1] in used else check.row(g, side, name)
            if r is not None:
                mine.append(r | {"group": group})
                used.add(r["game"])
            if len(mine) == WANTED[group][1]:
                break
        out += mine
        full[group] += bool(mine)
    assert len({g["game"] for g in out}) == len(out)
    NEW.write_text(json.dumps(out))
    print(f"{len(out)} new games; players per group: {dict(zip([g[4] for g in GROUPS], full, strict=True))}; games per group: {np.bincount([g['group'] for g in out]).tolist()}")


def human(model: str) -> None:
    start, gs = time.time(), json.loads(NEW.read_text())
    if model == "allie":
        import torch
        from allie_predict import WEIGHTS, read, reference

        ref = reference.Engine(WEIGHTS, device="cpu").ref
        torch.set_num_threads(4)
        d = pl.DataFrame([r for g in gs for r in read(ref, g)]).select(*KEYS, "allie")
    else:
        from maia3_predict import predict

        d = positions(gs)
        d = d.select(KEYS).with_columns(maia3=pl.Series([json.dumps(p) for p in predict(d.to_dicts(), "mps")]))
    save(d, OUT / f"correction_{model}.parquet")
    print(f"{model}: {len(d)} rows, {time.time() - start:.0f} s")


def data(engine: str, human_file: str, gs: list[dict]) -> pl.DataFrame:
    """Open positions with the answers of both models and the rating group."""
    d = pl.read_parquet(OUT / engine).filter(pl.col("values").list.first().abs() <= 600)
    n = len(d)
    for m in MODELS:
        d = d.join(pl.read_parquet(OUT / human_file.format(m)).select(*KEYS, m), on=KEYS, how="inner", maintain_order="left")
    assert len(d) == n
    group = {(g["game"], g["player"]): g["group"] for g in gs}
    return d.with_columns(group=pl.Series([group[k] for k in d.select("game", "player").rows()]))


def options(d: pl.DataFrame, model: str) -> tuple[Options, np.ndarray]:
    """Positions with the chances of the Lichess correction in place of the model's own, on the Chess.com rating scale; and those chances."""
    o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
    before = blitz_chances(o, model)
    o.chance, o.rating = before, o.rating - DOWN
    return o, before


def fit() -> None:
    gs = [g for g in check.games() if g["group"] < len(GROUPS) - 1 or g["part"] == "tune"]
    mine = {(g["game"], g["player"]) for g in gs}
    d = data("engine.parquet", "{}_0.parquet", check.games())
    d = d.filter(pl.Series([k in mine for k in d.select("game", "player").rows()]))
    people = d["player"].unique().sort().to_list()
    fold = dict(zip(people, np.random.default_rng(0).permutation(len(people)) % 5, strict=True))
    fold = np.array([fold[p] for p in d["player"]])
    print(f"fitting players only: {len(people)}, {len(d)} positions")
    for model in MODELS:
        o, before = options(d, model)
        tries, none = [(form, pull) for form in FORMS for pull in PULLS], log_loss(o, before).mean()
        with ProcessPoolExecutor(4) as pool:
            results = dict(zip(tries, pool.map(left_out, [(o, fold, *t) for t in tries]), strict=True))
        print(f"\n{model}: log loss on left-out fitting players; Lichess correction alone {none:.4f}")
        for form in FORMS:
            print(f"  {form}: " + ", ".join(f"pull {p}: {results[form, p]:.4f}" for p in PULLS))
        form, pull = min(results, key=results.get)
        if results[form, pull] >= none:
            print("  chosen: nothing added")
            continue
        Correction(form, pull).fit(o).save(SAVE / f"titled_tuesday_{model}.json", model=model, fitted_on="Titled Tuesday, FIT", on_top_of="blitz_chances", rating_moved=-DOWN, positions=len(d), players=len(people))
        print(f"  chosen: {form}, pull {pull}")


def test() -> None:
    d = data("correction_engine.parquet", "correction_{}.parquet", json.loads(NEW.read_text()))
    passed = {}

    def cell(r):
        x, lo, hi = r
        return f"{x:.2f} ({lo:.2f} to {hi:.2f})" + ("" if lo <= 1 <= hi else " **miss**") + (" wide" if lo < 0.8 or hi > 1.25 else "")

    for model in MODELS:
        o, before = options(d, model)
        path = SAVE / f"titled_tuesday_{model}.json"
        after = Correction.load(path).chances(o) if path.exists() else before
        print(f"\n## {model}{'' if path.exists() else ' (nothing added to the Lichess correction)'}\nReal / expected on games used nowhere before\n\n| Rating (Chess.com) | Players | Positions | Find, Lichess correction | Find, new | Lose, Lichess correction | Lose, new | Log loss, before and new | |\n|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for i, (*_, name) in enumerate(GROUPS):
            g = d["group"].to_numpy() == i
            who = np.zeros(len(d), int)
            people, who[g] = np.unique(d["player"].to_numpy()[g], return_inverse=True)
            n = len(people)
            draws = np.random.default_rng(0).multinomial(n, np.ones(n) / n, 2000).astype(float)
            find, lose = [], []
            for chance in (before, after):
                stakes = o.stakes(chance)
                h = g & (stakes >= HARD)
                find.append(ratio(o.first[o.played][g], o.add(chance * o.first)[g], who[g], draws))
                lose.append(ratio(o.cost[o.played][h], stakes[h], who[h], draws))
            passed[model, name] = n >= FEW and all(lo <= 1 <= hi and lo >= 0.8 and hi <= 1.25 for _, lo, hi in (find[1], lose[1]))
            print(f"| {name} | {n} | {g.sum()} | {cell(find[0])} | {cell(find[1])} | {cell(lose[0])} | {cell(lose[1])} | {log_loss(o, before)[g].mean():.4f}, {log_loss(o, after)[g].mean():.4f} | {'PASSES' if passed[model, name] else 'does not pass'} |")
    print("\n**Reading** (titled players in these events only)")
    for *_, name in GROUPS:
        print(f"- {name}: " + ("no model fits", "not settled, only one model fits", "both models fit, our score may be tested here")[sum(passed[m, name] for m in MODELS)])


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "engine":
        check.engine(json.loads(NEW.read_text()), OUT / "correction_engine.parquet")
    else:
        {"choose": choose, "fit": fit, "test": test}.get(what, lambda: human(what))()
