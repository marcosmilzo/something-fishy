"""Do Allie and Maia-3 fit strong Chess.com players? The mandatory check before our score may judge Titled Tuesday games.

    uv run python scripts/analysis/titled_tuesday_check.py choose                                                          # about 500 players
    sh scripts/locked_run.sh data/analysis/titled_tuesday .venv/bin/python scripts/analysis/titled_tuesday_check.py allie     # then maia3
    caffeinate -i nice -n 5 uv run python scripts/analysis/titled_tuesday_check.py engine
    uv run python scripts/analysis/titled_tuesday_check.py report | tee data/analysis/titled_tuesday/check.txt

Players: drawn at random from everyone in the 69 Titled Tuesdays since Proctor became mandatory whose account is still open (titled_tuesday_accounts.py), random
games with all clock times and at least 40 half-moves; no two games the same. Groups by the player's highest Chess.com rating in these events: 120 below 2500,
120 from 2500 to 2799, 120 from 2800 to 2999, one game each; everyone from 3000 to 3199 (at most 100) with two games, everyone from 3200 up with six, because
there are few of them. In every group half TUNE, half TEST, at random, by player.
Positions: from half-move 17 on, not forced, not already decided (600 centipawns).
A Chess.com rating is not a Lichess rating: the owner says the very best play at 3300 and more there. The models are asked with the rating as it is and moved by
-600, -450, -300, -150 and +150 (both players alike).
Chances as in the detector: blitz_chances(), so Allie as it is below 2400 and corrected from there, Maia-3 always corrected.

Reading, fixed before any result (2026-12-27):
  0. EVERY RATING GROUP IS JUDGED ALONE (the owner's point, before any result: very strong grandmasters play here, and an average would hide them). Our models
     were never tested above about 2700 on Lichess, and the correction treats everyone from 2600 up as 2600.
  1. The shift is chosen on the TUNE half alone, for each model and group: the lowest log loss of the moves played.
  2. On the TEST half with that shift, real / expected (1.00 = right, 95% range, players drawn again 2,000 times), two numbers as in correction_blitz.py:
     find = he plays the engine's first choice; lose = winning chance lost at hard moments (stakes of 5 points or more).
     A model PASSES in a group if 1.00 is inside both ranges and both ranges lie within 0.80 to 1.25.
  3. For each group: both models pass -> the full test of our score may include this group. Only one passes -> not settled. None -> the models need their own
     correction there first. Our score judges nobody in a group that has not passed.
  A real / expected above 1.00 for "find" is the dangerous direction: honest players would look suspicious.
  A group with fewer than 15 TEST players is "too few players", whatever its ranges say.
  With 20 ranges, about one miss is luck even if all is right; a miss is named, not explained away.
Limits: Proctor makes honest play likely, not certain; few games per player; the best shift may lie at the edge of the grid, then it is said so; Allie may have
learned from Lichess games of the same people.
"""

import gzip
import json
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from io import StringIO
from pathlib import Path

import chess.pgn
import numpy as np
import polars as pl
from honest_set_run import KEYS, positions, save

SRC, OUT, ACCOUNTS = Path("data/raw/titled_tuesday"), Path("data/analysis/titled_tuesday"), Path("data/external/chesscom/titled_tuesday_accounts.json")
SHIFTS, NODES, SKIP, FEW = (-600, -450, -300, -150, 0, 150), 300_000, 650, 15
GROUPS = ((0, 2500, 120, 1, "below 2500"), (2500, 2800, 120, 1, "2500 to 2799"), (2800, 3000, 120, 1, "2800 to 2999"), (3000, 3200, 100, 2, "3000 to 3199"),
          (3200, 9999, 1000, 6, "3200 and up"))  # highest rating from, to, players at most, games each, name


def events() -> dict[str, list[tuple[dict, int]]]:
    """{player: his games in the 69 events, with the side he played}"""
    seen: dict[str, list[tuple[dict, int]]] = {}
    for f in sorted(SRC.glob("*.json.gz")):
        for r in json.loads(gzip.decompress(f.read_bytes()))["rounds"]:
            for g in r.get("games", []):
                if g.get("rules") == "chess" and g.get("rated") and g["time_control"] == "300" and g.get("pgn"):
                    for side, name in enumerate(("white", "black")):
                        seen.setdefault(g[name]["username"].lower(), []).append((g, side))
    return seen


