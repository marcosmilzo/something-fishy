"""The final test: does the finished detector work on the 17 locked ChessFraud players as it does on the 32 open ones? Run once on the locked players.

    caffeinate -i nice -n 5 uv run python scripts/analysis/final_test.py open | tee data/analysis/final_test/open.txt
    caffeinate -i nice -n 5 uv run python scripts/analysis/final_test.py locked --owner-said-yes | tee data/analysis/final_test/locked.txt

``open`` is the rehearsal and gives the numbers the locked players are held against. ``locked`` refuses to start without --owner-said-yes, and refuses a
second time once its report exists. Every step runs through the finished command (judge_player.py): same positions, engine, models, score and count.
ChessFraud: 5-minute games without increment, judged as Lichess games. A game is "helped" if the player had help in it (is_cheating_player_game).

A. ONE GAME AT A TIME: every game with 10 open positions or more gets the score; AUC of helped against honest games. 95% range: players drawn again 2,000 times.
B. THE TOOL AS IT IS: for each player his helped games together, and apart from them his honest games together (at most 25 of each, drawn with a fixed seed,
   10 needed), judged like one account: score, and how many of the 279 honest players scored higher over about as many judged moves. (Until the peer review of
2026-12-29 the honest players were taken over the same number of games; changed before any locked game was computed.)

Reading, fixed before any locked game was computed (2026-12-29):
1. DETECTION is confirmed if the AUC of A on the locked players is at most 10 points below the AUC on the open players.
2. HONEST GAMES are left alone if at most 1 of the honest sets of B has 3 or fewer honest players above it (about the top 1%).
3. HELPED SETS: the share with 3 or fewer above, and with 28 or fewer (the top 10%), is reported next to the open players'. No pass mark: there are only
   a few such sets.
The final test is passed if 1 and 2 hold. Whatever comes out is reported, and nothing in the detector is changed afterwards on the strength of it.
Limits: volunteers told to cheat, with an engine of the same family as ours; 17 players, so wide ranges and very few honest sets (the false alarm evidence
is the honest Lichess and Chess.com players); not played on Lichess; the open players were used in many earlier tests.
"""

import json
import sys
from pathlib import Path

import chess
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent))
from honest_set_run import positions
from judge_player import judge, step

from fishy.models import verdict as v

OUT, DECISIONS, rng = Path("data/analysis/final_test"), 10, np.random.default_rng(20261229)


def games(part: str) -> list[dict]:
    """The games of these players, in the command's format. Opponents' rows are read for their moves and clocks only."""
    full = pl.read_parquet("data/external/chessfraud/full.parquet")
    clock = {(g[:-2], h): c for g, h, c in full.select("game_id", "half_move", "clock_remaining_time").iter_rows()}
    mine = full.filter(pl.col("player_id").is_in(json.loads(Path("configs/chessfraud_split.json").read_text())[part])).sort("game_id", "half_move")
    out = []
    for (g,), d in mine.group_by("game_id", maintain_order=True):
        r, board, moves = d.to_dicts(), chess.Board(), []
        for x in r:
            if board.fen() != x["position_before"]:  # the opponent's move in between
                found = [m for m in board.legal_moves if (board.push(m), board.fen() == x["position_before"], board.pop())[1]]
                assert len(found) == 1, (g, x["half_move"])
                moves.append(found[0].uci())
                board.push(found[0])
            moves.append(x["move_player"])
            board.push_uci(x["move_player"])
        side, elo = int(r[0]["player_color"] != "white"), [r[0]["player_elo"], r[0]["opponent_elo"]]
        row = {"game": g, "player": str(r[0]["player_id"]), "date": "", "time": "", "tc": r[0]["time_control"], "elo": elo[::-1] if side else elo, "side": side, "moves": moves,
               "clocks": [clock.get((g[:-2], i + 1)) for i in range(len(moves))], "helped": bool(r[0]["is_cheating_player_game"])}
        own = row["clocks"][side::2]
        if len(moves) >= 40 and None not in own and len(positions([row])):
            out.append(row)
    return out


