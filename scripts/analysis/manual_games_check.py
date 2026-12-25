"""What is inside the game files saved by hand in data/raw/manual/, and are Niemann's games complete?

    uv run python scripts/analysis/manual_games_check.py
"""

from collections import Counter
from pathlib import Path

import chess.pgn

for file in sorted(Path("data/raw/manual").glob("*.pgn")):
    n, dates, events, his, broken = 0, Counter(), Counter(), [], 0
    with file.open(encoding="utf-8-sig", errors="replace") as f:
        while (g := chess.pgn.read_game(f)) is not None:
            n += 1
            broken += bool(g.errors)
            dates[g.headers.get("Date")] += 1
            events[g.headers.get("Event")] += 1
            if "niemann" in (g.headers["White"] + g.headers["Black"]).lower():
                his.append(g)
    print(f"{file.name}: {n} games, {broken} with unreadable moves, events {events.most_common(3)}, dates {sorted(map(str, dates))[:12]}")
    points = 0.0
    for g in his:
        h = g.headers
        white = "niemann" in h["White"].lower()
        points += {"1-0": white, "0-1": not white, "1/2-1/2": 0.5}.get(h["Result"], 0)
        print(f"  round {h.get('Round')}, {h.get('Date')}: {h['White']} ({h.get('WhiteElo')}) - {h['Black']} ({h.get('BlackElo')}) {h['Result']}, {len(list(g.mainline_moves()))} half-moves{', ERRORS' if g.errors else ''}")
    print(f"  Niemann: {len(his)} games, {points} points")
