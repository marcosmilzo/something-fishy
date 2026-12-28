"""How many Lichess accounts that the site marked does our score notice? A noisy label, but the only look at likely real cheaters. docs/player-score.md

    uv run python scripts/analysis/marked_accounts_score.py choose              # after marked_accounts_count.py and scripts/download/marked_accounts_ask.py
    sh scripts/locked_run.sh data/analysis/marked_score .venv/bin/python scripts/analysis/marked_accounts_score.py allie compute       # and maia3
    caffeinate -i nice -n 5 uv run python scripts/analysis/marked_accounts_score.py engine
    uv run python scripts/analysis/marked_accounts_score.py allie test | tee data/analysis/marked_score/test_allie.txt                 # and maia3

Players: 200 at random among the accounts marked today, no computers, with at least 10 usable blitz games in the file of May 2026 (rated, 40 half-moves, all clock
times); the last 10 of them, because they are nearest to the mark. The file's marks are from 2 June 2026.
Line: the 1% line from the 279 honest Lichess players with 10 games each (honest_line.py), unchanged. Nothing is fitted on marked accounts.
Groups by facts that say nothing about the quality of the moves (the owner's decision on labels): age of the account at its last game here; quick losses, a sign of
losing on purpose: at least 15% of the account's blitz games in the file lost within 30 half-moves; rating.

Reading, fixed before any score was computed (2026-12-28). Allie and Maia-3 must agree, else "not settled":
  1. The score SEES the marked accounts as a group if the lower end of the 95% range (Clopper-Pearson) of accounts above the 1% line is above 5%, five times what
     honest players give. Otherwise it says little about them.
  2. The share is NOT a detection rate: a mark can be for other reasons than engine help, and a cheater need not cheat in these games. No account is called a cheater.
  3. Groups are shown, not judged. Expected if the score measures help: fewer above the line among accounts with many quick losses.
Limits: the file holds only games that were analysed on Lichess, often because they looked suspicious, so these games may show more than an average game of such an
account; Lichess marks partly from accuracy, so its marks and our score are not fully independent; ten games.
"""

import io
import json
import random
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import chess.pgn
import numpy as np
import polars as pl
import titled_tuesday_check as check
import titled_tuesday_score as score

OUT, PEOPLE, GAMES, DAY = Path("data/analysis/marked_score"), 200, 10, 86400e3
SRC = "data/external/0x64RT-tosviolation/lichess_db_standard_rated_2026-05_flagged_games.pgn.zst"


def choose() -> None:
    a = pl.read_parquet("data/external/lichess/marked_2026-05.parquet").filter("marked", pl.col("title").fill_null("") != "BOT")
    d = pl.read_parquet("data/analysis/marked_games.parquet").filter(pl.col("event").str.contains("(?i)rated"), pl.col("white") != pl.col("black"))
    sides = [d.with_columns(id=pl.col(s).str.to_lowercase(), side=pl.lit(k), lost=(pl.col("result") == r) & (pl.col("clocks") <= 30)) for k, (s, r) in enumerate((("white", "0-1"), ("black", "1-0")))]
    d = pl.concat(sides).join(a.select("id", "created"), on="id")
    quick = dict(d.group_by("id").agg(pl.col("lost").mean()).rows())
    ok = d.filter(pl.col("clocks") >= 40).sort("id", "date", "time")
    names = sorted(ok.group_by("id").len().filter(pl.col("len") >= GAMES + 5)["id"].to_list())  # five to spare for damaged games
    chosen = random.Random(20261228).sample(names, min(PEOPLE, len(names)))
    want = ok.filter(pl.col("id").is_in(chosen))
    ids, texts, now = set(want["game"]), {}, []

    def keep(lines):
        text = "".join(lines)
        if (m := re.search(r'\[Site "[^"]*/(\w+)"\]', text)) and m[1] in ids:
            texts[m[1]] = text

    with subprocess.Popen(["zstdcat", SRC], stdout=subprocess.PIPE) as p:
        for line in io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace"):
            if line.startswith("[Event "):
                keep(now)
                now = []
            now.append(line)
        keep(now)
    out, used, few = [], set(), 0
    for name in chosen:
        mine = []
        for r in want.filter(pl.col("id") == name).reverse().iter_rows(named=True):
            g = chess.pgn.read_game(io.StringIO(texts[r["game"]]))
            nodes = list(g.mainline())
            clocks = [n.clock() for n in nodes]
            row = {"game": r["game"], "player": name, "date": r["date"], "time": r["time"], "tc": r["tc"], "elo": [int(r["white_elo"]), int(r["black_elo"])], "side": r["side"], "moves": [n.move.uci() for n in nodes], "clocks": clocks}
            if r["game"] in used or len(nodes) < 40 or None in clocks or "FEN" in g.headers or not len(score.positions([row])):
                continue
            mine.append(row | {"group": 0, "age": (datetime.strptime(r["date"], "%Y.%m.%d").replace(tzinfo=UTC).timestamp() * 1000 - r["created"]) / DAY, "quick": quick[name]})
            if len(mine) == GAMES:
                break
        if len(mine) < GAMES:
            few += 1
            continue
        used |= {g["game"] for g in mine}
        out += mine
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "games.json").write_text(json.dumps(out))
    print(f"{len(a)} marked accounts asked about, {len(names)} with enough games; {len(out) // GAMES} chosen with {len(out)} games, {few} dropped for damaged games")


