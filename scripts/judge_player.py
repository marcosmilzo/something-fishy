"""One player's games in, one answer out: a score and how many honest players scored higher, or cannot judge. The owner's final rules (docs/DECISIONS.md).

    caffeinate -i nice -n 5 uv run python scripts/judge_player.py GAMES.pgn --player NAME --site lichess        # or --site chesscom [--title GM]

GAMES.pgn: that player's games as the site exports them, with clock times. Only rated standard blitz games of 40 half-moves or more count; the newest 25 are used.
Everything runs on this computer; the two human models run locked in (scripts/locked_run.sh): no internet, no personal files.
Saves every step in data/analysis/judge/SITE_NAME/ (not committed). Run again with the same games: finished steps are kept.

The answer is a sign to look closer, never proof that anyone cheated.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from io import StringIO
from pathlib import Path

import chess
import chess.pgn
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent / "analysis"))
from honest_set_run import positions

from fishy.models import verdict as v
from fishy.models.correction import Options
from fishy.models.player_score import explain

OUT, SHOWN_MOVES = Path("data/analysis/judge"), 10


def read_games(pgn: str, name: str, site: str) -> list[dict]:
    """The usable games of this player, oldest first."""
    out, stream = {}, StringIO(pgn)
    while (g := chess.pgn.read_game(stream)) is not None:
        h, nodes = g.headers, list(g.mainline())
        sides = [h.get(c, "").lower() for c in ("White", "Black")]
        clocks = [n.clock() for n in nodes]
        ratings = [h.get("WhiteElo", ""), h.get("BlackElo", "")]
        if name.lower() not in sides or h.get("Variant", "Standard") not in ("Standard", "From Position") or "FEN" in h or "Casual" in h.get("Event", ""):
            continue
        if len(nodes) < 40 or None in clocks or g.errors or not all(x.isdigit() for x in ratings) or not v.is_blitz(h.get("TimeControl", ""), site):
            continue
        side, moves = sides.index(name.lower()), [n.move.uci() for n in nodes]
        link = h.get("Link", h.get("Site", "")).rstrip("/").rsplit("/", 1)[-1]
        key = link if link.isalnum() and len(link) >= 8 else hashlib.sha1((h.get("UTCDate", "") + h.get("UTCTime", "") + " ".join(moves)).encode()).hexdigest()[:12]
        out[key] = {"game": key, "player": name.lower(), "date": h.get("UTCDate", h.get("Date", "")), "time": h.get("UTCTime", ""), "tc": h["TimeControl"],
                    "elo": [int(x) for x in ratings], "side": side, "moves": moves, "clocks": clocks}
    return sorted(out.values(), key=lambda g: (g["date"], g["time"], g["game"]))


def in_file(pgn: str, name: str) -> tuple[int, bool]:
    """(games of this name in the file, usable or not; whether the file marks them as a computer account)."""
    found, bot, stream = 0, False, StringIO(pgn)
    while (h := chess.pgn.read_headers(stream)) is not None:
        for colour in ("White", "Black"):
            if h.get(colour, "").lower() == name.lower():
                found += 1
                bot = bot or h.get(f"{colour}Title", "").upper() == "BOT"
    return found, bot


def newest(games: list[dict], site: str, title: str) -> tuple[list[dict], str, str, str]:
    """The games to judge, and route(). A titled Chess.com player from 2400 up is judged on the 5-minute games alone."""
    if site == "chesscom" and title and games and np.mean([g["elo"][g["side"]] for g in games[-v.MOST:]]) >= 2400:
        games = [g for g in games if g["tc"] in ("300", "300+0")]
    games = games[-v.MOST:]
    return games, *v.route(site, title, [g["elo"][g["side"]] for g in games], [g["tc"] for g in games])


def step(what: str, folder: Path) -> None:
    """One of the three slow steps: engine, allie or maia3."""
    games, about = json.loads((folder / "games.json").read_text()), json.loads((folder / "about.json").read_text())
    path = folder / f"{what}.parquet"
    if what == "engine":
        from titled_tuesday_check import engine

        engine(games, path)
        return
    moved = v.shift(what, about["path"], about["rating"])
    games = [g | {"elo": [e + moved for e in g["elo"]]} for g in games]
    if what == "allie":
        import torch
        from allie_predict import WEIGHTS, read, reference

        torch.set_num_threads(4)
        net = reference.Engine(WEIGHTS, device="cpu").ref
        d = pl.DataFrame([r for g in games for r in read(net, g)]).select("game", "player", "ply", "allie")
    else:
        from maia3_predict import predict

        d = positions(games)
        d = d.select("game", "player", "ply").with_columns(maia3=pl.Series([json.dumps(p) for p in predict(d.to_dicts(), "mps")]))
    d.write_parquet(path)


def judge(d: pl.DataFrame, path: str, rating: float | None = None) -> dict:
    """``d``: the open positions of one player, sorted by date and ply, with engine values and both models' chances.

    ``rating``: the one the human models were asked with (the slow steps use it too); the mean over ``d`` if not given.
    """
    game = d.select(pl.struct("player", "game").rle_id()).to_series().to_numpy()
    games = int(game[-1]) + 1
    rating = float(d["elo"].mean()) if rating is None else rating
    out = {"games": games, "moves": len(d), "models": {}}
    for model in v.MODELS:
        o = Options.read(d[model].to_list(), d["moves"].to_list(), d["values"].to_list(), d["elo"].to_numpy(), d["clock"].to_numpy(), d["played"].to_list())
        chance = v.chances(o, model, path, v.shift(model, path, rating))
        main_, second, evidence = v.per_game(o, chance, game)
        out["models"][model] = {"main": v.total(main_), "second": v.total(second), "story": explain(main_), "per game": main_, "evidence": evidence, "chance": chance[o.played]}
    for s in ("main", "second"):
        out[s] = float(np.mean([x[s] for x in out["models"].values()]))
        out[f"{s} higher"], out["honest"] = v.scored_higher(out[s], s, len(d))
    return out


def report(d: pl.DataFrame, r: dict, group: str, path: str, rating: float) -> str:
    text = [f"# Score {r['main']:+.2f}: {r['main higher']} of {r['honest']} honest players scored higher over about as many moves", "",
            f"Games judged: {r['games']}, moves judged: {r['moves']}. Rating group: {group}. The higher the score, the more the moves look like engine help. Never proof that anyone cheated."]
    text.append("Compared with long-standing, very active Lichess accounts: a new or fast-improving player can score high without cheating.")
    if path == "ordinary" and rating >= 1200:
        text.append("**Warning:** for ordinary Chess.com players from 1200 up, the human models missed their pass mark by little.")
    elif path == "ordinary" and rating >= 800:
        text.append("**Warning:** honest ordinary Chess.com players rated 800 to 1199 look unusual more often than they should.")
    text += ["", "| | Score | Honest players who scored higher | Allie | Maia-3 |", "|---|---:|---:|---:|---:|"]
    for s, name in (("main", "All moves"), ("second", "3 most critical moves of each game")):
        each = " | ".join(f"{r['models'][m][s]:+.2f}" for m in v.MODELS)
        text.append(f"| {name} | {r[s]:+.2f} | {r[s + ' higher']} of {r['honest']} | {each} |")
    shares = ", ".join(f"{m} {100 * x['story']['share']:.0f}%" for m, x in r["models"].items())
    text += ["", f"If there was help, the likely share of helped moves: {shares}.", "",
             f"## The {SHOWN_MOVES} moves that count most", "",
             "| Game | Date | Move | Played | Chance an honest player plays it: Allie | Maia-3 | Evidence (both, averaged) |", "|---|---|---:|---|---:|---:|---:|"]
    a, b = r["models"]["allie"], r["models"]["maia3"]
    both = (a["evidence"] + b["evidence"]) / 2
    for i in np.argsort(-both)[:SHOWN_MOVES]:
        row = d.row(int(i), named=True)
        board = chess.Board(row["fen"])
        number = f"{board.fullmove_number}{'.' if board.turn else '...'}"
        text.append(f"| {row['game']} | {row['date']} | {number} | {board.san(chess.Move.from_uci(row['played']))} | {100 * a['chance'][i]:.0f}% | {100 * b['chance'][i]:.0f}% | {both[i]:+.2f} |")
    return "\n".join(text) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pgn", type=Path, nargs="?")
    ap.add_argument("--player")
    ap.add_argument("--site", choices=("lichess", "chesscom"))
    ap.add_argument("--title", default="", help="such as GM; BOT for a computer account")
    ap.add_argument("--step", nargs=2, metavar=("WHAT", "FOLDER"), help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.step:
        step(a.step[0], Path(a.step[1]))
        return
    if not (a.pgn and a.player and a.site):
        ap.error("GAMES.pgn, --player and --site are needed")
    if not a.player.replace("-", "").replace("_", "").isalnum():
        ap.error("a player's name has only letters, digits, - and _")
    pgn = a.pgn.read_text()
    found, bot = in_file(pgn, a.player)
    if not found:
        print(f"CANNOT JUDGE: no game of {a.player} in this file (is the name spelled as in the file?)")
        return
    if bot:
        a.title = "BOT"
    games, path, group, reason = newest(read_games(pgn, a.player, a.site), a.site, a.title)
    if not path:
        print(f"CANNOT JUDGE: {reason}")
        return
    folder = OUT / f"{a.site}_{a.player.lower()}"
    folder.mkdir(parents=True, exist_ok=True)
    about = {"path": path, "rating": float(np.mean([g["elo"][g["side"]] for g in games])), "title": a.title}
    text = json.dumps([about, games])
    if not (folder / "key").exists() or (folder / "key").read_text() != hashlib.sha1(text.encode()).hexdigest():
        for old in folder.glob("*.parquet"):  # other games than last time: everything is computed again
            old.unlink()
    (folder / "games.json").write_text(json.dumps(games))
    (folder / "about.json").write_text(json.dumps(about))
    (folder / "key").write_text(hashlib.sha1(text.encode()).hexdigest())
    me = str(Path(__file__).resolve().relative_to(Path.cwd()))
    for what in ("allie", "maia3", "engine"):
        if (folder / f"{what}.parquet").exists():
            continue
        print(f"{what} ...", file=sys.stderr, flush=True)
        locked = ["sh", "scripts/locked_run.sh", str(folder), ".venv/bin/python"] if what != "engine" else [sys.executable]
        subprocess.run([*locked, me, "--step", what, str(folder)], check=True)
    d = pl.read_parquet(folder / "engine.parquet")
    size = len(d)
    for m in v.MODELS:
        d = d.join(pl.read_parquet(folder / f"{m}.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    assert len(d) == size
    d = d.filter(pl.col("values").list.first().abs() <= v.OPEN).sort("date", "time", "game", "ply")
    left = d["game"].n_unique() if len(d) else 0
    if left < v.FEWEST:
        print(f"CANNOT JUDGE: only {left} games had open positions, {v.FEWEST} needed")
        return
    result = report(d, judge(d, path, about["rating"]), group, path, about["rating"])
    (folder / "report.md").write_text(result)
    print(result)


if __name__ == "__main__":
    main()
