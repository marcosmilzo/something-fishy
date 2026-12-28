"""Does our player score work on ordinary Chess.com players in blitz? With the ifs written down, so it runs by itself after the model check. docs/chesscom-ordinary-plan.md, step 5

    uv run python scripts/analysis/chesscom_ordinary_score.py choose                                    # after chesscom_ordinary_check.py report
    sh scripts/locked_run.sh data/analysis/chesscom_ordinary_score .venv/bin/python scripts/analysis/chesscom_ordinary_score.py allie compute        # and maia3
    caffeinate -i nice -n 5 uv run python scripts/analysis/chesscom_ordinary_score.py engine
    uv run python scripts/analysis/chesscom_ordinary_score.py models | tee data/analysis/chesscom_ordinary_score/models.txt
    uv run python scripts/analysis/chesscom_ordinary_score.py allie test | tee data/analysis/chesscom_ordinary_score/test_allie.txt                  # and maia3

Players: those of the model check from 400 to 2399 with at least 10 games it did not use, 10 at random each. The models are asked with the rating moved as the check chose
on its TUNE half, for each model and group.

The ifs, fixed before the result of the model check and before any of these games was computed (2026-12-28):
  1. IF both models pass in all five groups of the check -> no further correction.
     IF any group fails or is too few to say -> a second layer is fitted for all ordinary players, as for Titled Tuesday (src/fishy/models/correction.py, form and
     pull chosen on left-out players; if none helps, nothing is added). It learns from the games of the check only. Two layers, each from one half of the players
     (TUNE or TEST), each used only for the other half, so nobody is judged with a layer he helped to make.
     The layer sees the Chess.com rating plus 300 points: it treats everybody below 800 alike and everybody above 2600, and so nearly all of 400 to 2399 fits in.
  2. ``models``: on these new games, every group alone, the pass mark of the check: 1.00 inside both ranges, both within 0.80 to 1.25, at least 15 players.
     IF both models pass -> the group is judged. ELSE it is left out, and our score judges nobody there.
     This is a second look at the same players with other games, so it decides also where the check had passed.
  3. IF at least 80 players are left -> the 1% line from these players and the Lichess line. IF fewer -> only the Lichess line. IF no group is left -> stop, and say so.
  4. The reading of the score is that of titled_tuesday_score.py: false alarms (own line, Lichess line), help noticed against Lichess below 2400.
Limits: never closed is good evidence of honest play, not proof; some games come from the Kaggle set (2021 to 2023); made-up help from our own engine; blitz only.
"""

import json
import random
import re
import sys
from pathlib import Path

import chesscom_ordinary_check as ordinary
import numpy as np
import polars as pl
import titled_tuesday_check as check
import titled_tuesday_score as score
from honest_set_run import KEYS

OUT, CHECK, MODELS = Path("data/analysis/chesscom_ordinary_score"), Path("data/analysis/chesscom_ordinary"), ("allie", "maia3")
GROUPS, GAMES, FEW_FOR_LINE, UP = [g[4] for g in ordinary.GROUPS[:5]], 10, 80, 300


def verdict(text: str) -> dict:
    """What the report of the check says: the rating shift per model and group, and whether both models pass in all five groups."""
    shift = {}
    for m in MODELS:
        table = text.split(f"## {m}\n")[1].split("TUNE half")[0]
        for i, name in enumerate(GROUPS):
            shift[f"{m} {i}"] = int(re.search(rf"^\| {re.escape(name)} \| \d+ \| \d+ \| ([+-]\d+)", table, re.M)[1])
    reading = text.split("**Reading**")[1]
    return {"shift": shift, "layer": not all(f"- {name}: both models fit" in reading for name in GROUPS)}