def test() -> None:
    import player_score_few_moves as few
    from honest_line import IN
    from honest_set_test import MODEL, SCORES, exact

    from fishy.eval.real_line import tail_line
    from fishy.models.player_score import account_score

    about, main = {g["player"]: (g["age"], g["quick"]) for g in reversed(json.loads((OUT / "games.json").read_text()))}, SCORES[0]
    new = few.Set(score.load_all(OUT))
    players = list(dict.fromkeys(new.who))
    index = [np.flatnonzero(new.who == p) for p in players]
    own, lichess = new.scores(new.table[:, 0]), pl.read_parquet(IN / f"line_players_{MODEL}.parquet")
    value = {s: np.array([account_score(own[s][:, None, i])[0] for i in index]) for s in SCORES}
    line = {(s, r): tail_line(lichess[s].to_numpy(), r) for s in SCORES for r in (0.01, 0.001)}
    age, quick, elo = np.array([about[p][0] for p in players]), np.array([about[p][1] for p in players]), np.array([new.elo[i].mean() for i in index])
    pl.DataFrame({"player": players, "rating": elo, "age": age, "quick": quick} | value).write_parquet(OUT / f"players_{MODEL}.parquet")
    print(f"# Accounts marked by Lichess, detector {MODEL}: {len(players)} accounts, {new.n} games with open positions, last 10 in May 2026")
    print(f"Median score {np.median(value[main]):+.2f}, honest players {lichess[main].median():+.2f}; 1% line {line[main, 0.01]:.2f}\n")
    print("| Marked accounts | Accounts | above the 1% line, main score | above 0.1% | only critical moves, 1% |\n|---|---:|---:|---:|---:|")
    groups = {"**all**": age > -1e9, "account younger than 30 days": age < 30, "30 days to 1 year": (age >= 30) & (age < 365), "older than 1 year": age >= 365, "many quick losses": quick >= 0.15, "few quick losses": quick < 0.15,
              "rated below 1600": elo < 1600, "1600 to 1999": (elo >= 1600) & (elo < 2000), "2000 to 2399": (elo >= 2000) & (elo < 2400), "2400 and up": elo >= 2400}
    for name, g in groups.items():
        n = int(g.sum())
        if n:
            cells = []
            for s, r in ((main, 0.01), (main, 0.001), (SCORES[2], 0.01)):
                k = int((value[s][g] > line[s, r]).sum())
                cells.append("{} = {:.0f}% ({:.0f} to {:.0f})".format(k, 100 * k / n, *exact(k, n)))
            print(f"| {name} | {n} | {' | '.join(cells)} |")
    lo = exact(int((value[main] > line[main, 0.01]).sum()), len(players))[0]
    print(f"\n**Reading, {MODEL}:** " + ("the score sees the marked accounts as a group" if lo > 5 else "the score says little about them"))


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "choose":
        choose()
    elif what == "engine":
        for gs, path in score.parts(OUT, "engine"):
            check.engine(gs, path)
            sys.stdout.flush()
    elif sys.argv[2] == "compute":
        score.human(what, OUT)
    else:
        test()
