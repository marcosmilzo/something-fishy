"""What does Chess.com's public data say about WHY and WHEN the Titled Tuesday accounts were closed? No reason is published; two hints are.

    uv run python scripts/download/titled_tuesday_closed_details.py | tee data/analysis/titled_tuesday/closed_details.txt

For the accounts closed for fair play or abuse: the raw profile (all fields it has, and the last time online), and for the last round he played in each of his
events the list "fair_play_removals" that Chess.com keeps per event. One request at a time with a pause; only public user names are sent.
Prints player numbers, no names; saves nothing else.
Limits: on such a list does not say what he did or in which game; last online is close to the closure at best, not its date.
"""

import gzip
import json
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx

SRC, ACCOUNTS = Path("data/raw/titled_tuesday"), Path("data/external/chesscom/titled_tuesday_accounts.json")
API, PAUSE = "https://api.chess.com/pub/", 0.5


def ask(web: httpx.Client, path: str) -> dict:
    for _ in range(3):
        r = web.get(API + path)
        time.sleep(PAUSE)
        if r.status_code != 429:
            return r.json() if r.status_code == 200 else {"error": r.status_code}
        time.sleep(90)
    return {"error": 429}


def day(seconds: int | None) -> str:
    return datetime.fromtimestamp(seconds, UTC).strftime("%Y-%m-%d") if seconds else "?"


accounts = json.loads(ACCOUNTS.read_text())
closed = {n: a["status"] for n, a in accounts.items() if a["status"] in ("closed:fair_play_violations", "closed:abuse")}
last: dict = {}  # name -> event -> (time of his last game, round, group, games)
for f in sorted(SRC.glob("*.json.gz")):
    event = f.name.removesuffix(".json.gz")
    for r in json.loads(gzip.decompress(f.read_bytes()))["rounds"]:
        for g in r.get("games", []):
            for side in ("white", "black"):
                name = g[side]["username"].lower()
                if name in closed:
                    old = last.setdefault(name, {}).get(event, (0, 0, 0, 0))
                    now = (g["end_time"], r["round"], r["group"])
                    last[name][event] = (*max(old[:3], now), old[3] + 1)

with httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
    lists: dict = {}
    for event, _, rnd, group in {(e, *v[:3]) for events in last.values() for e, v in events.items()}:
        if (event, rnd, group) not in lists:
            d = ask(web, f"tournament/{event}/{rnd}/{group}")
            lists[event, rnd, group] = None if "fair_play_removals" not in d else{str(x).rstrip("/").split("/")[-1].lower() for x in d.get("fair_play_removals", [])}
    fields: set = set()
    print("| Player | Status | Events | Games | Last event | Last online | On the event's removal list |\n|---|---|---:|---:|---|---|---:|")
    order = sorted(last, key=lambda n: (closed[n], max(v[0] for v in last[n].values())))
    for i, name in enumerate(order, 1):
        p = ask(web, f"player/{name}")
        fields |= set(p)
        mine = [lists[e, v[1], v[2]] for e, v in last[name].items()]
        known = [m for m in mine if m is not None]
        print(f"| {i} | {closed[name]} | {len(mine)} | {sum(v[3] for v in last[name].values())} | {day(max(v[0] for v in last[name].values()))} | {day(p.get('last_online'))} | {sum(name in m for m in known)} of {len(known)} |")
everyone = set().union(*(m for m in lists.values() if m))
print(f"\nRounds asked: {len(lists)}, without an answer or without such a list:{sum(m is None for m in lists.values())}; names on their removal lists: {len(everyone)}, of these today {sorted(accounts.get(n, {'status': 'not among our players'})['status'] for n in everyone)}")
print("All fields in the public profiles:", ", ".join(sorted(fields)))