def row(g: dict, side: int, player: str) -> dict | None:
    """What the models and the engine need; None if clock times are missing or the game is short."""
    nodes = list(chess.pgn.read_game(StringIO(g["pgn"])).mainline())
    clocks = [n.clock() for n in nodes]
    if len(nodes) < 40 or None in clocks:
        return None
    return {"game": g["url"].rsplit("/", 1)[1], "player": player, "date": time.strftime("%Y.%m.%d", time.gmtime(g["end_time"])), "time": "", "tc": "300+0",
            "elo": [g["white"]["rating"], g["black"]["rating"]], "side": side, "moves": [n.move.uci() for n in nodes], "clocks": clocks}


def choose() -> None:
    rng, seen, accounts = random.Random(20261227), events(), json.loads(ACCOUNTS.read_text())
    names = sorted(n for n in seen if not accounts[n]["status"].startswith(("closed", "not found")))
    print(f"{len(seen)} players in the events, {len(seen) - len(names)} left out because the account is closed or gone today; games per player: median {np.median([len(seen[n]) for n in names]):.0f}")
    out, used, full = [], set(), [0] * len(GROUPS)
    rng.shuffle(names)
    highest = {n: max(g[("white", "black")[s]]["rating"] for g, s in seen[n]) for n in names}
    print("players by highest rating: " + ", ".join(f"{name} {sum(lo <= r < hi for r in highest.values())}" for lo, hi, _, _, name in GROUPS) + f"; the highest: {max(highest.values())}")
    for name in names:
        group = next(i for i, (lo, hi, *_) in enumerate(GROUPS) if lo <= highest[name] < hi)
        if full[group] == GROUPS[group][2]:
            continue
        rng.shuffle(seen[name])
        mine = 0
        for g, side in seen[name][:30]:
            r = row(g, side, name)
            if g["url"] in used or r is None:
                continue
            used.add(g["url"])
            out.append(r | {"part": ("tune", "test")[full[group] % 2], "group": group})
            mine += 1
            if mine == GROUPS[group][3]:
                break
        full[group] += mine > 0
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "games.json").write_text(json.dumps(out))
    own = [g["elo"][g["side"]] for g in out]
    print(f"{sum(full)} players chosen, {len(out)} games, Chess.com rating: median {np.median(own):.0f}, {min(own)} to {max(own)}; players per group: {dict(zip([g[4] for g in GROUPS], full, strict=True))}")
    print(f"titles: {pl.Series([accounts[p]['title'] for p in sorted({g['player'] for g in out})]).value_counts(sort=True).rows()}")


def games(shift: int = 0) -> list[dict]:
    return [g | {"elo": tuple(e + shift for e in g["elo"])} for g in json.loads((OUT / "games.json").read_text())]


def human(model: str) -> None:
    start = time.time()
    if model == "allie":
        import torch
        from allie_predict import WEIGHTS, read, reference

        ref = reference.Engine(WEIGHTS, device="cpu").ref
        torch.set_num_threads(4)
    else:
        from maia3_predict import predict
    for shift in SHIFTS:
        path = OUT / f"{model}_{shift}.parquet"
        if path.exists():
            continue
        if model == "allie":
            d = pl.DataFrame([r for g in games(shift) for r in read(ref, g)]).select(*KEYS, "allie")
        else:
            d = positions(games(shift))
            d = d.select(KEYS).with_columns(maia3=pl.Series([json.dumps(p) for p in predict(d.to_dicts(), "mps")]))
        save(d, path)
        print(f"{model}, rating {shift:+d}: {len(d)} rows, {time.time() - start:.0f} s", flush=True)


