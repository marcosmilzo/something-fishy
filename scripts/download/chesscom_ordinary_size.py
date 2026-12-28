"""What would a set of ordinary Chess.com players need: where do their names come from, how many can be trusted, how many requests and how much space?

    uv run python scripts/download/chesscom_ordinary_size.py | tee data/analysis/chesscom_ordinary_size.txt

A probe, not the download: small random samples from Chess.com's public data service, one request at a time, generic name, only public user names are sent.
Nothing is saved but the counts printed here; no names, no games.
Names: the public lists of players per country (they hold recently active players, says Chess.com). 15 random names from each of 12 countries: profile, statistics.
Trusted, as on Lichess (docs/correction-layer.md): account open today, at least a year old before the first month used, at least 500 blitz games, no title needed.
Then for 16 trusted players, spread over the ratings: the months of 2026 used for Lichess (February, April, June, August, October), size and rated blitz games
with clocks and at least 40 half-moves.
"""

import gzip
import json
import random
import time
from collections import Counter
from datetime import UTC, datetime

import httpx
import numpy as np

API, PAUSE, MONTHS, FIRST = "https://api.chess.com/pub/", 0.15, (2, 4, 6, 8, 10), datetime(2025, 2, 1, tzinfo=UTC).timestamp()
COUNTRIES = ("US", "IN", "BR", "DE", "FR", "PH", "ID", "NG", "TR", "MX", "PL", "ZA")
BANDS = ((0, 400), (400, 800), (800, 1200), (1200, 1600), (1600, 2000), (2000, 2400), (2400, 4000))
rng, asked = random.Random(20261228), Counter()


def ask(web, path):
    r = web.get(API + path)
    time.sleep(PAUSE)
    asked[r.status_code] += 1
    if r.status_code == 429:
        raise SystemExit(f"Chess.com asks us to slow down (429) after {asked.total()} requests; stopped")
    return r.json() if r.status_code == 200 else None


def band(rating):
    return next(i for i, (lo, hi) in enumerate(BANDS) if lo <= rating < hi)


def main():
    start, people = time.time(), []
    with httpx.Client(timeout=40, follow_redirects=True, headers={"User-Agent": "chess-research-script"}) as web:
        print("| Country | Names in the list | In alphabetical order? |\n|---|---:|---|")
        for c in COUNTRIES:
            names = (ask(web, f"country/{c}/players") or {}).get("players", [])
            print(f"| {c} | {len(names)} | {'yes' if names == sorted(names) else 'no'}{f', from {names[0][:1]} to {names[-1][:1]}' if names else ''} |")
            for n in rng.sample(names, min(15, len(names))):
                who, stats = ask(web, f"player/{n}"), ask(web, f"player/{n}/stats")
                if who and stats:
                    b = stats.get("chess_blitz", {})
                    people.append({"name": n, "status": who["status"], "old": who["joined"] < FIRST, "title": who.get("title"), "rating": b.get("last", {}).get("rating", 0), "games": sum(b.get("record", {}).get(k, 0) for k in ("win", "loss", "draw")),
                                   "seen": (time.time() - who["last_online"]) / 86400})
        print(f"\n{len(people)} players looked at; status {dict(Counter(p['status'] for p in people))}; titled {sum(p['title'] is not None for p in people)}; online in the last 30 days {sum(p['seen'] < 30 for p in people)}")
        is_open = [p for p in people if not p["status"].startswith("closed")]
        good = [p for p in is_open if p["old"] and p["games"] >= 500]
        print(f"account old enough {sum(p['old'] for p in is_open)}; 500 blitz games {sum(p['games'] >= 500 for p in is_open)}; both (trusted) {len(good)}\n\n| Blitz rating | Looked at, with blitz games | Trusted |\n|---|---:|---:|")
        for i, (lo, hi) in enumerate(BANDS):
            print(f"| {lo}-{hi - 1} | {sum(band(p['rating']) == i for p in is_open if p['games'])} | {sum(band(p['rating']) == i for p in good)} |")
        rng.shuffle(good)
        good.sort(key=lambda p: p["rating"])
        some = [good[i] for i in np.unique(np.linspace(0, len(good) - 1, 16).astype(int))] if good else []
        raw, packed, useful, per_game, full, controls = [], [], [], [], 0, Counter()
        for p in some:
            counts = []
            for m in MONTHS:
                games = (ask(web, f"player/{p['name']}/games/2026/{m:02d}") or {}).get("games", [])
                fine = [g for g in games if g.get("time_class") == "blitz" and g.get("rated") and g.get("rules") == "chess" and "%clk" in g.get("pgn", "") and g["pgn"].count("%clk") >= 40]
                raw.append(len(json.dumps(games)))
                packed.append(len(gzip.compress(json.dumps(games).encode())))
                controls.update(g["time_control"] for g in fine)
                per_game += [len(gzip.compress(json.dumps([{k: g[k] for k in ("url", "pgn", "time_control", "end_time", "white", "black")} for g in fine[:20]]).encode())) / len(fine[:20])] if fine else []
                counts.append(len(fine))
            useful.append(sum(counts))
            full += min(counts) >= 5
        print(f"\n{len(some)} trusted players, five months each: useful blitz games per player {sorted(useful)}; at least 5 in every month: {full}; at least 25 in all: {sum(u >= 25 for u in useful)}")
        print(f"one month of one player: {np.mean(raw) / 1e6:.2f} MB on average as text, largest {max(raw) / 1e6:.1f} MB; kept games only, packed: {np.mean(per_game) / 1e3:.2f} kB per game")
        print(f"time controls: {controls.most_common(8)}")
    print(f"requests by answer: {dict(asked)}, {(time.time() - start) / asked.total():.2f} s each")


if __name__ == "__main__":
    main()
