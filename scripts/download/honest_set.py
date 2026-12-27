"""The larger honest set (owner's yes: 2026-12-27): 300 trusted players, 20 rated blitz games from each of 5 months of 2026, 100 from 2400 up.

    caffeinate -i uv run python scripts/download/honest_set.py        # about 72 MB; run again to continue

Same rules as scripts/download/dated_pilot.py: trusted players, blitz, games with clocks, no computers (title BOT), one request at a time with a pause.
Five months with 20 games instead of ten with 10: half as many requests for the same 100 games.
Below 2400: nobody our models were fitted or tested on, and nobody of the pilot. From 2400 up all trusted players were used before, with one game each
from November 2025. We take only those of the TEST half, whose game never taught the correction layer, and other games of theirs (2026).
Whoever has fewer than 20 games in one of the months is left out: active players, not average ones. The rating groups take turns, so that a stopped
download is balanced. Only the names are sent; no login.
Writes data/raw/honest_set/NAME.pgn (local only) and tried.json: who was asked and whether he is in.
"""

import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path

import httpx
import polars as pl

OUT, PAUSE, KEEP, ASK, SEED = Path("data/raw/honest_set"), 1.0, 20, 26, 20261227
BANDS = {"800-1199": 50, "1200-1599": 50, "1600-1999": 50, "2000-2399": 50, "2400+": 100}
MONTHS, D = (2, 4, 6, 8, 10), Path("data/analysis/detectors")


def ms(month: int) -> int:
    return int(datetime(2026, month, 1, tzinfo=UTC).timestamp() * 1000)


def ask(web: httpx.Client, name: str, month: int) -> list[str]:
    for wait in (120, 300, 900, None):
        try:
            r = web.get(f"https://lichess.org/api/games/user/{name}", params={"since": ms(month), "until": ms(month + 1) - 1, "max": ASK, "rated": "true", "perfType": "blitz", "clocks": "true", "evals": "false", "opening": "false"})
            time.sleep(PAUSE)
            if r.status_code == 404:
                return []
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                games = ["[Event " + g.strip() + "\n\n" for g in ("\n" + r.text).split("\n[Event ")[1:]]
                return [g for g in games if 'Title "BOT"]' not in g and "%clk" in g and '[Variant "Standard"]' in g][:KEEP]
            why = f"answer {r.status_code}"
        except httpx.TransportError as e:
            why = type(e).__name__
        if wait is None:
            raise SystemExit(f"{why}: run again later")
        print(f"{why}: waiting {wait} s", flush=True)
        time.sleep(wait)
    raise AssertionError


def candidates() -> dict[str, list[str]]:
    one_game = pl.concat([pl.read_parquet(D / f"{n}.parquet").select("player", "elo", "part") for n in ("blitz", "strong")]).unique("player")
    strong = one_game.filter(pl.col("elo") >= 2400, pl.col("part") == "test")["player"]
    pilot = [p.stem for p in Path("data/raw/dated_pilot").glob("*.pgn")]
    used = {p.lower() for p in [*one_game["player"], *pl.read_parquet(D / "online.parquet")["player"].unique(), *pilot]}
    t = pl.read_parquet("data/tables/trusted_players.parquet").filter("trusted", pl.col("set") == "blitz", ~pl.col("player").str.to_lowercase().is_in(list(used))).unique("player")
    out = {b: t.filter(pl.col("band") == b)["player"].sort() for b in BANDS if b != "2400+"} | {"2400+": strong.sort()}
    return {b: v.sample(fraction=1, shuffle=True, seed=SEED).to_list() for b, v in out.items()}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    log, queue = OUT / "tried.json", candidates()
    print("players to ask:", {b: len(v) for b, v in queue.items()}, flush=True)
    tried = json.loads(log.read_text()) if log.exists() else {}
    queue = {b: iter([n for n in v if n not in tried]) for b, v in queue.items()}
    with httpx.Client(timeout=60, headers={"Accept": "application/x-chess-pgn", "User-Agent": "chess research script"}) as web:
        while True:
            have = {b: sum(x["in"] and x["band"] == b for x in tried.values()) for b in BANDS}
            open_ = [b for b in queue if have[b] < BANDS[b]]
            if not open_:
                break
            band = min(open_, key=lambda b: have[b] / BANDS[b])  # the group furthest behind
            name = next(queue[band], None)
            if name is None:
                del queue[band]
                continue
            if not re.fullmatch(r"[\w-]+", name):
                raise SystemExit(f"unexpected name {name!r}")
            games: list[str] = []
            for month in MONTHS:
                got = ask(web, name, month)
                if len(got) < KEEP:
                    break
                games += got
            full = len(games) == KEEP * len(MONTHS)
            if full:
                (OUT / f"{name}.pgn").write_text("".join(games))
            tried[name] = {"band": band, "in": full}
            log.write_text(json.dumps(tried, indent=1))
    print(f"COMPLETE: {sum(have.values())} players in, {len(tried)} asked; by group {have}; {sum(p.stat().st_size for p in OUT.glob('*.pgn')) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
