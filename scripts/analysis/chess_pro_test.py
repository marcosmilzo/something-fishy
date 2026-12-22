"""Blind test of the chess-pro skill on positions with known answers.

    # 20 positions: 10 Lichess puzzles + 10 quiet positions from real games
    uv run python scripts/analysis/chess_pro_test.py select --out DIR
    # score one or more answer files against DIR/key.json
    uv run python scripts/analysis/chess_pro_test.py score --key DIR/key.json ANSWERS.json ...

The puzzle file is streamed: only the first few MB are fetched. questions.json holds FEN + rating only;
key.json must stay out of reach of whoever answers.
"""

import argparse
import csv
import json
import math
import random
import statistics
from pathlib import Path

import chess
import chess.engine
import chess.pgn

from fishy.features.engine import MATE_CP, open_stockfish
from fishy.features.human import move_probabilities, open_maia
from fishy.ingest.lichess_dump import _text_stream

PUZZLES = "https://database.lichess.org/lichess_db_puzzle.csv.zst"
REF = chess.engine.Limit(nodes=5_000_000)


def wp(score: chess.engine.PovScore) -> float:
    return 100 / (1 + math.exp(-0.00368208 * score.relative.score(mate_score=MATE_CP)))


def pick_puzzles(n: int, rng: random.Random, pool: int = 5000) -> list[dict]:
    rows = []
    for fh in _text_stream(PUZZLES):
        for row in csv.DictReader(fh):
            if 1100 <= int(row["Rating"]) <= 1900:
                rows.append(row)
            if len(rows) >= pool:
                break
    out = []
    for row in rng.sample(rows, n):
        b = chess.Board(row["FEN"])
        first, answer = row["Moves"].split()[:2]
        b.push_uci(first)
        out.append({"fen": b.fen(), "rating": round(int(row["Rating"]), -2), "source": f"puzzle {row['PuzzleId']}",
                    "solution": answer})
    return out


def pick_quiet(n: int, rng: random.Random, pgn: Path) -> list[dict]:
    """Balanced middlegame positions whose best move is quiet and has few equals."""
    cands = []
    with open(pgn) as fh:
        while (g := chess.pgn.read_game(fh)) is not None:
            b, spots = g.board(), []
            for ply, mv in enumerate(g.mainline_moves(), 1):
                b.push(mv)
                if ply >= 20 and b.legal_moves.count() >= 15 and not b.is_check():
                    spots.append(b.copy(stack=False))
            if spots:
                b = rng.choice(spots)
                elo = int(g.headers["WhiteElo" if b.turn else "BlackElo"])
                cands.append((b, min(1900, max(1100, round(elo, -2))), g.headers["Site"]))
    rng.shuffle(cands)
    out = []
    with open_stockfish(threads=8, hash_mb=256) as sf:
        for b, elo, site in cands:
            infos = sf.analyse(b, chess.engine.Limit(nodes=500_000), multipv=5)
            best, vals = infos[0]["pv"][0], [wp(i["score"]) for i in infos]
            quiet = not b.is_capture(best) and not b.gives_check(best) and not best.promotion
            if quiet and 25 <= vals[0] <= 75 and vals[0] - vals[3] > 4:
                out.append({"fen": b.fen(), "rating": elo, "source": site, "solution": None})
                if len(out) == n:
                    break
    return out


def select(args) -> None:
    rng = random.Random(args.seed)
    items = pick_puzzles(10, rng) + pick_quiet(10, rng, args.pgn)
    rng.shuffle(items)
    with open_stockfish(threads=8, hash_mb=512) as sf:
        for k, it in enumerate(items, 1):
            b = chess.Board(it["fen"])
            info = sf.analyse(b, REF)
            it.update(id=k, best=info["pv"][0].uci(), best_wp=round(wp(info["score"]), 1))
            with open_maia(it["rating"]) as maia:
                it["maia"] = {m.uci(): round(p, 4) for m, p in move_probabilities(maia, b).items()}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "key.json").write_text(json.dumps(items, indent=1))
    qs = [{"id": it["id"], "fen": it["fen"], "rating": it["rating"]} for it in items]
    (args.out / "questions.json").write_text(json.dumps(qs, indent=1))
    print(f"wrote {len(items)} positions to {args.out}")
    agree = [it["solution"] == it["best"] for it in items if it["solution"]]
    print(f"puzzle solution = reference best move: {sum(agree)}/{len(agree)}")


