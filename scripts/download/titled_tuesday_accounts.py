"""Were any of the Titled Tuesday players' accounts closed later, and for fair play? Asks Chess.com's public data service for every player's profile.

    caffeinate -i uv run python scripts/download/titled_tuesday_accounts.py        # after titled_tuesday.py; run again to continue

One request at a time with a pause; only the public user names are sent. Keeps only: status, title, FIDE rating, date joined. Status "closed" says no reason and
can be the player's own wish; "closed:fair_play_violations" is Chess.com's decision, about the account and not about one game or event.
Writes data/external/chesscom/titled_tuesday_accounts.json (local only) and prints counts, no names.
"""

import gzip
import json
import time
from collections import Counter
from pathlib import Path

import httpx

SRC, OUT = Path("data/raw/titled_tuesday"), Path("data/external/chesscom/titled_tuesday_accounts.json")
API, PAUSE, KEEP = "https://api.chess.com/pub/player/", 0.3, ("status", "title", "fide", "joined")


def ask(web: httpx.Client, name: str) -> dict:
    for wait in (90, 300, 900, None):
        try:
            r = web.get(API + name)
            time.sleep(PAUSE)
            if r.status_code in (404, 410):
                return {"status": "not found"}
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                return {k: r.json().get(k) for k in KEEP}
        except httpx.TransportError:
            pass
        if wait is None:
            raise RuntimeError("no answer")
        print(f"  waiting {wait} s", flush=True)
        time.sleep(wait)
    raise AssertionError


def main() -> None:
    events: Counter = Counter()
    for f in sorted(SRC.glob("*.json.gz")):
        d = json.loads(gzip.decompress(f.read_bytes()))
        events.update({g[s]["username"].lower() for r in d["rounds"] for g in r.get("games", []) for s in ("white", "black")})
    known = json.loads(OUT.read_text()) if OUT.exists() else {}
    todo = sorted(set(events) - set(known))
    print(f"{len(events)} players, {len(todo)} to ask", flush=True)
    with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        for i, name in enumerate(todo, 1):
            known[name] = ask(web, name)
            if i % 50 == 0 or i == len(todo):
                OUT.write_text(json.dumps(known))
                print(f"{i} asked", flush=True)
    print("\n| Status today | Players | Median number of events played |\n|---|---:|---:|")
    for status, n in Counter(known[p]["status"] for p in events).most_common():
        played = sorted(events[p] for p in events if known[p]["status"] == status)
        print(f"| {status} | {n} | {played[len(played) // 2]} |")
    print("COMPLETE")


if __name__ == "__main__":
    main()
