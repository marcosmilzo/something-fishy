"""Does our player score work on titled Chess.com players in Titled Tuesday? False alarms on real players, and made-up help noticed. docs/player-score.md

    uv run python scripts/analysis/titled_tuesday_score.py choose
    sh scripts/locked_run.sh data/analysis/titled_tuesday_score .venv/bin/python scripts/analysis/titled_tuesday_score.py allie compute      # and maia3
    caffeinate -i nice -n 5 uv run python scripts/analysis/titled_tuesday_score.py engine
    uv run python scripts/analysis/titled_tuesday_score.py allie test | tee data/analysis/titled_tuesday_score/test_allie.txt                # and maia3

Only up to a highest rating of 3199 in these events, where both models are right with their Titled Tuesday correction (titled_tuesday_correction.py).
Players: 60 in each of four rating groups, 10 games each. None of them was used to fit the correction. Games used before are left out. New players come first;
players of the correction's TEST part (nothing was fitted on them) only fill groups that would stay short.
Computing is done in 12 parts, each written whole or not at all: after a stop, start the same command again.
Score: as on Lichess (honest_line.py): with order (main), without order, only the 3 most critical moves. Chances: Lichess correction, then the Titled Tuesday one.
Two 1% lines for the main score:
  own      from these players (real_line.py): players in 10 groups at random, the line for one group comes from the other nine
  Lichess  from the 279 honest Lichess players with 10 games each (line_players_*.parquet), unchanged. If it holds, the score means the same on both sites
Help: in the last 5 of a player's 10 games, the same ten cases as on Lichess, moves and moments chosen with the other human model.

Reading, fixed before any of these games was computed (2026-12-28). Allie and Maia-3 must agree, else "not settled":
  1. FALSE ALARMS, own line: all four groups together: HOLDS if the lower end of the 95% range (Clopper-Pearson) is at most 1%, SHOWN if the upper end is also
     at most 5%. The own line comes from players like these, so holding overall is expected; the real test is each GROUP alone: its lower end must be at most 1%.
     A group that fails is not judged with this line.
  2. LICHESS LINE: the same rule. Holds overall and in every group -> proposed to the owner as the one line for both. Else each site keeps its own.
  3. HELP NOTICED: average over the ten cases, next to the Lichess result with 10 games (from 2400 up, the nearest in strength). WORKS AS ON LICHESS if it is not
     more than 10 points lower. This says nothing about whether that is enough: 10 games are few, and careful help is hard to see on Lichess too.
  The two other scores and the 0.1% line are side results.
Limits: Proctor makes honest play likely, not certain; an undetected cheater would raise the own line; made-up help from our own engine; 60 players per group.
"""

import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl
import titled_tuesday_check as check
from honest_set_run import KEYS, positions, save

OUT, SAVE = Path("data/analysis/titled_tuesday_score"), Path("models/correction")
GROUPS, PEOPLE, GAMES, PARTS, DOWN, FOLDS, DRAWS = check.GROUPS[:4], 60, 10, 12, 1200, 10, 5


def choose() -> None:
    rng, accounts, seen = random.Random(20261229), json.loads(check.ACCOUNTS.read_text()), check.events()
    fitted, tested = check.games(), json.loads((check.OUT / "correction_games.json").read_text())
    used, first, second = {g["game"] for g in fitted + tested}, {g["player"] for g in fitted}, {g["player"] for g in tested}
    names = sorted(n for n in seen if n not in first and not accounts[n]["status"].startswith(("closed", "not found")))
    rng.shuffle(names)
    names.sort(key=lambda n: n in second)  # new players first
    out, full, again = [], [0] * len(GROUPS), [0] * len(GROUPS)
    for name in names:
        top = max(g[("white", "black")[s]]["rating"] for g, s in seen[name])
        group = next((i for i, (lo, hi, *_) in enumerate(GROUPS) if lo <= top < hi), None)
        if group is None or full[group] == PEOPLE:
            continue
        rng.shuffle(seen[name])
        mine = []
        for g, side in seen[name]:
            r = None if g["url"].rsplit("/", 1)[1] in used or "[FEN" in g["pgn"] else check.row(g, side, name)
            if r is not None and len(positions([r])):
                mine.append(r | {"group": group})
            if len(mine) == GAMES:
                break
        if len(mine) < GAMES:
            continue
        out += mine
        used |= {g["game"] for g in mine}
        full[group] += 1
        again[group] += name in second
    assert len({g["game"] for g in out}) == len(out) == GAMES * sum(full)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "games.json").write_text(json.dumps(out))
    print(f"{len(out)} games; players per group: {dict(zip([g[4] for g in GROUPS], full, strict=True))}; of these from the correction's test part: {again}")


