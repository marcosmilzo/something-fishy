"""Public account details of the players in our Lichess samples of November 2025: whom can we trust as honest?

    uv run python scripts/download/lichess_accounts.py

Asks Lichess's official interface (POST /api/users, 300 names at a time) one request after another with a pause; after a "too many
requests" answer it stops, and the next run continues. No games are downloaded. No login, and only the names are sent.
Rapid: the players our engine search already covers. Blitz: one random side per game, not a computer, at least 40 clock times,
at most 600 players for every 200 rating points. Writes data/external/lichess/accounts.parquet (local only) and blitz_candidates.parquet.
"""

import random
import re
import time
from pathlib import Path

import httpx
import polars as pl

OUT, PER_BAND, PAUSE = Path("data/external/lichess"), 600, 8


def blitz_candidates() -> pl.DataFrame:
    rng, bands, seen, rows = random.Random(0), {}, set(), []
    games = ("\n" + Path("data/raw/sample_2025-11_10000_blitz.pgn").read_text()).split("\n[Event ")[1:]
    rng.shuffle(games)
    for g in games:
        tag = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', g, re.MULTILINE))
        side = rng.choice(("White", "Black"))
        elo = int(tag[f"{side}Elo"])
        band = min(2600, elo // 200 * 200)
        if tag.get(f"{side}Title") == "BOT" or band < 800 or tag[side] in seen or g.count("%clk") < 40 or bands.get(band, 0) >= PER_BAND:
            continue
        seen.add(tag[side])
        bands[band] = bands.get(band, 0) + 1
        rows.append({"player": tag[side], "elo": elo, "game": tag["Site"], "side": side, "time_control": tag["TimeControl"]})
    return pl.DataFrame(rows)


def details(u: dict) -> dict:
    return {"id": u["id"], "title": u.get("title"), "verified": bool(u.get("verified")), "marked": bool(u.get("tosViolation")), "closed": bool(u.get("disabled")),
            "created": u.get("createdAt"), "seen": u.get("seenAt"), "rated_games": sum(u["perfs"].get(k, {}).get("games", 0) for k in STANDARD) if "perfs" in u else None}


STANDARD = ("ultraBullet", "bullet", "blitz", "rapid", "classical")  # the answer has no total; puzzles and variants do not count
SCHEMA = {"id": pl.String, "title": pl.String, "verified": pl.Boolean, "marked": pl.Boolean, "closed": pl.Boolean, "created": pl.Int64, "seen": pl.Int64, "rated_games": pl.Int64, "asked": pl.Boolean}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    blitz = blitz_candidates()
    blitz.write_parquet(OUT / "blitz_candidates.parquet")
    rapid = pl.read_parquet("data/analysis/detectors/online.parquet")["player"].unique().to_list()
    strong = Path("data/raw/strong_blitz/players.parquet")  # strong_blitz.py, players from 2400 up
    strong = pl.read_parquet(strong)["player"].to_list() if strong.exists() else []
    names = sorted({p.lower() for p in blitz["player"].to_list() + rapid + strong})
    path = OUT / "accounts.parquet"
    done = pl.read_parquet(path) if path.exists() else pl.DataFrame(schema=SCHEMA)
    todo = sorted(set(names) - set(done["id"]))
    print(f"{len(names)} players: {len(rapid)} rapid, {len(blitz)} blitz, {len(strong)} strong blitz; {len(todo)} still to ask")
    for i in range(0, len(todo), 300):
        part = todo[i : i + 300]
        r = httpx.post("https://lichess.org/api/users", content=",".join(part), headers={"Content-Type": "text/plain", "Accept": "application/json", "User-Agent": "chess research script"}, timeout=60)
        if r.status_code == 429:
            raise SystemExit("Lichess asks us to slow down: wait a few minutes and run again")
        r.raise_for_status()
        rows = {u["id"]: details(u) | {"asked": True} for u in r.json()}
        if all(x["rated_games"] is None for x in rows.values()):
            raise SystemExit("no game counts in the answer: has the interface changed?")
        empty = {"title": None, "verified": False, "marked": False, "closed": False, "created": None, "seen": None, "rated_games": None, "asked": True}
        done = pl.concat([done, pl.DataFrame([rows.get(p, {"id": p, **empty}) for p in part], schema=SCHEMA)])
        done.write_parquet(path)
        time.sleep(PAUSE)
    print(f"{len(done)} accounts saved; {done['created'].null_count()} gave no creation date (closed or renamed)")
