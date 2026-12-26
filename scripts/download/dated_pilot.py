"""Pilot of the between-games plan (docs/between-games-plan.md): 30 trusted players, 10 rated blitz games from each of 10 months of 2026.

    uv run python scripts/download/dated_pilot.py [--players N]        # about 7 MB; run again to continue

Players: trusted (scripts/analysis, trusted_players.parquet), blitz, not among the players our models were fitted or tested on; drawn at random with
a fixed seed until every rating band is full. Who lacks 10 games in any month is left out, so these are active players, not average ones.
Games: the last 10 rated standard blitz games of each month, February to November 2026, with clocks; games against computers (BOT) are not counted,
so 15 are asked for. Asks Lichess's official interface (GET /api/games/user/NAME) one request at a time with a pause; after "too many requests" it
waits two minutes, once, then stops. No login; only the names are sent.
Writes data/raw/dated_pilot/NAME.pgn (local only) and tried.json: who was asked and whether he is in.
"""

import json
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
import polars as pl

OUT, PAUSE, KEEP, ASK, SEED = Path("data/raw/dated_pilot"), 1.5, 10, 15, 20261226
BANDS = {"800-1199": 7, "1200-1599": 7, "1600-1999": 7, "2000-2399": 7, "2400+": 2}
MONTHS = range(2, 12)


def ms(month: int) -> int:
    return int(datetime(2026, month, 1, tzinfo=UTC).timestamp() * 1000)


def ask(web: httpx.Client, name: str, month: int) -> list[str]:
    for again in (True, False):
        r = web.get(f"https://lichess.org/api/games/user/{name}", params={"since": ms(month), "until": ms(month + 1) - 1, "max": ASK, "rated": "true", "perfType": "blitz", "clocks": "true", "evals": "false", "opening": "false"})
        time.sleep(PAUSE)
        if r.status_code == 429 and again:
            print("Lichess asks us to slow down: waiting two minutes", flush=True)
            time.sleep(120)
            continue
        break
    if r.status_code == 429:
        raise SystemExit("Lichess still asks us to slow down: run again later")
    if r.status_code == 404:
        return []
    r.raise_for_status()
    games = ["[Event " + g.strip() + "\n\n" for g in ("\n" + r.text).split("\n[Event ")[1:]]
    return [g for g in games if 'Title "BOT"]' not in g and "%clk" in g][:KEEP]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    limit = int(sys.argv[sys.argv.index("--players") + 1]) if "--players" in sys.argv else sum(BANDS.values())
    log = OUT / "tried.json"
    tried = json.loads(log.read_text()) if log.exists() else {}
    used = set(pl.read_parquet("data/analysis/detectors/blitz.parquet")["player"]) | set(pl.read_parquet("data/analysis/detectors/online.parquet")["player"])
    t = pl.read_parquet("data/tables/trusted_players.parquet").filter("trusted", pl.col("set") == "blitz", ~pl.col("player").is_in(list(used))).unique("player").sort("player")
    t = t.sample(fraction=1, shuffle=True, seed=SEED)
    with httpx.Client(timeout=60, headers={"Accept": "application/x-chess-pgn", "User-Agent": "chess research script"}) as web:
        for band, wanted in BANDS.items():
            for name in t.filter(pl.col("band") == band)["player"]:
                if sum(x["in"] for x in tried.values()) >= limit or sum(x["in"] and x["band"] == band for x in tried.values()) >= wanted:
                    break
                if name in tried:
                    continue
                games: list[str] = []
                for month in MONTHS:
                    got = ask(web, name, month)
                    if len(got) < KEEP:
                        break
                    games += got
                full = len(games) == KEEP * len(MONTHS)
                if full:
                    if not re.fullmatch(r"[\w-]+", name):
                        raise SystemExit(f"unexpected name {name!r}")
                    (OUT / f"{name}.pgn").write_text("".join(games))
                tried[name] = {"band": band, "in": full}
                log.write_text(json.dumps(tried, indent=1))
    inside = [x["band"] for x in tried.values() if x["in"]]
    print(f"{len(inside)} players in, {len(tried)} asked; by band {({b: inside.count(b) for b in BANDS})}; {sum(p.stat().st_size for p in OUT.glob('*.pgn')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
