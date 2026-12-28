"""Newer rated blitz games of trusted ordinary Chess.com players (owner's yes: 2026-12-28, first 2000 to 2399, then 400 to 1999; docs/chesscom-ordinary-plan.md, step 3).

    caffeinate -i uv run python scripts/download/chesscom_newer_games.py        # 2000 to 2399, after chesscom_ordinary_accounts.py; run again to continue
    caffeinate -i uv run python scripts/download/chesscom_newer_games.py --low  # the four groups from 400 to 1999

The Kaggle set has enough players but too few games each (from 2000 up), or too many games from the first weeks of an account (below). Only players who are trusted (chesscom_ordinary_accounts.py) are asked for, in random order, until
120 of them in a group have enough: 5 months of 2026 as for the Lichess set, at most 5 games of each month chosen at random, at least 15 in all.
A game counts if it is rated, normal chess, blitz, with at least 40 half-moves and all clock times. Active players come in, not average ones.
One request at a time with a pause; only public user names are sent. About 0.3 MB per player and month passes through, about 0.8 kB per game is kept.
Writes data/raw/chesscom_ordinary/NAME.json.gz and tried.json (local only); prints counts, no names. The rating group is made from the ratings in these games.
"""

import gzip
import json
import random
import shutil
import sys
from pathlib import Path

import httpx
from chesscom_ordinary_accounts import OUT as ACCOUNTS
from chesscom_ordinary_accounts import ask, trusted

OUT, MONTHS = Path("data/raw/chesscom_ordinary"), (2, 4, 6, 8, 10)
GROUPS = ("400-799", "800-1199", "1200-1599", "1600-1999") if "--low" in sys.argv else ("2000-2399",)
WANTED, PER_MONTH, ENOUGH, KEYS = 120, 5, 15, ("url", "pgn", "time_control", "end_time", "white", "black")


def usable(g: dict) -> bool:
    return bool(g.get("rated")) and g.get("rules") == "chess" and g.get("time_class") == "blitz" and g.get("pgn", "").count("%clk") >= 40


def fetch(web: httpx.Client, name: str) -> int:
    rng, kept = random.Random(f"{name} 20261228"), []
    for m in MONTHS:
        games = [g for g in (ask(web, f"{name}/games/2026/{m:02d}") or {}).get("games", []) if usable(g)]
        kept += [{k: g[k] for k in KEYS} for g in rng.sample(games, min(PER_MONTH, len(games)))]
    if len(kept) >= ENOUGH:
        unfinished = OUT / f"{name}.unfinished"
        unfinished.write_bytes(gzip.compress(json.dumps(kept).encode()))
        unfinished.rename(OUT / f"{name}.json.gz")
    return len(kept)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(OUT).free < 10e9:
        raise SystemExit("less than 10 GB free")
    accounts, note = json.loads(ACCOUNTS.read_text()), OUT / "tried.json"
    tried = json.loads(note.read_text()) if note.exists() else {}
    with httpx.Client(timeout=60, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        for group in GROUPS:
            names = sorted(n for n, a in accounts.items() if a["group"] == group and trusted(a))
            random.Random(20261228).shuffle(names)
            for name in names:
                if sum(tried.get(n, 0) >= ENOUGH for n in names) >= WANTED:
                    break
                if name not in tried:
                    tried[name] = fetch(web, name)
                    note.write_text(json.dumps(tried))
            came = [n for n in names if tried.get(n, 0) >= ENOUGH]
            print(f"{group}: {len(names)} trusted, {sum(n in tried for n in names)} asked, {len(came)} with at least {ENOUGH} games, {sum(tried[n] for n in came)} games", flush=True)
    print(f"COMPLETE: {sum(f.stat().st_size for f in OUT.glob('*.json.gz')) / 1e6:.1f} MB in all")


if __name__ == "__main__":
    main()