def parts(folder: Path, what: str):
    """(games, file) of every part that is not there yet."""
    gs = json.loads((folder / "games.json").read_text())
    for k in range(PARTS):
        path = folder / f"{what}_{k:02d}.parquet"
        if not path.exists():
            yield gs[k * len(gs) // PARTS : (k + 1) * len(gs) // PARTS], path


def human(model: str, folder: Path) -> None:
    start = time.time()
    if model == "allie":
        import torch
        from allie_predict import WEIGHTS, read, reference

        ref = reference.Engine(WEIGHTS, device="cpu").ref
        torch.set_num_threads(4)
    else:
        from maia3_predict import predict
    for gs, path in parts(folder, model):
        if model == "allie":
            d = pl.DataFrame([r for g in gs for r in read(ref, g)]).select(*KEYS, "allie")
        else:
            d = positions(gs)
            d = d.select(KEYS).with_columns(maia3=pl.Series([json.dumps(p) for p in predict(d.to_dicts(), "mps")]))
        save(d, path)
        print(f"{model}, {path.stem}: {len(d)} rows, {time.time() - start:.0f} s", flush=True)


def with_layer(name: str):
    """Chances of the Lichess correction, then of this site's own one, on its rating scale (as in titled_tuesday_correction.py)."""
    from fishy.models.correction import Correction, blitz_chances

    def chances(o, model):
        before, chance, rating = blitz_chances(o, model), o.chance, o.rating
        o.chance, o.rating = before, rating - DOWN
        after = Correction.load(SAVE / f"{name}_{model}.json").chances(o)
        o.chance, o.rating = chance, rating
        return after

    return chances


def load_all(folder: Path) -> pl.DataFrame:
    d = pl.concat([pl.read_parquet(folder / f"engine_{k:02d}.parquet") for k in range(PARTS)])
    n = len(d)
    for m in ("allie", "maia3"):
        d = d.join(pl.concat([pl.read_parquet(folder / f"{m}_{k:02d}.parquet") for k in range(PARTS)]), on=KEYS, how="inner", maintain_order="left")
    assert len(d) == n
    return d.filter(pl.col("values").list.first().abs() <= 600).sort("player", "date", "time", "game", "ply")


def test(folder: Path, groups: list[str], chances, title: str, reference: bool, d: pl.DataFrame | None = None, own_line: bool = True) -> None:
    """``reference``: which Lichess players the noticed help is compared with: from 2400 up (True) or below. ``d``: the positions, if not all of the folder.
    ``own_line`` False: too few players for a line of their own, only the Lichess one is used."""
    import player_score_few_moves as few
    from honest_line import IN
    from honest_set_test import CASES, MODEL, SCORES, exact

    from fishy.eval.real_line import lines_for_others, tail_line
    from fishy.models.player_score import account_score

    rng, few.blitz_chances = np.random.default_rng(1), chances
    level = {g["player"]: g["group"] for g in json.loads((folder / "games.json").read_text())}
    new = few.Set(load_all(folder) if d is None else d)
    players = list(dict.fromkeys(new.who))
    index = [np.flatnonzero(new.who == p) for p in players]
    group, size = np.array([level[p] for p in players]), np.array([len(i) for i in index])
    print(f"# Our score on {title}, detector {MODEL}: {len(players)} players, {new.n} games with open positions (fewest per player {size.min()}), help in the last half of them")
    own, last = new.scores(new.table[:, 0]), np.concatenate([np.arange(len(i)) >= len(i) // 2 for i in index])

    def each(scores):
        return np.array([account_score(scores[:, None, i])[0] for i in index])

    honest, fold, main = {s: each(own[s]) for s in SCORES}, rng.permutation(len(players)) % FOLDS, SCORES[0]
    lichess = pl.read_parquet(IN / f"line_players_{MODEL}.parquet")
    theirs = tail_line(lichess[main].to_numpy(), 0.01)
    if own_line:
        lines = {s: lines_for_others(honest[s], fold) for s in SCORES}
    else:
        print("Too few players for a line of their own: every line below is the Lichess one")
        lines = {s: np.tile([tail_line(lichess[s].to_numpy(), r) for r in (0.01, 0.001)], (len(players), 1)) for s in SCORES}
    pl.DataFrame({"player": players, "group": group} | honest).write_parquet(folder / f"players_{MODEL}.parquet")
    print(f"\n1% line of the main score: own {lines[main][:, 0].mean():.2f}, Lichess {theirs:.2f}. Median score: here {np.median(honest[main]):.2f}, Lichess {lichess[main].median():.2f}")
    print("\n## Honest players above the 1% line\n| Rating | Players | main, own line | main, Lichess line | without order, own | only critical moves, own | main, own 0.1% line |\n|---|---:|---:|---:|---:|---:|---:|")
    good = {"own": [], "Lichess": []}
    for i, name in [*enumerate(groups), (None, "**all**")]:
        who = np.flatnonzero(group == i) if i is not None else np.arange(len(players))
        if not len(who):
            continue

        def cell(above, line=None, who=who, i=i):
            k = int(above[who].sum())
            lo, hi = exact(k, len(who))
            if line:
                good[line].append((i, lo <= 1, hi <= 5))
            return f"{k} = {100 * k / len(who):.1f}% ({lo:.1f} to {hi:.1f})" + (" **fails**" if lo > 1 else "")

        print(f"| {name} | {len(who)} | {cell(honest[main] > lines[main][:, 0], 'own')} | {cell(honest[main] > theirs, 'Lichess')} | " + " | ".join(cell(honest[s] > lines[s][:, 0]) for s in SCORES[1:]) + f" | {cell(honest[main] > lines[main][:, 1])} |")

    seen = {}
    for c in CASES:
        for _ in range(DRAWS):
            x = new.scores(new.helped(*c))
            for s in SCORES:
                seen[c, s] = seen.get((c, s), 0) + 100 * (each(np.where(last, x[s], own[s])) > lines[s][:, 0]) / DRAWS
    print("\n## Helped players noticed (%), own 1% line\n| Help | " + " | ".join(groups) + " | all | all, only critical moves |\n|---|" + "---:|" * (len(groups) + 2))
    for c in CASES:
        v = seen[c, main]
        print(f"| {c[0]}, {'a tenth of the moves, in runs' if not c[1] else f'{c[1]} per game, {c[2]}'} | " + " | ".join(f"{v[group == i].mean():.0f}" if (group == i).any() else "" for i in range(len(groups))) + f" | {v.mean():.0f} | {seen[c, SCORES[2]].mean():.0f} |")
    average = np.mean([seen[c, main] for c in CASES], 0)
    lo, hi = np.percentile(average[rng.integers(0, len(players), (4000, len(players)))].mean(1), [2.5, 97.5])
    # the Lichess result, read from the table honest_line.py printed (second group of players there = from 2400 up)
    text = (IN / f"line_{MODEL}.txt").read_text().split("## From 2400 up")[reference]
    before = [float(r.split("|")[2]) for r in text.split("### Helped players noticed")[1].splitlines() if r.startswith(("| careful", "| person"))]
    assert len(before) == len(CASES)
    print(f"\n**Reading, {MODEL}**")
    for line, x in good.items():
        bad = [groups[i] for i, holds, _ in x if i is not None and not holds]
        print(f"- {line} line: " + ("holds, shown" if x[-1][1] and x[-1][2] else "holds so far, not shown" if x[-1][1] else "does NOT hold") + f" for all together; groups that fail: {', '.join(bad) or 'none'}")
    print(f"- help noticed, average of the ten cases: {average.mean():.0f}% ({lo:.0f} to {hi:.0f}), on Lichess {np.mean(before):.0f}%: " + ("works as on Lichess" if average.mean() >= np.mean(before) - 10 else "notices less than on Lichess"))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "choose":
        choose()
    elif what == "engine":
        for gs, path in parts(OUT, "engine"):
            check.engine(gs, path)
            sys.stdout.flush()
    elif sys.argv[2] == "compute":
        human(what, OUT)
    else:
        test(OUT, [g[4] for g in GROUPS], with_layer("titled_tuesday"), "titled players in Titled Tuesday", True)
