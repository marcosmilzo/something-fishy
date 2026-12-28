"""Do Allie and Maia-3 fit ordinary Chess.com players in blitz? The mandatory check before our score may judge them (docs/chesscom-ordinary-plan.md, step 4)

    uv run python scripts/analysis/chesscom_ordinary_check.py choose | tee data/analysis/chesscom_ordinary/check_players.txt
    sh scripts/locked_run.sh data/analysis/chesscom_ordinary .venv/bin/python scripts/analysis/chesscom_ordinary_check.py allie     # then maia3
    caffeinate -i nice -n 5 uv run python scripts/analysis/chesscom_ordinary_check.py engine
    uv run python scripts/analysis/chesscom_ordinary_check.py report | tee data/analysis/chesscom_ordinary/check.txt

The same measurement as titled_tuesday_check.py, whose code is used: only the players, the games and the rating groups differ.
Players: the trusted, untitled ones with newer games (chesscom_newer_games.py: rated blitz of five months of 2026, all clock times, at least 40 half-moves), grouped by
the median rating in those games; at most 100 per group at random, three random games each. In every group half TUNE, half TEST, at random, by player.
Groups with fewer than 100 such players are filled with other trusted players and their games in the Kaggle set (2021 to January 2023, at least a year after joining;
the set does not say whether a game was rated). Decided when only the numbers of players were known (13 from 400 to 799, 25 from 800 to 1199), before any result.
The games not used here stay unseen, for the test of the score.

Reading, fixed before any result and before the games were all here (2026-12-28), the same as for Titled Tuesday:
  1. The rating shift is chosen on TUNE alone, for each model and group (lowest log loss of the moves played).
  2. On TEST with that shift, real / expected (1.00 = right, 95% range, players drawn again 2,000 times): find = plays the engine's first choice, lose = winning chance
     lost at hard moments (stakes of 5 points or more). A model PASSES in a group if 1.00 is inside both ranges and both ranges lie within 0.80 to 1.25.
  3. Both models pass -> our score may be tested in this group. One -> not settled. None -> a correction of its own comes first. Nobody is judged in a group that has not passed.
  A group with fewer than 15 TEST players is "too few players". A range outside 0.80 to 1.25 that contains 1.00 means "too few to say", not "the model is wrong".
  Above 1.00 for "find" is the dangerous direction: honest players would look suspicious. With 20 ranges about one miss is luck even if all is right.
Limits: open for years and never closed is good evidence of honest play, not proof (no Proctor here); active players of 2026, not average ones; blitz only.
"""

import gzip
import json
import random
import sys
from datetime import UTC, datetime
from pathlib import Path
from statistics import median

import chess
import polars as pl
import titled_tuesday_check as check

SRC, OUT, MOST, EACH = Path("data/raw/chesscom_ordinary"), Path("data/analysis/chesscom_ordinary"), 100, 3
GROUPS = tuple((lo, hi, MOST, EACH, name) for lo, hi, name in ((400, 800, "400 to 799"), (800, 1200, "800 to 1199"), (1200, 1600, "1200 to 1599"), (1600, 2000, "1600 to 1999"),
                                                              (2000, 2400, "2000 to 2399"), (2400, 9999, "2400 and up")))
check.OUT, check.GROUPS = OUT, GROUPS  # the shared code reads its folder and its groups from here


def replays(moves: list[str]) -> bool:
    """False for games begun from another position, which Chess.com also files under normal chess"""
    board = chess.Board()
    try:
        for m in moves:
            board.push_uci(m)
    except ValueError:
        return False
    return True


def players() -> dict[str, list[dict]]:
    """{player: his games as the models need them}"""
    out = {}
    for f in sorted(SRC.glob("*.json.gz")):
        name, mine = f.name.removesuffix(".json.gz"), []
        for g in json.loads(gzip.decompress(f.read_bytes())):
            if "[FEN" in g["pgn"]:
                continue
            r = check.row(g, 0 if g["white"]["username"].lower() == name else 1, name)
            if r is not None:
                tc = g["time_control"]
                mine.append(r | {"tc": tc if "+" in tc else f"{tc}+0"})
        out[name] = mine
    return out


