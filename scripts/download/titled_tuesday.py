"""All Titled Tuesdays since Proctor became mandatory (2 September 2025), from Chess.com's public data service (owner's yes: 2026-12-27).

    caffeinate -i uv run python scripts/download/titled_tuesday.py        # about 0.13 GB on disk; run again to continue

List of events: titled_tuesday_size.py. For every event all rounds and groups, one request at a time with a pause; after a 429 it waits.
Writes data/raw/titled_tuesday/EVENT.json.gz (local only), whole or not at all: {"event": ..., "rounds": [{"round", "group", "players", "games"}]},
as the service gives it, so with moves, clocks, ratings and results. Data only, nothing in it is run. A round that the service does not have (404, in four events of autumn 2026) is marked "missing"; any
other failure and the event is not saved.
"""

import gzip
import json
import time
from datetime import date
from pathlib import Path

import httpx

API, OUT = "https://api.chess.com/pub/tournament", Path("data/raw/titled_tuesday")
EVENTS, PROCTOR, PAUSE = Path("data/external/chesscom/titled_tuesday_events.json"), date(2025, 9, 2), 0.5


def ask(web: httpx.Client, address: str) -> dict:
    assert address.startswith(API + "/"), address  # follow only addresses of this service
    for wait in (90, 300, 900, None):
        try:
            r = web.get(address)
            time.sleep(PAUSE)
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                return r.json()
            problem = str(r.status_code)
        except httpx.TransportError as e:
            problem = type(e).__name__
        if wait is None:
            raise RuntimeError(f"{address}: {problem}")
        print(f"  {problem}, waiting {wait} s", flush=True)
        time.sleep(wait)
    raise AssertionError


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    events = sorted((v["date"], k) for k, v in json.loads(EVENTS.read_text()).items() if date.fromisoformat(v["date"]) >= PROCTOR)
    total, failed = 0, []
    with httpx.Client(timeout=60, headers={"User-Agent": "chess-research-script"}) as web:
        for day, name in events:
            path = OUT / f"{name}.json.gz"
            if path.exists():
                continue
            try:
                event, rounds = ask(web, f"{API}/{name}"), []
                for n in range(1, len(event["rounds"]) + 1):
                    groups = ask(web, f"{API}/{name}/{n}")["groups"]
                    assert groups, f"round {n} has no groups"
                    for g, address in enumerate(groups, 1):
                        try:
                            rounds.append({"round": n, "group": g, **ask(web, address)})
                        except httpx.HTTPStatusError as e:
                            if e.response.status_code != 404:
                                raise
                            rounds.append({"round": n, "group": g, "missing": True})
                            print(f"{day}: round {n} is not there (404), saved without it", flush=True)
            except (httpx.HTTPStatusError, RuntimeError, KeyError, AssertionError) as e:
                failed.append(name)
                print(f"{day}: NOT SAVED, {e}", flush=True)
                continue
            games = [g for r in rounds for g in r.get("games", [])]
            unfinished = path.with_suffix(".unfinished")
            unfinished.write_bytes(gzip.compress(json.dumps({"event": event, "rounds": rounds}).encode()))
            unfinished.rename(path)
            total += len(games)
            clocks = sum("[%clk" in g.get("pgn", "") for g in games)
            print(f"{day}: {len(event['rounds'])} rounds, {len(games)} games, {clocks} with clocks, time control {event['settings'].get('time_control')}, {path.stat().st_size / 1e6:.1f} MB", flush=True)
    saved = len(list(OUT.glob("*.json.gz")))
    print(f"{'COMPLETE' if saved == len(events) else 'INCOMPLETE'}: {saved} of {len(events)} events, {total} games in this run, not saved: {failed}")


if __name__ == "__main__":
    main()