def choose() -> None:
    v = verdict((CHECK / "check.txt").read_text())
    rng, before = random.Random(20261230), check.games()
    who, used = {g["player"]: (g["group"], g["part"]) for g in before if g["group"] < len(GROUPS)}, {g["game"] for g in before}
    new = ordinary.players()
    found, out = new | ordinary.older(set(new)), []
    for name in sorted(who):
        mine = [g for g in found[name] if g["game"] not in used and len(score.positions([g]))]
        if len(mine) >= GAMES:
            some = rng.sample(mine, GAMES)
            used |= {g["game"] for g in some}
            out += [g | {"group": who[name][0], "part": who[name][1]} for g in some]
    assert len({g["game"] for g in out}) == len(out)
    assert all(ordinary.replays(g["moves"]) for g in out)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "verdict.json").write_text(json.dumps(v))
    (OUT / "games.json").write_text(json.dumps(out))
    print(f"{len(out)} games; players per group: {dict(zip(GROUPS, (np.bincount([g['group'] for g in out], minlength=5) // GAMES).tolist(), strict=True))}; second layer needed: {v['layer']}; {v['shift']}")


def moved(model: str):
    """The games with the ratings moved as chosen for this model; replaces the reading of the games in score.parts."""
    shift, whole = json.loads((OUT / "verdict.json").read_text())["shift"], score.parts

    def parts(folder, what):
        for gs, path in whole(folder, what):
            yield [g | {"elo": tuple(e + shift[f"{model} {g['group']}"] for e in g["elo"])} for g in gs], path

    return parts


def with_facts(d: pl.DataFrame, gs: list[dict]) -> pl.DataFrame:
    """Adds group, part and each model's rating shift."""
    shift, at = json.loads((OUT / "verdict.json").read_text())["shift"], {(g["game"], g["player"]): (g["group"], g["part"]) for g in gs}
    pairs = [at[k] for k in d.select("game", "player").rows()]
    group = [p[0] for p in pairs]
    return d.with_columns(group=pl.Series(group), part=pl.Series([p[1] for p in pairs]), **{f"shift_{m}": pl.Series([shift[f"{m} {g}"] for g in group]) for m in MODELS})


def checked() -> pl.DataFrame:
    """The games of the model check, every position with the answers at the chosen shift."""
    gs = [g for g in check.games() if g["group"] < len(GROUPS)]
    d = pl.read_parquet(CHECK / "engine.parquet").filter(pl.col("values").list.first().abs() <= 600, pl.col("player").is_in(list({g["player"] for g in gs})))
    d, n = with_facts(d, gs), len(d)
    for m in MODELS:
        answers = pl.concat([pl.read_parquet(CHECK / f"{m}_{s}.parquet").select(*KEYS, m).with_columns(pl.lit(s).alias(f"shift_{m}").cast(pl.Int64)) for s in d[f"shift_{m}"].unique()])
        d = d.join(answers, on=[*KEYS, f"shift_{m}"], how="inner", maintain_order="left")
    assert len(d) == n
    return d


def options(d: pl.DataFrame, model: str):
    from fishy.models.correction import Options

    return Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), (d["elo"] + d[f"shift_{model}"]).to_numpy(), d["clock"].to_numpy(), d["played"].to_list())


def fit() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from correction_blitz import left_out, log_loss

    from fishy.models.correction import FORMS, Correction, blitz_chances

    whole = checked()
    for part in ("tune", "test"):
        d = whole.filter(pl.col("part") == part)
        people = d["player"].unique().sort().to_list()
        fold = dict(zip(people, np.random.default_rng(0).permutation(len(people)) % 5, strict=True))
        fold = np.array([fold[p] for p in d["player"]])
        for model in MODELS:
            o, path = options(d, model), OUT / f"layer_{part}_{model}.json"
            o.chance = blitz_chances(o, model)
            o.rating = d["elo"].to_numpy() + float(UP)
            tries, none = [(form, pull) for form in FORMS for pull in (1, 10, 100, 1000)], log_loss(o, o.chance).mean()
            with ProcessPoolExecutor(6) as pool:
                results = dict(zip(tries, pool.map(left_out, [(o, fold, *t) for t in tries]), strict=True))
            best = min(results, key=results.get)
            path.unlink(missing_ok=True)
            if results[best] < none:
                Correction(*best).fit(o).save(path, model=model, fitted_on=f"ordinary Chess.com players, {part}", on_top_of="blitz_chances", positions=len(d), players=len(people))
            print(f"layer from {part} players ({len(people)}), {model}: log loss on left-out players {none:.4f} before, {results[best]:.4f} with {best[0]}, pull {best[1]}: {'used' if results[best] < none else 'nothing added'}")


