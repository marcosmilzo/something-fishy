"""How many Titled Tuesday games are there, before and after Proctor became mandatory (2 September 2025), and how big would they be?

    uv run python scripts/download/titled_tuesday_size.py        # a few minutes; reads only the public list of events, no games

Reads the pages of https://www.chess.com/tournament/live/titled-tuesdays one after another with a pause: name, date and number of players of every event.
Games per event: at most players x 11 rounds / 2 (players who leave early play fewer, so this is an upper limit).
Size: 2.4 kB per game, from our Lichess blitz games with clocks (72 MB for 30,000, itself an estimate from the pilot). Chess.com's files may be larger.
Stops at the first page that is refused, empty or repeats the one before, and says so.
Writes data/external/chesscom/titled_tuesday_events.json.
"""

import json
import re
import sys
import time
from datetime import date, datetime
from pathlib import Path

import httpx

URL, OUT = "https://www.chess.com/tournament/live/titled-tuesdays", Path("data/external/chesscom/titled_tuesday_events.json")
PROCTOR, FIRST, KB, ROUNDS, PAGES, PAUSE = date(2025, 9, 2), date(2024, 9, 1), 2.4, 11, 40, 3
EVENT = re.compile(r"/tournament/live/((?:early-|late-)?titled-tuesday[a-z0-9-]*?-([a-z]+)-(\d{1,2})-(\d{4})-\d+)")


def main() -> None:
    events: dict[str, dict] = {}
    with httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        for page in range(1, PAGES + 1):
            r = web.get(URL, params={"page": page} if page > 1 else None)
            if r.status_code != 200:
                print(f"page {page}: refused with {r.status_code}, stopping")
                break
            found, places = {}, list(EVENT.finditer(r.text))
            if "--look" in sys.argv:  # how does the page write one event?
                print(re.sub(r"[ \t]*\n\s*", "\n", re.sub(r"<svg.*?</svg>", "", r.text[places[0].start() : places[0].end() + 5000], flags=re.DOTALL)))
                return
            for m in places:
                day = datetime.strptime(f"{m[2]} {m[3]} {m[4]}", "%B %d %Y").date()
                n = re.match(r"[^>]*>\s*([\d,]+)\s*</a>", r.text[m.end() :])  # the event's link whose text is only a number
                if m[1] not in found or found[m[1]]["players"] is None:
                    found[m[1]] = {"date": day.isoformat(), "players": int(n[1].replace(",", "")) if n else None}
            new = {k: v for k, v in found.items() if k not in events}
            print(f"page {page}: {len(found)} events, {len(new)} new, {min((v['date'] for v in found.values()), default='-')} to {max((v['date'] for v in found.values()), default='-')}", flush=True)
            if not new:
                break
            events |= new
            if min(v["date"] for v in new.values()) < FIRST.isoformat():
                break
            time.sleep(PAUSE)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(events, indent=1))
    print("\n| Period | Events | With a player count | Players per event | Games at most | Size at most |\n|---|---:|---:|---:|---:|---:|")
    for name, keep in (("year before Proctor", lambda d: FIRST <= d < PROCTOR), ("since Proctor", lambda d: d >= PROCTOR)):
        group = [v for v in events.values() if keep(date.fromisoformat(v["date"]))]
        known = [v["players"] for v in group if v["players"]]
        if known:
            mean = sum(known) / len(known)
            games = mean * len(group) * ROUNDS / 2
            print(f"| {name} | {len(group)} | {len(known)} | {mean:.0f} ({min(known)} to {max(known)}) | {games:,.0f} | {games * KB / 1000:,.0f} MB |")
        else:
            print(f"| {name} | {len(group)} | 0 | - | - | - |")


if __name__ == "__main__":
    main()
