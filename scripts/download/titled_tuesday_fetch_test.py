"""Can the games of one Titled Tuesday be fetched per event, with clock times, and how big are they really?

    uv run python scripts/download/titled_tuesday_fetch_test.py        # under a minute; saves no games

Asks Chess.com's public data service (https://www.chess.com/news/view/published-data-api) for one event, its rounds 1 and 11, and as the other way in,
one month of the winner's games. One request at a time with a pause. Prints what the answers contain and their size, sent and packed (gzip).
Then the size of all events since Proctor, from titled_tuesday_events.json: games at most = players x 11 / 2.
"""

import gzip
import json
import time
from datetime import date
from pathlib import Path

import httpx

API, EVENT = "https://api.chess.com/pub", "titled-tuesday-blitz-december-22-2026-31303888"
EVENTS, PROCTOR = Path("data/external/chesscom/titled_tuesday_events.json"), date(2025, 9, 2)


def ask(web, address):
    r = web.get(address)
    time.sleep(1)
    print(f"\n{address.removeprefix(API)}: {r.status_code}, {len(r.content) / 1000:,.0f} kB, packed {len(gzip.compress(r.content)) / 1000:,.0f} kB")
    return r.json() if r.status_code == 200 else {}


def describe(games):
    """Prints what the games contain; returns kB of PGN per game, plain and packed."""
    pgn = [g["pgn"] for g in games if g.get("pgn")]
    print(f"  {len(games)} games, {len(pgn)} with moves, {sum('[%clk' in p for p in pgn)} with clock times; fields: {sorted(games[0]) if games else '-'}")
    if not pgn:
        return None
    print("  headers of one game: " + ", ".join(line.split(" ")[0][1:] for line in pgn[0].splitlines() if line.startswith("[")))
    print(f"  time controls {sorted({g.get('time_control') for g in games}, key=str)[:6]}, rated {sum(bool(g.get('rated')) for g in games)}")
    text = "\n\n".join(pgn).encode()
    return len(text) / len(pgn) / 1000, len(gzip.compress(text)) / len(pgn) / 1000


def main():
    size = None
    with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        event = ask(web, f"{API}/tournament/{EVENT}")
        print("  fields:", sorted(event), "| settings:", event.get("settings"), "| rounds:", len(event.get("rounds", [])))
        for n in (1, 11):
            round_ = ask(web, f"{API}/tournament/{EVENT}/{n}")
            groups = round_.get("groups", [])
            print(f"  fields: {sorted(round_)}, groups: {len(groups)}, players: {len(round_.get('players', []))}")
            games = round_.get("games") or (ask(web, groups[0]).get("games", []) if groups else [])
            size = describe(games) or size
        month = ask(web, f"{API}/player/lyonbeast/games/2026/12").get("games", [])
        mine = [g for g in month if EVENT in g.get("tournament", "")]
        print(f"  the winner's month: {len(month)} games, {len(mine)} of them from this event")
        size = (describe(mine) if mine else None) or size
    events = [v["players"] for v in json.loads(EVENTS.read_text()).values() if date.fromisoformat(v["date"]) >= PROCTOR]
    games = sum(events) * 11 / 2
    if size:
        print(f"\nPGN per game: {size[0]:.1f} kB, packed {size[1]:.1f} kB. All {len(events)} events since Proctor: at most {games:,.0f} games, {games * size[0] / 1e6:.2f} GB, packed {games * size[1] / 1e6:.2f} GB")


if __name__ == "__main__":
    main()