def chances_for(d: pl.DataFrame):
    """The chances for exactly these rows: rating moved, Lichess correction, then the layer made from the OTHER half of the players if there is one."""
    from fishy.models.correction import Correction, blitz_chances

    def chances(o, model):
        kept = o.chance, o.rating
        assert len(o.rating) == len(d)
        assert (kept[1] == d["elo"].to_numpy()).all()
        o.rating = kept[1] + d[f"shift_{model}"].to_numpy()
        o.chance = out = blitz_chances(o, model)
        o.rating = kept[1] + float(UP)
        for part, other in (("tune", "test"), ("test", "tune")):
            path = OUT / f"layer_{other}_{model}.json"
            if path.exists():
                out = np.where((d["part"] == part).to_numpy()[o.position], Correction.load(path).chances(o), out)
        o.chance, o.rating = kept
        return out

    return chances


def new_games() -> pl.DataFrame:
    return with_facts(score.load_all(OUT), json.loads((OUT / "games.json").read_text()))


def models() -> None:
    from correction_blitz import HARD, cell, log_loss, ratio

    from fishy.models.correction import Options

    for old in OUT.glob("layer_*.json"):
        old.unlink()
    if json.loads((OUT / "verdict.json").read_text())["layer"]:
        fit()
    else:
        print("The check passed in all five groups: no second layer")
    d, passed = new_games(), {}
    chances, group = chances_for(d), d["group"].to_numpy()
    for model in MODELS:
        o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
        chance = chances(o, model)
        stakes = o.stakes(chance)
        print(f"\n## {model}\nReal / expected on the new games\n\n| Rating (Chess.com) | Players | Positions | Find | Lose | Log loss | |\n|---|---:|---:|---:|---:|---:|---|")
        for i, name in enumerate(GROUPS):
            g = group == i
            if not g.any():
                passed[model, i] = False
                print(f"| {name} | 0 | | | | | no players |")
                continue
            who = np.zeros(len(d), int)
            people, who[g] = np.unique(d["player"].to_numpy()[g], return_inverse=True)
            n, h = len(people), g & (stakes >= HARD)
            draws = np.random.default_rng(0).multinomial(n, np.ones(n) / n, 2000).astype(float)
            find, lose = ratio(o.first[o.played][g], o.add(chance * o.first)[g], who[g], draws), ratio(o.cost[o.played][h], stakes[h], who[h], draws)
            passed[model, i] = n >= check.FEW and all(lo <= 1 <= hi and lo >= 0.8 and hi <= 1.25 for _, lo, hi in (find, lose))
            print(f"| {name} | {n} | {g.sum()} | {cell(find)} | {cell(lose)} | {log_loss(o, chance)[g].mean():.4f} | {'PASSES' if passed[model, i] else 'too few players' if n < check.FEW else 'does not pass'} |")
    judged = [i for i in range(len(GROUPS)) if passed["allie", i] and passed["maia3", i]]
    (OUT / "judged.json").write_text(json.dumps(judged))
    print(f"\n**Reading:** both models fit, the score is tested here: {', '.join(GROUPS[i] for i in judged) or 'nowhere'}. Nobody is judged: {', '.join(n for i, n in enumerate(GROUPS) if i not in judged) or 'no group left out'}")


def test() -> None:
    judged = json.loads((OUT / "judged.json").read_text())
    if not judged:
        print("The models fit in no group: our score judges no ordinary Chess.com player. No score test.")
        return
    d = new_games().filter(pl.col("group").is_in(judged))
    score.test(OUT, GROUPS, chances_for(d), "ordinary Chess.com players", False, d, d["player"].n_unique() >= FEW_FOR_LINE)


if __name__ == "__main__":
    what = sys.argv[1]
    if what in ("choose", "models"):
        {"choose": choose, "models": models}[what]()
    elif what == "engine":
        for gs, path in score.parts(OUT, "engine"):
            check.engine(gs, path)
            sys.stdout.flush()
    elif sys.argv[2] == "compute":
        score.parts = moved(what)
        score.human(what, OUT)
    else:
        test()