def claim_ok(fen: str, c: dict) -> bool:
    """Check one concrete claim about the board."""
    b = chess.Board(fen)
    try:
        if c["type"] == "attacks":  # the piece on `from` attacks `to`
            return chess.parse_square(c["to"]) in b.attacks(chess.parse_square(c["from"]))
        if c["type"] in ("undefended", "pinned"):
            s = chess.parse_square(c["square"])
            color = b.color_at(s)
            if color is None:
                return False
            return b.is_pinned(color, s) if c["type"] == "pinned" else not b.is_attacked_by(color, s)
        if c["type"] == "line":  # every move legal; result checked if it is claimed to be mate
            for san in c["moves"]:
                b.push_san(san)
            return b.is_checkmate() if c.get("mate") else True
    except (ValueError, KeyError):
        return False
    raise ValueError(f"unknown claim type {c['type']}")


def score(args) -> None:
    key = {it["id"]: it for it in json.loads(args.key.read_text())}
    with open_stockfish(threads=8, hash_mb=512) as sf:
        for path in args.answers:
            rows, claims = [], []
            for a in json.loads(path.read_text()):
                it = key[a["id"]]
                b = chess.Board(it["fen"])
                try:
                    mv = b.parse_san(a["best_move"])
                    loss = 0.0 if mv.uci() == it["best"] else max(
                        0.0, it["best_wp"] - wp(sf.analyse(b, REF, root_moves=[mv])["score"]))
                    human_err = abs(a["human_pct"] - 100 * it["maia"][mv.uci()])
                except ValueError:
                    loss, human_err = None, None  # illegal move
                ok = [claim_ok(it["fen"], c) for c in a["claims"]]
                claims += [(it["id"], c, o) for c, o in zip(a["claims"], ok, strict=True)]
                rows.append({"id": it["id"], "puzzle": bool(it["solution"]), "loss": loss,
                             "wp_err": abs(a["win_probability"] - it["best_wp"]), "human_err": human_err})
            print(f"\n== {path.name}: {len(rows)}/{len(key)} answered")
            for name, sel in (("all", rows), ("puzzles", [r for r in rows if r["puzzle"]]),
                              ("quiet", [r for r in rows if not r["puzzle"]])):
                good = sum(r["loss"] is not None and r["loss"] <= 3 for r in sel)
                bad = sum(r["loss"] is None or r["loss"] > 10 for r in sel)
                herr = [r["human_err"] for r in sel if r["human_err"] is not None]
                print(f"{name:<8} good move (loses <=3 WP points): {good}/{len(sel)}; mistakes (>10 or illegal): {bad}; "
                      f"median WP error {statistics.median(r['wp_err'] for r in sel):.0f}; "
                      f"median human-probability error vs Maia {statistics.median(herr):.0f}")
            print(f"board claims true: {sum(o for *_, o in claims)}/{len(claims)}")
            for t in ("attacks", "undefended", "pinned", "line"):
                sub = [o for _, c, o in claims if c["type"] == t]
                print(f"  {t}: {sum(sub)}/{len(sub)}")
            for i, c, o in claims:
                if not o:
                    print("  FALSE:", i, json.dumps(c))
            for r in rows:
                if r["loss"] is None or r["loss"] > 3:
                    print("  WEAK MOVE:", r["id"], "illegal" if r["loss"] is None else f"-{r['loss']:.0f} WP")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(required=True)
    s = sub.add_parser("select")
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--pgn", type=Path, default=Path("data/raw/sample_2024-01_2000.pgn"))
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(fn=select)
    c = sub.add_parser("score")
    c.add_argument("--key", type=Path, required=True)
    c.add_argument("answers", type=Path, nargs="+")
    c.set_defaults(fn=score)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