def main(part: str) -> None:
    folder = OUT / part
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "games.json").exists():
        gs = games(part)
        (folder / "games.json").write_text(json.dumps(gs))
        (folder / "about.json").write_text(json.dumps({"path": "lichess", "rating": float(np.mean([g["elo"][g["side"]] for g in gs])), "title": ""}))
    me = str(Path("scripts/judge_player.py"))
    for what in ("allie", "maia3", "engine"):
        if (folder / f"{what}.parquet").exists():
            continue
        print(f"{what} ...", file=sys.stderr, flush=True)
        if what == "engine":
            step(what, folder)
        else:
            import subprocess

            subprocess.run(["sh", "scripts/locked_run.sh", str(folder), ".venv/bin/python", me, "--step", what, str(folder)], check=True)
    report(part, folder)


def report(part: str, folder: Path) -> None:
    helped = {(g["game"], g["player"]): g["helped"] for g in json.loads((folder / "games.json").read_text())}
    d = pl.read_parquet(folder / "engine.parquet")
    size = len(d)
    for m in v.MODELS:
        d = d.join(pl.read_parquet(folder / f"{m}.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    assert len(d) == size
    d = d.filter(pl.col("values").list.first().abs() <= v.OPEN).sort("player", "game", "ply")
    one = []
    for (player, game), g in d.group_by("player", "game", maintain_order=True):
        if len(g) >= DECISIONS:
            one.append((player, helped[game, player], judge(g, "lichess")["main"]))
    who, bad, score = (np.array(x) for x in zip(*one, strict=True))
    people, at = np.unique(who, return_inverse=True)
    pair = (score[bad][:, None] > score[~bad]) + 0.5 * (score[bad][:, None] == score[~bad])
    m = np.zeros((len(people), len(people)))
    np.add.at(m, (at[bad][:, None], at[~bad][None]), pair)
    draws = rng.multinomial(len(people), np.ones(len(people)) / len(people), 2000).astype(float)
    count = lambda use: np.bincount(at[use], minlength=len(people)).astype(float)  # noqa: E731
    boot = ((draws @ m) * draws).sum(1) / ((draws @ count(bad)) * (draws @ count(~bad)))
    auc = 100 * pair.mean()
    lo, hi = 100 * np.nanpercentile(boot, [2.5, 97.5])
    print(f"# Final test, {part} players: {len(people)} players, {bad.sum()} helped and {(~bad).sum()} honest games\n")
    print(f"A. One game at a time: AUC {auc:.0f}% ({lo:.0f} to {hi:.0f})")
    print("\nB. The tool as it is, sets of 10 to 25 games\n| Sets | Number | 3 or fewer of 279 scored higher | 28 or fewer | median score |\n|---|---:|---:|---:|---:|")
    sets, top = np.random.default_rng(1), {}
    for flag, name in ((False, "honest games"), (True, "helped games")):
        higher, scores = [], []
        for player in people:
            names = sorted(g for (g, p), h in helped.items() if p == player and h == flag)
            names = list(sets.permutation(names)[: v.MOST])
            x = d.filter(pl.col("player") == player, pl.col("game").is_in(names))
            if x["game"].n_unique() >= v.FEWEST:
                r = judge(x.sort("game", "ply"), "lichess")
                higher.append(r["main higher"])
                scores.append(r["main"])
        h = np.array(higher)
        top[flag] = int((h <= 3).sum())
        print(f"| {name} | {len(h)} | {(h <= 3).sum()} | {(h <= 28).sum()} | {np.median(scores):+.2f} |" if len(h) else f"| {name} | 0 | | | |")
    (folder / "result.json").write_text(json.dumps({"auc": auc, "honest_top": top[False]}))
    if part == "locked":
        before = json.loads((OUT / "open" / "result.json").read_text())["auc"]
        detect, honest = auc >= before - 10, top[False] <= 1
        print(f"\n**Reading:** detection {'confirmed' if detect else 'NOT confirmed'} (AUC {auc:.0f}% against {before:.0f}% on the open players); honest games {'left alone' if honest else 'NOT left alone'} "
              f"({top[False]} honest sets in the top 1%). The final test is {'PASSED' if detect and honest else 'NOT PASSED'}.")


if __name__ == "__main__":
    part = sys.argv[1]
    if part not in ("open", "locked"):
        raise SystemExit("open or locked")
    if part == "locked":
        if "--owner-said-yes" not in sys.argv:
            raise SystemExit("the locked players are opened once: --owner-said-yes, after the owner has seen the reading")
        if (OUT / "locked" / "result.json").exists():
            raise SystemExit("the final test has been run: its report is data/analysis/final_test/locked.txt")
        assert (OUT / "open" / "result.json").exists(), "rehearse on the open players first"
    main(part)
