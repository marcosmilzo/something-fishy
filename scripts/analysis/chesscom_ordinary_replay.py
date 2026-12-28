"""Do all games chosen for the check on ordinary Chess.com players replay from the normal starting position? Which source do bad ones come from?

    uv run python scripts/analysis/chesscom_ordinary_replay.py

Looks at the chosen games and at all newer games (a start position given in the game's header). Prints counts, no names. After the fix both numbers for chosen games must be 0.
"""

import gzip
import json
from collections import Counter

from chesscom_ordinary_check import OUT, SRC, replays


if __name__ == "__main__":
    chosen = json.loads((OUT / "games.json").read_text())
    newer = {f.name.removesuffix(".json.gz") for f in SRC.glob("*.json.gz")}
    print("chosen games that do not replay:", dict(Counter("newer" if g["player"] in newer else "Kaggle" for g in chosen if not replays(g["moves"]))), "of", len(chosen))
    print("chosen games with 0000 as a move:", sum("0000" in g["moves"] for g in chosen))
    every = [g for f in SRC.glob("*.json.gz") for g in json.loads(gzip.decompress(f.read_bytes()))]
    print("newer games with a start position in the header:", sum("[SetUp" in g["pgn"] or "[FEN" in g["pgn"] for g in every), "of", len(every))
