"""The documentary's finale, as a sample: one player at a time, every game replayed, our call, then the reveal game by game. docs/post/documentary.md

    uv run python scripts/analysis/documentary_replay.py            # writes docs/post/documentary_replay.html, prints how often the sign comes up
    uv run python scripts/analysis/documentary_replay.py --page     # only the page again, from data/analysis/documentary_replay.json

OPEN players only; there is no way to ask for the locked ones here. Three players are drawn at random (fixed seed) among those with 8 to 15 games, at least 3 with help and
3 without, so nothing is picked for looking good. No names or game numbers go into the page.

The sign "Suspicious?" is for the picture only and never enters a score: the move played is the engine's first choice AND the human models (average of the two) give it
at most 5%. Near the one or two strangest such moves of a game the film slows down. Honest games get it too, and the script prints how often. Under each game: how many of the 279 honest players scored higher over about as many moves
(models/verdict.py). There is no line: the viewer makes the call.
"""

import base64
import json
import re
import sys
from pathlib import Path

import chess
import chess.svg
import numpy as np
import polars as pl

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from judge_player import judge

from fishy.models import verdict as v

OPEN, OUT, KEPT, ODD = Path("data/analysis/final_test/open"), Path("docs/post/documentary_replay.html"), Path("data/analysis/documentary_replay.json"), 0.05


def favourite(row: dict) -> str:
    a, b = json.loads(row["allie"]), json.loads(row["maia3"])
    return max(a, key=lambda m: a[m] + b.get(m, 0))


def main():
    games = {(g["game"], g["player"]): g for g in json.loads((OPEN / "games.json").read_text())}
    d = pl.read_parquet(OPEN / "engine.parquet")
    for m in v.MODELS:
        d = d.join(pl.read_parquet(OPEN / f"{m}.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    d = d.filter(pl.col("values").list.first().abs() <= v.OPEN).sort("player", "game", "ply")
    signs, players = {False: [], True: []}, {}
    for (player, game), x in d.group_by("player", "game", maintain_order=True):
        if len(x) < 10:
            continue
        g, r = games[game, player], judge(x, "lichess")
        a, b = r["models"]["allie"], r["models"]["maia3"]
        evidence, chance = (a["evidence"] + b["evidence"]) / 2, (a["chance"] + b["chance"]) / 2
        first = np.array([p == m[0] for p, m in x.select("played", "moves").iter_rows()])
        odd = first & (chance <= ODD)
        signs[g["helped"]].append((len(x), int(odd.sum())))
        board, boards = chess.Board(), []
        for m in g["moves"]:
            boards.append(board.board_fen())
            board.push_uci(m)
        boards.append(board.board_fen())
        judged = {}
        for i, row in enumerate(x.to_dicts()):
            assert row["fen"].split()[0] == boards[row["ply"]] and g["moves"][row["ply"]] == row["played"], (row["ply"], row["fen"], boards[row["ply"]])
            judged[row["ply"]] = [row["moves"][0], favourite(row), round(100 * float(chance[i]), 1), round(float(evidence[i]), 2), int(odd[i])]
        players.setdefault(player, []).append({"boards": boards, "moves": g["moves"], "judged": judged, "black": g["side"], "higher": r["main higher"], "helped": g["helped"]})
    for flag, name in ((False, "honest"), (True, "helped")):
        s = np.array(signs[flag])
        print(f"{name} games: {len(s)}; with at least one sign {100 * (s[:, 1] > 0).mean():.0f}%; signs per 100 judged moves {100 * s[:, 1].sum() / s[:, 0].sum():.1f}")
    fit = sorted(p for p, gs in players.items() if 8 <= len(gs) <= 15 and 3 <= sum(g["helped"] for g in gs) <= len(gs) - 3)
    rng = np.random.default_rng(20261230)
    chosen = [players[p] for p in rng.choice(fit, 3, replace=False)]
    for gs in chosen:
        rng.shuffle(gs)
        print("drawn:", len(gs), "games;", ", ".join(f"{g['higher']}{' HELPED' if g['helped'] else ''}" for g in sorted(gs, key=lambda g: g["higher"])), "(honest players higher, of 279)")
    print(f"drawn among {len(fit)} open players")
    KEPT.write_text(json.dumps(chosen, separators=(",", ":")))
    page()


def page():
    pieces = {p: base64.b64encode(re.sub(r"<svg ", '<svg width="180" height="180" ', re.sub(r' width="45"| height="45"', "", chess.svg.piece(chess.Piece.from_symbol(p))), count=1).encode()).decode()
              for p in "KQRBNPkqrbnp"}
    html = (HERE / "documentary_replay.template.html").read_text()
    assert html.count("/*DATA*/null") == 1
    OUT.write_text(html.replace("/*DATA*/null", json.dumps({"players": json.loads(KEPT.read_text()), "pieces": pieces}, separators=(",", ":"))))
    print(OUT, len(OUT.read_text()) // 1000, "kB")


if __name__ == "__main__":
    page() if "--page" in sys.argv else main()
