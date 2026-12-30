"""Four ways the film's slides could look: which one does the owner like? The same three contents in every layout.

    uv run python scripts/analysis/documentary_layouts.py      # writes docs/post/documentary_layouts.html

The position is a real helped move of an open ChessFraud volunteer (data/analysis/documentary_data.json); 4% is from docs/player-score.md,
69% from docs/thinking-time.md. Layout samples only, no new result.
"""
import json
from pathlib import Path

import chess
import chess.svg

HERE, OUT = Path(__file__).parent, Path("docs/post/documentary_layouts.html")


def board(row: dict, light: str, dark: str, mark: str) -> str:
    """The position after the played move, as a drawing, with the move marked."""
    b = chess.Board(row["fen"])
    move = chess.Move.from_uci(row["played"])
    b.push(move)
    return chess.svg.board(b, coordinates=False, fill={move.from_square: mark + "88", move.to_square: mark}, colors={"square light": light, "square dark": dark})


def main():
    row = json.loads(Path("data/analysis/documentary_data.json").read_text())["rare"][0]
    assert row["helped"] and row["human"] < 1
    page = (HERE / "documentary_layouts.template.html").read_text()
    for name, colors in {"WATER": ("#8aa5a5", "#47667a", "#ee8062"), "PAPER": ("#f3ecdc", "#b9a78a", "#d9583b"), "DARK": ("#a9a9a4", "#5d5f61", "#ee8062")}.items():
        page = page.replace(f"<!--{name}-->", board(row, *colors))
    OUT.write_text(page)
    print(OUT, len(page) // 1000, "kB")


if __name__ == "__main__":
    main()