def engine(chosen: list[dict] | None = None, path: Path = OUT / "engine.parquet") -> None:
    from deep_values_pass import work

    d, start = positions(chosen or games()), time.time()
    rows = d.select("fen", "played").rows()

    def search(some, nodes, ex):
        return [r for part in ex.map(work, [(some[k : k + 25], nodes, None) for k in range(0, len(some), 25)]) for r in part]

    with ProcessPoolExecutor(7) as ex:
        out = search(rows, 10_000, ex)
        todo = [i for i, r in enumerate(out) if abs(r[3][0]) <= SKIP]
        for i, r in zip(todo, search([rows[i] for i in todo], NODES, ex), strict=True):
            out[i] = r
    save(d.drop("history").with_columns(moves=pl.Series([r[2] for r in out]), values=pl.Series([r[3] for r in out])), path)
    print(f"{len(d)} positions, {len(todo)} searched deep, {time.time() - start:.0f} s")


def report() -> None:
    from correction_blitz import HARD, cell, log_loss, ratio

    from fishy.models.correction import Options, blitz_chances

    part, level = {g["game"]: g["part"] for g in games()}, {g["player"]: g["group"] for g in games()}
    base = pl.read_parquet(OUT / "engine.parquet").filter(pl.col("values").list.first().abs() <= 600)
    elo, tune, level = base["elo"].to_numpy(), np.array([part[g] == "tune" for g in base["game"]]), np.array([level[p] for p in base["player"]])
    who, passed = base["player"].rank("dense").to_numpy().astype(int) - 1, {}
    for model in ("allie", "maia3"):
        answers, notes = {}, []
        for shift in SHIFTS:
            d = base.join(pl.read_parquet(OUT / f"{model}_{shift}.parquet"), on=KEYS, how="inner", maintain_order="left")
            assert len(d) == len(base)
            o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), elo + shift, d["clock"].to_numpy(), d["played"].to_list())
            answers[shift] = o, blitz_chances(o, model)
        print(f"\n## {model}\nReal / expected on the TEST half\n\n| Rating (Chess.com) | Players | Positions | Shift chosen on TUNE | Find, rating as it is | Find, shifted | Lose, rating as it is | Lose, shifted | |\n|---|---:|---:|---:|---:|---:|---:|---:|---|")
        for i, (*_, name) in enumerate(GROUPS):
            group = level == i
            loss = {s: log_loss(*answers[s])[tune & group].mean() for s in SHIFTS}
            best = min(loss, key=loss.get)
            notes.append(f"{name}: " + ", ".join(f"{s:+d} {v:.4f}" for s, v in loss.items()))
            test, find, lose = group & ~tune, {}, {}
            people, mine = np.unique(who[test], return_inverse=True)
            n, number = len(people), np.zeros(len(base), int)
            number[test] = mine
            draws = np.random.default_rng(0).multinomial(n, np.ones(n) / n, 2000).astype(float)
            for s in {0, best}:
                o, chance = answers[s]
                stakes = o.stakes(chance)
                h = test & (stakes >= HARD)
                find[s] = ratio(o.first[o.played][test], o.add(chance * o.first)[test], number[test], draws)
                lose[s] = ratio(o.cost[o.played][h], stakes[h], number[h], draws)
            passed[model, name] = n >= FEW and all(a <= 1 <= b and a >= 0.8 and b <= 1.25 for _, a, b in (find[best], lose[best]))
            edge = " (edge of the grid)" if best in (SHIFTS[0], SHIFTS[-1]) else ""
            print(f"| {name} | {n} | {test.sum()} | {best:+d}{edge} | {cell(find[0])} | {cell(find[best])} | {cell(lose[0])} | {cell(lose[best])} | {'PASSES' if passed[model, name] else 'too few players' if n < FEW else 'does not pass'} |")
        print("\nTUNE half, log loss by shift. " + "; ".join(notes))
    print("\n**Reading**")
    for *_, name in GROUPS:
        both = passed["allie", name] + passed["maia3", name]
        print(f"- {name}: " + {2: "both models fit, the full test may include this group", 1: "not settled, only one model fits", 0: "no model fits, a correction of its own comes first"}[both])


if __name__ == "__main__":
    {"choose": choose, "engine": engine, "report": report}.get(sys.argv[1], lambda: human(sys.argv[1]))()
