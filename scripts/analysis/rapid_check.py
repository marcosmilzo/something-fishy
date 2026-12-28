"""Do Allie and Maia-3 fit honest players in rapid games? The mandatory check before our score may be tested on rapid. docs/correction-layer.md

    sh scripts/locked_run.sh data/analysis/rapid .venv/bin/python scripts/analysis/rapid_check.py allie        # run again to continue; --parts N for a trial
    uv run python scripts/analysis/rapid_check.py report | tee data/analysis/rapid/check.txt

Players: the 1,294 trusted rapid players of November 2025 (trusted_players.py), one rated Lichess game each. Engine values (300,000 nodes) and Maia-3 were there already.
In every rating group half FIT, half TEST, at random, by player. Positions already decided (more than 600 centipawns) are left out, as everywhere.

Reading, with its ifs, fixed before Allie read any of these games (2026-12-28):
  1. FIT half: the chances as we use them in blitz (Allie as it is below 2400, Maia-3 with its blitz correction).
     IF a model passes there in all four groups from 800 to 2399 -> it is used in rapid as in blitz.
     ELSE it gets a rapid correction of its own (src/fishy/models/correction.py), in place of the blitz one: form and pull chosen on left-out FIT players, fitted on all of them.
  2. TEST half, once, with what step 1 chose for each model. Real / expected (1.00 = right, 95% range, players drawn again 2,000 times): find = plays the engine's first
     choice, lose = winning chance lost at hard moments (stakes of 5 points or more). A model PASSES in a group if 1.00 is inside both ranges and both lie within 0.80 to 1.25.
  3. Both models pass in a group -> our score may be tested on rapid there. That needs several games per player, so a download with its own yes. One -> not settled. None -> no.
     Fewer than 15 TEST players: too few to say (from 2400 up there are 11 players in all).
  A range outside 0.80 to 1.25 that contains 1.00 means too few players, not a wrong model. Above 1.00 for "find" is the dangerous direction. With 16 ranges about one miss is luck.
Limits: Allie was trained on this month; for blitz that made no difference that matters. Maia-3 was looked at on these games before (hard moves, detectors), Allie was not.
Trusted is not proven honest; one game per player; experienced players only.
"""

import json
import re
import sys
import time
from io import StringIO
from pathlib import Path

import chess.pgn
import numpy as np
import polars as pl

D, OUT, SAVE, KEYS, SIZE = Path("data/analysis/detectors"), Path("data/analysis/rapid"), Path("models/correction"), ["game", "player", "ply"], 100
GROUPS, MODELS, FEW = ((800, 1200), (1200, 1600), (1600, 2000), (2000, 2400), (2400, 4000)), ("allie", "maia3"), 15


def positions() -> pl.DataFrame:
    trusted = pl.read_parquet("data/tables/trusted_players.parquet").filter(pl.col("set") == "rapid", "trusted")
    return pl.read_parquet(D / "online.parquet").join(trusted.select("player", "game"), on=["player", "game"], how="semi", maintain_order="left")


def allie() -> None:
    from allie_predict import WEIGHTS, read, reference

    start, wanted = time.time(), positions()
    chosen, games = set(wanted.select("game", "player").iter_rows()), []
    for text in ("\n" + Path("data/raw/sample_2025-11_20000_rapid.pgn").read_text()).split("\n[Event ")[1:]:
        tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', text, re.MULTILINE))
        for side, colour in enumerate(("White", "Black")):
            if (tag["Site"], tag[colour]) in chosen:
                nodes = list(chess.pgn.read_game(StringIO("[Event " + text.strip())).mainline())
                games.append({"game": tag["Site"], "player": tag[colour], "moves": [n.move.uci() for n in nodes], "clocks": [n.clock() for n in nodes], "tc": tag["TimeControl"],
                              "elo": (int(tag["WhiteElo"]), int(tag["BlackElo"])), "side": side})
    assert len(games) == len(chosen), (len(games), len(chosen))
    net, firsts = reference.Engine(WEIGHTS, device="mps").ref, range(0, len(games), SIZE)
    (OUT / "parts").mkdir(parents=True, exist_ok=True)
    limit = int(sys.argv[sys.argv.index("--parts") + 1]) if "--parts" in sys.argv else None
    for k, first in list(enumerate(firsts))[:limit]:
        path = OUT / "parts" / f"allie_{k:02d}.parquet"
        if not path.exists():
            pl.DataFrame([r for g in games[first : first + SIZE] for r in read(net, g)]).write_parquet(path.with_suffix(".unfinished"))
            path.with_suffix(".unfinished").rename(path)
            print(f"part {k + 1} of {len(firsts)}, {time.time() - start:.0f} s", flush=True)
    files = sorted((OUT / "parts").glob("allie_*.parquet"))
    if len(files) == len(firsts):
        d = pl.concat([pl.read_parquet(f) for f in files])
        both = wanted.select(*KEYS, "played").join(d, on=KEYS, how="left")
        assert both["allie"].null_count() == 0
        assert (both["played"] == both["played_right"]).all(), "moves do not line up"
        d.select(*KEYS, "allie").write_parquet(OUT / "allie.parquet")
        print("COMPLETE")


