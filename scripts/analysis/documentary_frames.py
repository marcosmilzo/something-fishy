"""The documentary's own scenes, from real data: gives documentary_film.py their code with the data filled in. docs/post/documentary.md

    uv run python scripts/analysis/documentary_data.py            # first: picks the real moments
    uv run python scripts/analysis/documentary_film.py            # then: builds the page

Numbers typed here come from data/analysis/review/detection.txt (nets), data/analysis/documentary_compute.txt (depth) and docs/detector-design.md with the notes linked
there (ideas). Pieces: Colin M.L. Burnett (GPL/BSD/GFDL), through python-chess.
"""

import json
import re
from pathlib import Path

import chess
import chess.svg

HERE = Path(__file__).parent
NETS = [[75, "2 helped moves a game,", "at the key moments, careless"], [23, "One helped move a game,", "at the key moment, careless"], [4, "One helped move a game,", "only moves a person could find"]]
IDEAS = [
    {"name": "Thinking time", "why": "People think longer when a move is hard. With a computer’s help, maybe less so.", "bring": "A second witness that does not depend on the moves at all.",
     "out": "The pattern is real. As an extra score it added nothing to the moves.", "big": "69%", "small": "on its own, one game at a time (50% is a coin flip)", "state": "The clock stays: Allie sees the time left at every move."},
    {"name": "Playing style", "why": "Maybe everybody plays with a kind of fingerprint.", "bring": "You would notice when somebody else’s moves appear in your games.",
     "out": "There is one, but our way of measuring it is too faint to recognise a person.", "big": "3 of 24", "small": "masters recognised; we had asked for 5", "state": "Next to try: Maia4All, a model that learns how one player plays."},
    {"name": "A sudden jump", "why": "When help starts, the level should jump.", "bring": "You are only compared with yourself, not with others.",
     "out": "It jumped for all 14 players. But honest play swings almost as much, by luck.", "big": "9 of 14", "small": "jumps were larger than luck alone can make", "state": "Left out."},
    {"name": "Help after a shock", "why": "After something goes badly wrong, the temptation is biggest.", "bring": "We would know at which moments to look.",
     "out": "It looked strong at first. Tested properly, it could not be confirmed.", "big": "36% or 15%", "small": "help started, after a shock or after a calm move", "state": "Left out."},
    {"name": "Better only when it counts", "why": "A strong player is better everywhere. A careful cheater, only at the key moments.", "bring": "It could protect honest strong players on a new account.",
     "out": "It helps, but still points at too many honest people.", "big": "13–15%", "small": "of strong honest players flagged; our limit was 10%", "state": "Left out."},
    {"name": "Judged by the level you show", "why": "The rating can be wrong. Your moves show how strong you really are.", "bring": "The same protection, for anyone who is better than the number.",
     "out": "It protects them well. But one of our two models then misses most careful cheaters.", "big": "25%", "small": "of careful cheaters seen with Maia-3 (59% with Allie); we had asked for 50%", "state": "Left out."},
    {"name": "Both models must agree", "why": "Two witnesses are better than one.", "bring": "Fewer honest people accused by one model’s strange idea.",
     "out": "Too strict. We take the average of the two instead.", "big": "half", "small": "of what Allie alone notices was lost", "state": "Replaced by the average."},
]
OPEN = [["Critical moments", "The best next step: a second score, next to the first."], ["After a borrowed move", "Can the player go on alone? Only 53 cases so far, not enough."],
        ["One player’s own style", "Maia4All learns it from that player’s games. It needs more games than we have."], ["Slower games", "The score works there too, but it notices less."]]
DEPTH = [["One move", "played in a few seconds, somewhere online"], ["300,000 positions", "looked at by the engine, to judge that one move"], ["800,000 searches", "like that one"],
         ["240 billion positions", "in total, at the very least"], ["One laptop.", "On a desk. With the lid open."]]
WORDS = {"dxe5": "Pawn takes on e5", "h3": "Pawn to h3", "Qb3": "Queen to b3", "Nbd2": "Knight to d2", "Nxe5": "Knight takes on e5"}


def spoken(san: str) -> str:
    if san.startswith("O-O"):
        return "Castles"
    piece = {"N": "Knight", "B": "Bishop", "R": "Rook", "Q": "Queen", "K": "King"}.get(san[0], "Pawn")
    return f"{piece} {'takes on' if 'x' in san else 'to'} {re.findall('[a-h][1-8]', san)[-1]}"


def build() -> str:
    d = json.loads(Path("data/analysis/documentary_data.json").read_text())
    check = Path("data/analysis/review/detection.txt").read_text().split("## 25 games, help in the newest half")[1]
    for share, label in ((75, "person, 2 per game, critical"), (23, "person, 1 per game, critical"), (4, "careful, 1 per game, critical")):
        assert re.search(rf"\| {label} \| {share} \|", check), label  # the page may not drift from the result
    volunteer = json.loads(Path("data/analysis/final_test/open/replay.json").read_text())[10]  # the first open player with exactly nine games
    games = [[m[3] for m in g["judged"].values()] for g in volunteer]
    pieces = {p: re.sub(r"<svg ", '<svg width="180" height="180" ', chess.svg.piece(chess.Piece.from_symbol(p)), count=1) for p in "KQRBNPkqrbnp"}
    pieces = {k: re.sub(r'(<svg [^>]*?) width="45" height="45"', r"\1", x) for k, x in pieces.items()}
    easy = [d["obvious"][i] | {"says": spoken(d["obvious"][i]["san"])} for i in (2, 7, 4)]  # three ratings, a piece to take each time
    assert min(e["human"] for e in easy) > 98
    d["pulse"]["says"] = [spoken(chess.Board(f).san(chess.Move.from_uci(m))) for f, m in zip(d["pulse"]["fens"], d["pulse"]["played"], strict=True)]
    wrong = json.loads(Path("data/analysis/documentary_wrong.json").read_text())  # documentary_wrong.py: the final test's own mistakes, chosen by rule
    result = json.loads(Path("data/analysis/final_test/locked/result.json").read_text())
    assert round(result["auc"]) == 87 and result["honest_top"] == 1  # the page may not drift from the result
    cases = {}
    for name, i in (("missed", 52), ("accused", 15)):  # the board shows one typical helped move, and the move with the most evidence
        c = wrong[name]
        cases[name] = c["moves"][i] | {"rating": c["rating"], "says": spoken(c["moves"][i]["san"]), "evidence": c["evidence"], "helped": c["helped"], "at": i}
    assert wrong["missed"]["helped"][52] and wrong["accused"]["top"] == 15
    cases["set"] = {"rating": wrong["set"]["rating"], "games": [g["evidence"] for g in wrong["set"]["games"]], "strange": [g["score"] > 1 for g in wrong["set"]["games"]]}
    data = {"cases": cases, "rare": d["rare"][0] | {"usual": chess.Board(d["rare"][0]["fen"]).parse_san(d["rare"][0]["people"][0][0]).uci()}, "obvious": d["obvious"][0], "easy": easy, "volunteers": 49, "pulse": d["pulse"], "crowd": d["crowd"], "helped_sets": d["helped_sets"], "nets": NETS, "ideas": IDEAS, "open": OPEN, "games": games, "depth": DEPTH,
            "words": WORDS, "pieces": pieces}
    page = (HERE / "documentary_frames.scenes.js").read_text()
    assert page.count("/*DATA*/null") == 1
    return page.replace("/*DATA*/null", json.dumps(data))