def older(skip: set[str]) -> dict[str, list[dict]]:
    """{trusted player without newer games: his settled games in the Kaggle set}"""
    sys.path.insert(0, "scripts/download")
    from chesscom_ordinary_accounts import OUT as ACCOUNTS
    from chesscom_ordinary_accounts import SRC as SET
    from chesscom_ordinary_accounts import trusted

    since = {n: datetime.fromtimestamp(a["joined"] + 365 * 86400, UTC).strftime("%Y.%m.%d") for n, a in json.loads(ACCOUNTS.read_text()).items() if trusted(a) and n not in skip}
    tc = pl.col("time_control").str.split("+")
    seconds = tc.list.get(0).cast(pl.Int64, strict=False) + 40 * tc.list.get(1, null_on_oob=True).cast(pl.Int64, strict=False).fill_null(0)
    names = list(since)
    d = pl.scan_parquet(SET).with_columns(w=pl.col("white").str.to_lowercase(), b=pl.col("black").str.to_lowercase())
    d = d.filter(pl.col("w").is_in(names) | pl.col("b").is_in(names), seconds.is_between(180, 599), pl.col("moves").str.count_matches("%clk", literal=True) >= 40).unique("URL").sort("URL").collect()
    out: dict[str, list[dict]] = {}
    for g in d.iter_rows(named=True):
        for side, name in enumerate((g["w"], g["b"])):
            if name in since and g["UTC_date"] >= since[name]:
                end = datetime.strptime(g["UTC_date"], "%Y.%m.%d").replace(tzinfo=UTC).timestamp()
                r = check.row({"pgn": g["moves"], "url": g["URL"], "end_time": end, "white": {"rating": g["white_elo"]}, "black": {"rating": g["black_elo"]}}, side, name)
                if r is not None and len(r["moves"]) == g["moves"].count("%clk"):  # fewer moves read than written: not normal chess, or a damaged game
                    out.setdefault(name, []).append(r | {"tc": g["time_control"] if "+" in g["time_control"] else f"{g['time_control']}+0"})
    return out


def choose() -> None:
    rng, found = random.Random(20261228), players()
    names, used, out, full, below = sorted(found), set(), [], [0] * len(GROUPS), 0
    rng.shuffle(names)
    old = older(set(found))
    more = sorted(old)
    rng.shuffle(more)
    names += more  # players with newer games first, the others only fill up
    new, found = len(found), found | old
    source = [[0, 0] for _ in GROUPS]
    for name in names:
        mine = [g for g in found[name] if g["game"] not in used]
        if len(mine) < EACH:
            continue
        level = median(g["elo"][g["side"]] for g in found[name])
        group = next((i for i, (lo, hi, *_) in enumerate(GROUPS) if lo <= level < hi), None)
        if group is None or full[group] == MOST:
            below += group is None
            continue
        some = rng.sample(mine, EACH)
        used |= {g["game"] for g in some}
        out += [g | {"part": ("tune", "test")[full[group] % 2], "group": group} for g in some]
        full[group] += 1
        source[group][name in old] += 1
    assert len({g["game"] for g in out}) == len(out) and all(replays(g["moves"]) for g in out)
    (OUT / "games.json").write_text(json.dumps(out))
    print(f"{new} players with newer games, {len(old)} others with settled games in the Kaggle set; {below} rated below 400 left out; {sum(full)} players and {len(out)} games chosen")
    print("players per group (newer games + Kaggle set): " + ", ".join(f"{g[4]}: {n} ({a} + {b})" for g, n, (a, b) in zip(GROUPS, full, source, strict=True)))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "engine":
        check.engine(check.games(), OUT / "engine.parquet")
    else:
        {"choose": choose, "report": check.report}.get(what, lambda: check.human(what))()