def load() -> pl.DataFrame:
    maia = pl.read_parquet(D / "human/online_positions.parquet").select("game", "ply").with_columns(maia3=pl.read_parquet(D / "human/online_maia3.parquet")["maia3"])
    d = positions().filter(pl.col("n_legal") > 1).drop("values", "best", "rank", "played_cp")  # forced moves were not asked
    n = len(d)
    d = d.join(maia, on=["game", "ply"], how="inner", maintain_order="left").join(pl.read_parquet(OUT / "allie.parquet"), on=KEYS, how="inner", maintain_order="left")
    d = d.join(pl.read_parquet(D / "online_values_300000.parquet").unique(["fen", "played"]), on=["fen", "played"], how="inner", maintain_order="left")
    assert len(d) == n
    group = pl.col("elo").cut([hi for _, hi in GROUPS[:-1]], labels=[str(i) for i in range(len(GROUPS))], left_closed=True).cast(pl.String).cast(pl.Int64)
    people = d.group_by("player").agg(pl.col("elo").first()).sort("player").with_columns(group=group).sample(fraction=1, shuffle=True, seed=20261228)
    people = people.with_columns(part=pl.when(pl.int_range(pl.len()).over("group") % 2 == 0).then(pl.lit("fit")).otherwise(pl.lit("test")))
    return d.join(people.select("player", "group", "part"), on="player").filter(pl.col("values").list.first().abs() <= 600).sort(KEYS)


def report() -> None:
    from concurrent.futures import ProcessPoolExecutor

    from correction_blitz import HARD, cell, left_out, log_loss, ratio

    from fishy.models.correction import FORMS, Correction, Options, blitz_chances

    d, passed, chosen = load(), {}, {}

    def options(part, model):
        x = d.filter(pl.col("part") == part)
        return x, Options.read(x[model].to_list(), x["moves"].to_list(), x["values"].to_list(), x["elo"].to_numpy(), x["clock_before"].to_numpy(), x["played"].to_list())

    def table(x, o, chance, title):
        """Prints one table; which groups pass."""
        stakes, ok = o.stakes(chance), []
        print(f"\n### {title}\n| Rating | Players | Positions | Find | Lose | Log loss | |\n|---|---:|---:|---:|---:|---:|---|")
        for i, (lo_, hi_) in enumerate(GROUPS):
            g = x["group"].to_numpy() == i
            who = np.zeros(len(x), int)
            people, who[g] = np.unique(x["player"].to_numpy()[g], return_inverse=True)
            n, h = len(people), g & (stakes >= HARD)
            draws = np.random.default_rng(0).multinomial(n, np.ones(n) / n, 2000).astype(float)
            find, lose = ratio(o.first[o.played][g], o.add(chance * o.first)[g], who[g], draws), ratio(o.cost[o.played][h], stakes[h], who[h], draws)
            ok.append(n >= FEW and all(a <= 1 <= b and a >= 0.8 and b <= 1.25 for _, a, b in (find, lose)))
            print(f"| {lo_} to {hi_ - 1} | {n} | {g.sum()} | {cell(find)} | {cell(lose)} | {log_loss(o, chance)[g].mean():.4f} | {'PASSES' if ok[-1] else 'too few players' if n < FEW else 'does not pass'} |")
        return ok

    print(f"# Rapid: {d['player'].n_unique()} trusted players, {len(d)} open positions; real / expected, 1.00 = right")
    for model in MODELS:
        print(f"\n## {model}")
        x, o = options("fit", model)
        path = SAVE / f"rapid_{model}.json"
        path.unlink(missing_ok=True)
        if all(table(x, o, blitz_chances(o, model), "FIT half, chances as in blitz")[:4]):
            print("\nUsed in rapid as in blitz")
        else:
            people = x["player"].unique().sort().to_list()
            fold = dict(zip(people, np.random.default_rng(0).permutation(len(people)) % 5, strict=True))
            fold, tries = np.array([fold[p] for p in x["player"]]), [(form, pull) for form in FORMS for pull in (1, 10, 100, 1000)]
            with ProcessPoolExecutor(3) as pool:
                results = dict(zip(tries, pool.map(left_out, [(o, fold, *t) for t in tries]), strict=True))
            best = min(results, key=results.get)
            Correction(*best).fit(o).save(path, model=model, fitted_on="trusted rapid players, November 2025, FIT", positions=len(x), players=len(people))
            print(f"\nA rapid correction of its own: {best[0]}, pull {best[1]}; log loss on left-out FIT players: as in blitz {log_loss(o, blitz_chances(o, model)).mean():.4f}, model alone {log_loss(o, o.chance).mean():.4f}, corrected {results[best]:.4f}")
        x, o = options("test", model)
        chosen[model] = Correction.load(path).chances(o) if path.exists() else blitz_chances(o, model)
        passed[model] = table(x, o, chosen[model], "TEST half, " + ("rapid correction" if path.exists() else "as in blitz"))
    print("\n**Reading**")
    for i, (lo, hi) in enumerate(GROUPS):
        n = d.filter(pl.col("part") == "test", pl.col("group") == i)["player"].n_unique()
        print(f"- {lo} to {hi - 1}: " + ("too few players to say" if n < FEW else ("no model fits", "not settled, only one model fits", "both models fit, our score may be tested on rapid here")[passed["allie"][i] + passed["maia3"][i]]))


if __name__ == "__main__":
    {"allie": allie, "report": report}[sys.argv[1]]()
