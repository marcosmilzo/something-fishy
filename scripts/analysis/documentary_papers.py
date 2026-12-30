"""The documentary's visual for the two papers behind our human models, Allie and Maia-3: how do they work, and why did we need them? docs/post/documentary.md

    uv run python scripts/analysis/documentary_papers.py --choose      # 1. open positions to ask about
    sh scripts/locked_run.sh data/analysis/documentary_papers .venv/bin/python scripts/analysis/documentary_papers.py --ask    # 2. Maia-3 at nine ratings, locked in
    uv run python scripts/analysis/documentary_film.py                 # 3. builds the page with these scenes

Real answers of the models on games of the 32 OPEN ChessFraud players. The dial position is PICKED among 150 honest ones because the change with the rating is clear:
it illustrates, it is no result. Facts about the papers and their sources: docs/post/documentary.md.
"""

import base64
import json
import re
import sys
from pathlib import Path

HERE, D, OPEN = Path(__file__).parent, Path("data/analysis/documentary_papers"), Path("data/analysis/final_test/open")
RATINGS = list(range(800, 2401, 200))


def choose():
    import chess
    import polars as pl

    games = {(g["game"], g["player"]): g for g in json.loads((OPEN / "games.json").read_text()) if not g["helped"]}
    d = pl.read_parquet(OPEN / "engine.parquet").join(pl.read_parquet(OPEN / "allie.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    d = d.filter(pl.struct("game", "player").map_elements(lambda s: (s["game"], s["player"]) in games, return_dtype=pl.Boolean), pl.col("values").list.first().abs() <= 300)
    rows = []
    for r in d.sample(150, seed=3).to_dicts():
        rows.append({"history": " ".join(games[r["game"], r["player"]]["moves"][: r["ply"]]), "fen": r["fen"], "best": r["moves"][0], "gap": r["values"][0] - r["values"][1] if len(r["values"]) > 1 else 0})
    sentence = None
    for r in d.filter(pl.col("ply") <= 22).sample(fraction=1, shuffle=True, seed=4).to_dicts():  # the first whose answer is neither obvious nor scattered
        p = sorted(json.loads(r["allie"]).items(), key=lambda z: -z[1])
        if 0.35 <= p[0][1] <= 0.5 and p[2][1] >= 0.08:
            board, words = chess.Board(), []
            for m in games[r["game"], r["player"]]["moves"][: r["ply"]]:
                words.append(board.san(chess.Move.from_uci(m)))
                board.push_uci(m)
            sentence = {"words": words, "fen": r["fen"], "next": [[board.san(chess.Move.from_uci(m)), m, round(100 * q)] for m, q in p[:4]]}
            break
    D.mkdir(parents=True, exist_ok=True)
    (D / "ask.json").write_text(json.dumps({"rows": rows, "sentence": sentence}))
    print(len(rows), "positions; sentence:", sentence)


def ask():
    sys.path.insert(0, str(HERE))
    from maia3_predict import predict

    rows = json.loads((D / "ask.json").read_text())["rows"]
    answers = predict([r | {"elo": e, "opp_elo": e} for r in rows for e in RATINGS], "mps")
    (D / "look.json").write_text(json.dumps(look(rows[dial(rows, answers := [answers[i * len(RATINGS) : (i + 1) * len(RATINGS)] for i in range(len(rows))])])))
    (D / "answers.json").write_text(json.dumps(answers))


def dial(rows, answers) -> int:
    """The position where the chance of the best move rises most from the lowest to the highest rating, without falling on the way."""

    def clear(i):
        q = [a[rows[i]["best"]] for a in answers[i]]
        return (q[-1] - q[0]) * all(b >= a - 0.01 for a, b in zip(q, q[1:], strict=False)) if rows[i]["gap"] >= 60 else 0

    return max(range(len(answers)), key=clear)


def look(row: dict) -> dict:
    """Maia-3's attention in this position at rating 1600: for three squares, how much weight each of the 64 squares gets, averaged over all layers and heads."""
    import chess
    import torch
    from maia3_predict import config, encode, uci

    cfg = config("cpu")
    model, kept = uci.load_model(cfg), []
    for layer in model.modules():
        if isinstance(layer, torch.nn.MultiheadAttention):
            plain = layer.forward

            def forward(*a, plain=plain, **k):
                out, w = plain(*a, **(k | {"need_weights": True, "average_attn_weights": True}))
                kept.append(w[0])
                return out, w

            layer.forward = forward
    board, tokens, _ = encode(row, cfg, True)
    with torch.no_grad():
        model(tokens[None], torch.tensor([1600]), torch.tensor([1600]))
    w = torch.stack(kept).mean(0)
    assert w.shape == (64, 64) and torch.allclose(w.sum(-1), torch.ones(64), atol=1e-3)
    see = (lambda q: q) if board.turn else chess.square_mirror  # the model always sees the board from the side to move
    name = {chess.QUEEN: "queen", chess.KING: "king", chess.BISHOP: "bishop"}
    out = [{"piece": name[k], "square": chess.square_name(q), "weights": {chess.square_name(t): round(100 * float(w[see(q), see(t)]), 2) for t in chess.SQUARES}}
           for k in name for q in list(board.pieces(k, board.turn))[:1]]
    return {"layers": len(kept), "from": out}


def played(words: list[str]) -> list[str]:
    import chess

    board = chess.Board()
    return [board.push_san(w).uci() for w in words]


def build() -> str:
    import chess
    import chess.svg

    kept, answers = json.loads((D / "ask.json").read_text()), json.loads((D / "answers.json").read_text())

    i = dial(kept["rows"], answers)
    r, a = kept["rows"][i], answers[i]
    board = chess.Board(r["fen"])
    top = [r["best"], *sorted((m for m in a[0] if m != r["best"]), key=lambda m: -max(x[m] for x in a))[:3]]
    turn = {"fen": r["fen"], "ratings": RATINGS, "moves": [{"uci": m, "san": board.san(chess.Move.from_uci(m)), "p": [round(100 * x[m], 1) for x in a]} for m in top]}
    rating = next(g["elo"][g["side"]] for g in json.loads((OPEN / "games.json").read_text()) if g["moves"][: len(kept["sentence"]["words"])] == played(kept["sentence"]["words"]))
    rare = json.loads(Path("data/analysis/documentary_data.json").read_text())["rare"][0]
    pieces = {p: base64.b64encode(re.sub(r"<svg ", '<svg width="180" height="180" ', re.sub(r' width="45"| height="45"', "", chess.svg.piece(chess.Piece.from_symbol(p))), count=1).encode()).decode()
              for p in "KQRBNPkqrbnp"}
    html = (HERE / "documentary_papers.scenes.js").read_text()
    assert html.count("/*DATA*/null") == 1
    return html.replace("/*DATA*/null", json.dumps({"sentence": kept["sentence"] | {"rating": rating}, "dial": turn, "look": json.loads((D / "look.json").read_text()), "score": json.loads(Path("data/analysis/documentary_score.json").read_text()), "critical": json.loads(Path("data/analysis/documentary_critical.json").read_text()), "rare": {k: rare[k] for k in ("fen", "played", "allie", "maia3", "rating")}, "pieces": pieces}))


if __name__ == "__main__":
    if "--choose" in sys.argv:
        choose()
    elif "--ask" in sys.argv:
        ask()
