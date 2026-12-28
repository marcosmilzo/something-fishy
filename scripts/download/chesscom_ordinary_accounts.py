"""Which ordinary players of the Kaggle set can be trusted today, and which accounts did Chess.com close? docs/chesscom-ordinary-plan.md, step 2

    caffeinate -i uv run python scripts/download/chesscom_ordinary_accounts.py        # about 1,450 players; run again to continue
    caffeinate -i uv run python scripts/download/chesscom_ordinary_accounts.py --more # up to 250 further players in each group below 2000 (owner's yes: 2026-12-28)

Candidates, by the median rating of their usable blitz games since 2020 (older ratings are left out, because a rating of 2010 need not mean the same):
400 to 1999: 250 at random per group of 400 points, with at least 15 such games. 2000 to 2399: everyone with at least 15, then others at random up to 400 in all.
2400 and up: everyone. Closed accounts are kept in the list on purpose: "closed:fair_play_violations" is a noisy label we may study later, never proof.
Asks Chess.com's public data service for profile and, if the account is open, statistics: one request at a time, generic name, only public user names are sent.
Keeps status, title, date joined, last login, blitz rating and number of blitz games. Writes data/analysis/chesscom_ordinary/accounts.json (local only); no names printed.
Trusted: open today, no title (titled players have their own check), joined before 2021, at least 500 blitz games; the games used later must be at least a year after joining.
"""

import json
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import httpx
import polars as pl

SRC, OUT = Path("data/external/chesscom/kaggle_2023/games.parquet"), Path("data/analysis/chesscom_ordinary/accounts.json")
API, PAUSE, SINCE, ENOUGH = "https://api.chess.com/pub/player/", 0.15, "2020.01.01", 15
LOW = 500 if "--more" in sys.argv else 250  # the same random order, so the first 250 stay the same
GROUPS = ((400, 800, LOW), (800, 1200, LOW), (1200, 1600, LOW), (1600, 2000, LOW), (2000, 2400, 400), (2400, 4000, 1000))
OLD = datetime(2021, 1, 1, tzinfo=UTC).timestamp()


def candidates() -> dict[str, dict]:
    tc = pl.col("time_control").str.split("+")
    seconds = tc.list.get(0).cast(pl.Int64, strict=False) + 40 * tc.list.get(1, null_on_oob=True).cast(pl.Int64, strict=False).fill_null(0)
    good = pl.scan_parquet(SRC).filter(pl.col("UTC_date") >= SINCE, seconds.is_between(180, 599), pl.col("moves").str.count_matches("%clk", literal=True) >= 40).unique("URL").select("white", "white_elo", "black", "black_elo").collect()
    who = pl.concat([good.select(player=pl.col(s).str.to_lowercase(), elo=pl.col(f"{s}_elo")) for s in ("white", "black")]).group_by("player").agg(games=pl.len(), elo=pl.col("elo").median()).sort("player")
    out = {}
    for lo, hi, most in GROUPS:
        g = who.filter(pl.col("elo") >= lo, pl.col("elo") < hi).sample(fraction=1, shuffle=True, seed=20261228)
        first, rest = g.filter(pl.col("games") >= ENOUGH), g.filter(pl.col("games") < ENOUGH)
        some = pl.concat([first, rest]) if lo >= 2000 else first
        for r in some.head(most).iter_rows(named=True):
            out[r["player"]] = {"group": f"{lo}-{hi - 1}", "games": r["games"], "elo_then": r["elo"]}
    return out


def ask(web: httpx.Client, path: str) -> dict | None:
    for wait in (90, 300, 900, None):
        try:
            r = web.get(API + path)
            time.sleep(PAUSE)
            if r.status_code in (404, 410):
                return None
            if r.status_code != 429 and r.status_code < 500:
                r.raise_for_status()
                return r.json()
        except httpx.TransportError:
            pass
        if wait is None:
            raise RuntimeError("no answer")
        print(f"  waiting {wait} s", flush=True)
        time.sleep(wait)
    raise AssertionError


def look(web: httpx.Client, name: str) -> dict:
    who = ask(web, name)
    if who is None:
        return {"status": "not found"}
    out = {k: who.get(k) for k in ("status", "title", "joined", "last_online")}
    if not out["status"].startswith("closed"):
        b = (ask(web, f"{name}/stats") or {}).get("chess_blitz", {})
        out |= {"blitz_now": b.get("last", {}).get("rating"), "blitz_games": sum(b.get("record", {}).get(k, 0) for k in ("win", "loss", "draw"))}
    return out


def trusted(a: dict) -> bool:
    return a["status"] in ("basic", "premium") and not a["title"] and a["joined"] < OLD and a["blitz_games"] >= 500


def main() -> None:
    known, todo = json.loads(OUT.read_text()) if OUT.exists() else {}, candidates()
    print(f"candidates per group: {dict(Counter(c['group'] for c in todo.values()))}; already asked {len(known)}", flush=True)
    left = [n for n in todo if n not in known]
    with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        for i, name in enumerate(left, 1):
            known[name] = todo[name] | look(web, name)
            if i % 50 == 0 or i == len(left):
                OUT.write_text(json.dumps(known))
                print(f"{i} asked", flush=True)
    print("\n| Rating then | Asked | Trusted | of these with 15 games in the set | Closed for fair play | Closed otherwise | Not found | Titled |\n|---|---:|---:|---:|---:|---:|---:|---:|")
    for lo, hi, _ in GROUPS:
        g = [a for a in known.values() if a["group"] == f"{lo}-{hi - 1}"]
        good = [a for a in g if trusted(a)]
        print(f"| {lo}-{hi - 1} | {len(g)} | {len(good)} | {sum(a['games'] >= ENOUGH for a in good)} | {sum(a['status'] == 'closed:fair_play_violations' for a in g)} | {sum(a['status'].startswith('closed') and a['status'] != 'closed:fair_play_violations' for a in g)} | {sum(a['status'] == 'not found' for a in g)} | {sum(bool(a.get('title')) for a in g)} |")
    print(f"status: {dict(Counter(a['status'] for a in known.values()))}\nCOMPLETE")


if __name__ == "__main__":
    main()
