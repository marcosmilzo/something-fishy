"""Builds the documentary's moving visuals: one page, nine scenes, real data. docs/post/documentary.md

    uv run python scripts/analysis/documentary_data.py            # first: picks the real moments
    uv run python scripts/analysis/documentary_frames.py          # writes docs/post/documentary_frames.html (opens without internet)
    uv run python scripts/analysis/documentary_frames.py --serve  # also serves it on http://127.0.0.1:8017 and saves stills sent to /still/NAME.png

Numbers typed here come from data/analysis/review/detection.txt (nets) and data/analysis/documentary_compute.txt (depth). Pieces: Colin M.L. Burnett (GPL/BSD/GFDL),
through python-chess.
"""

import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import chess
import chess.svg

HERE, OUT, STILLS = Path(__file__).parent, Path("docs/post/documentary_frames.html"), Path("docs/post/documentary_stills")
NETS = [[75, "Two helped moves a game,", "at the key moments, careless"], [23, "One helped move a game,", "at the key moment, careless"], [4, "One helped move a game,", "only moves a person could find"]]
SUNK = [["Thinking time", "True, but adds nothing new"], ["Playing style", "Too faint to recognise anyone"], ["A sudden jump in strength", "Luck jumps almost as high"],
        ["Cheating after a shock", "Could not be confirmed"], ["Both models must agree", "Loses half of the catches"], ["An alarm line at 1%", "Turns a number into a verdict"]]
TRIED = [["Thinking time", "true, but adds nothing new"], ["Playing style", "3 of 24 masters recognised"], ["Help after a shock", "not confirmed"], ["Better only when it counts", "points at honest players"], ["Judge by the level shown", "sees 25% of the careful ones"], ["A sudden jump in strength", "luck jumps almost as high"], ["Points for good moves", "81%, surprise gets 90%"],
         ["An alarm line at 1%", "a number is not a verdict"], ["Both models must agree", "loses half of the catches"], ["Only the critical moves", "still open: see the next scene"], ["Does the plan continue?", "still open: only 53 cases"], ["Slower games", "still open"]]
DEPTH = [["One move", "played in a few seconds, somewhere online"], ["300,000 positions", "looked at by the engine, to judge that one move"], ["800,000 searches", "like that one"],
         ["240 billion positions", "in total, at the very least"], ["One laptop.", "On a desk. With the lid open."]]
WORDS = {"dxe5": "Pawn takes on e5", "h3": "Pawn to h3", "Qb3": "Queen to b3", "Nbd2": "Knight to d2", "Nxe5": "Knight takes on e5"}


def build() -> str:
    d = json.loads(Path("data/analysis/documentary_data.json").read_text())
    check = Path("data/analysis/review/detection.txt").read_text().split("## 25 games, help in the newest half")[1]
    for share, label in ((75, "person, 2 per game, critical"), (23, "person, 1 per game, critical"), (4, "careful, 1 per game, critical")):
        assert re.search(rf"\| {label} \| {share} \|", check), label  # the page may not drift from the result
    pieces = {p: re.sub(r"<svg ", '<svg width="180" height="180" ', chess.svg.piece(chess.Piece.from_symbol(p)), count=1) for p in "KQRBNPkqrbnp"}
    pieces = {k: re.sub(r'(<svg [^>]*?) width="45" height="45"', r"\1", x) for k, x in pieces.items()}
    data = {"rare": d["rare"][0], "obvious": d["obvious"][0], "pulse": d["pulse"], "crowd": d["crowd"], "helped_sets": d["helped_sets"], "nets": NETS, "sunk": SUNK, "tried": TRIED, "depth": DEPTH,
            "words": WORDS, "pieces": pieces}
    page = (HERE / "documentary_frames.template.html").read_text()
    assert page.count("/*DATA*/null") == 1
    return page.replace("/*DATA*/null", json.dumps(data))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = OUT.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_PUT(self):
        name = re.fullmatch(r"/still/([a-z0-9_]+\.png)", self.path)
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if name and body[:8] == b"\x89PNG\r\n\x1a\n":
            STILLS.mkdir(exist_ok=True)
            (STILLS / name[1]).write_bytes(body)
        self.send_response(204 if name else 404)
        self.end_headers()


if __name__ == "__main__":
    OUT.write_text(build())
    print(OUT, len(OUT.read_text()) // 1000, "kB")
    if "--serve" in sys.argv:
        HTTPServer(("127.0.0.1", 8017), Handler).serve_forever()
