"""Rapid games of honest Lichess players for the rapid score test (owner's yes: 2026-12-28): 200 trusted players, 50 per rating group from 800 to 2399.

    caffeinate -i uv run python scripts/download/rapid_honest.py        # about 5 MB; run again to continue

Players: only the TEST half of rapid_check.py, so the rapid correction learned nothing from them; nobody who helped to make the Lichess 1% line.
Games: their newest rated rapid games from September to November 2026, after Allie's last training month (August 2026); with clocks, at least 40 half-moves,
no computers (title BOT). 12 are asked, whoever has fewer than 10 that count is left out: active players, not average ones.
One request at a time with a pause; only the name is sent, no login. The rating groups take turns, so that a stopped download is balanced.
Writes data/raw/rapid_honest/NAME.pgn (local only) and tried.json: who was asked and whether he is in.
"""

import json
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
import polars as pl

sys.path.insert(0, str(Path(__file__).parents[1] / "analysis"))
from rapid_check import GROUPS, load

OUT, PAUSE, NEED, ASK, PEOPLE, SEED = Path("data/raw/rapid_honest"), 1.0, 10, 12, 50, 20261231
SINCE, UNTIL = (int(datetime(2026, m, 1, tzinfo=UTC).timestamp() * 1000) for m in (9, 12))


def ask(web: httpx.Client, name: str) -> list[str]:
    for wait in (120, 300, 900, None):
        try:
            r = web.get(f"https://lichess.org/api/games/user/{name}", params={"since": SINCE, "until": UNTIL - 1, "max": ASK, "rated": "true", "perfType": "rapid", "clocks": "true", "evals": "false", "opening": "false"})
            time.sleep(PAUSE)
            if r.status_code == 404:
                return []
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                games = ["[Event " + g.strip() + "\n\n" for g in ("\n" + r.text).split("\n[Event ")[1:]]
                return [g for g in games if 'Title "BOT"]' not in g and g.count("%clk") >= 40 and '[Variant "Standard"]' in g]
            why = f"answer {r.status_code}"
        except httpx.TransportError as e:
            why = type(e).__name__
        if wait is None:
            raise SystemExit(f"{why}: run again later")
        print(f"{why}: waiting {wait} s", flush=True)
        time.sleep(wait)
    raise AssertionError


def candidates() -> dict[int, list[str]]:
    line = {p.lower() for f in Path("data/analysis/honest_set").glob("line_players_*.parquet") for p in pl.read_parquet(f)["player"]}
    d = load().filter(pl.col("part") == "test", pl.col("group") < 4, ~pl.col("player").str.to_lowercase().is_in(list(line))).unique("player")
    return {g: d.filter(pl.col("group") == g)["player"].sort().sample(fraction=1, shuffle=True, seed=SEED).to_list() for g in range(4)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    log, queue = OUT / "tried.json", candidates()
    print("players to ask:", {GROUPS[g]: len(v) for g, v in queue.items()}, flush=True)
    tried = json.loads(log.read_text()) if log.exists() else {}
    left = {g: iter([n for n in v if n not in tried]) for g, v in queue.items()}
    with httpx.Client(timeout=60, headers={"Accept": "application/x-chess-pgn", "User-Agent": "chess research script"}) as web:
        while True:
            have = {g: sum(x["in"] and x["group"] == g for x in tried.values()) for g in range(4)}
            open_ = [g for g in left if have[g] < PEOPLE]
            if not open_:
                break
            group = min(open_, key=have.get)
            name = next(left[group], None)
            if name is None:
                del left[group]
                continue
            if not re.fullmatch(r"[\w-]+", name):
                raise SystemExit("unexpected characters in a name")
            games = ask(web, name)
            full = len(games) >= NEED
            if full:
                (OUT / f"{name}.pgn").write_text("".join(games))
            tried[name] = {"group": group, "in": full}
            log.write_text(json.dumps(tried, indent=1))
    print(f"COMPLETE: {sum(have.values())} players in, {len(tried)} asked; by group {have}; {sum(p.stat().st_size for p in OUT.glob('*.pgn')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
