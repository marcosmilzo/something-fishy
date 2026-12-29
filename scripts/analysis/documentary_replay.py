"""The documentary's finale, as a sample: one player at a time, the games replayed, our guess, what the program saw, then the truth game by game. docs/post/documentary.md

    uv run python scripts/analysis/documentary_replay.py            # three OPEN players: writes docs/post/documentary_replay.html
    uv run python scripts/analysis/documentary_replay.py --page     # only the page again, after a change of the template
    uv run python scripts/analysis/documentary_replay.py rehearsal  # all open players with enough games, exactly as it will run for the locked ones
    uv run python scripts/analysis/documentary_replay.py locked --owner-said-yes   # only after final_test.py locked has finished; all locked players with enough games

The last two write data/analysis/final_test/PART/replay.html (local only). ``locked`` computes nothing new, needs the finished final test, and prints neither result nor truth:
only where the page is. The page itself holds the truth, so nobody reads its source before the reveal. Who and what is shown is drawn at random without looking at the truth: players with at least 8 judged games,
in random order, at most 15 games each. The film slows down twice per player, at the two moves with the most evidence for help that are also the engine's first choice; so it
slows down for honest play too and gives nothing away. No names or game numbers go into the page.
Under each game: how many of the 279 honest players scored higher over about as many moves (models/verdict.py). There is no line: the viewer guesses.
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

OPEN, OUT, KEPT = Path("data/analysis/final_test/open"), Path("docs/post/documentary_replay.html"), Path("data/analysis/documentary_replay.json")
PLAYERS, LEAST, MOST = 3, 8, 15


def favourite(row: dict) -> str:
    a, b = json.loads(row["allie"]), json.loads(row["maia3"])
    return max(a, key=lambda m: a[m] + b.get(m, 0))


def main(folder: Path = OPEN, out: Path = OUT, kept: Path = KEPT, players: int = PLAYERS) -> None:
    games = {(g["game"], g["player"]): g for g in json.loads((folder / "games.json").read_text())}
    d = pl.read_parquet(folder / "engine.parquet")
    for m in v.MODELS:
        d = d.join(pl.read_parquet(folder / f"{m}.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    d = d.filter(pl.col("values").list.first().abs() <= v.OPEN).sort("player", "game", "ply")
    names = {}
    for (player, game), x in d.group_by("player", "game", maintain_order=True):
        if len(x) >= 10:
            names.setdefault(player, []).append((game, x))
    rng = np.random.default_rng(20261230)
    order = rng.permutation(sorted(p for p, gs in names.items() if len(gs) >= LEAST))
    chosen = [[replay(games[names[p][i][0], p], names[p][i][1]) for i in rng.permutation(len(names[p]))[:MOST]] for p in order[:players]]
    kept.write_text(json.dumps(chosen, separators=(",", ":")))
    print(f"{len(chosen)} of {len(order)} players with {LEAST} games or more; games shown: {[len(c) for c in chosen]}")
    page(out, kept)


def replay(g: dict, x: pl.DataFrame) -> dict:
    r = judge(x, "lichess")
    a, b = r["models"]["allie"], r["models"]["maia3"]
    evidence, chance = (a["evidence"] + b["evidence"]) / 2, (a["chance"] + b["chance"]) / 2
    board, boards = chess.Board(), []
    for m in g["moves"]:
        boards.append(board.board_fen())
        board.push_uci(m)
    judged = {}
    for i, row in enumerate(x.to_dicts()):
        assert row["fen"].split()[0] == boards[row["ply"]] and g["moves"][row["ply"]] == row["played"]
        judged[row["ply"]] = [row["moves"][0], favourite(row), round(100 * float(chance[i]), 1), round(float(evidence[i]), 2)]
    return {"boards": boards, "moves": g["moves"], "judged": judged, "black": g["side"], "higher": r["main higher"], "helped": g["helped"]}


def page(out: Path = OUT, kept: Path = KEPT) -> None:
    pieces = {p: base64.b64encode(re.sub(r"<svg ", '<svg width="180" height="180" ', re.sub(r' width="45"| height="45"', "", chess.svg.piece(chess.Piece.from_symbol(p))), count=1).encode()).decode()
              for p in "KQRBNPkqrbnp"}
    html = (HERE / "documentary_replay.template.html").read_text()
    assert html.count("/*DATA*/null") == 1
    out.write_text(html.replace("/*DATA*/null", json.dumps({"players": json.loads(kept.read_text()), "pieces": pieces}, separators=(",", ":"))))
    print(out, len(out.read_text()) // 1000, "kB")


if __name__ == "__main__":
    part = next((a for a in sys.argv[1:] if not a.startswith("--")), "")
    if part not in ("", "rehearsal", "locked"):
        raise SystemExit("nothing, rehearsal or locked")
    if part:
        folder = OPEN.parent / ("locked" if part == "locked" else "open")
        if part == "locked" and ("--owner-said-yes" not in sys.argv or not (folder / "result.json").exists()):
            raise SystemExit("the locked replay is made after the final test has finished, with --owner-said-yes")
        main(folder, folder / "replay.html", folder / "replay.json", players=99)
    elif "--page" in sys.argv:
        page()
    else:
        main()
