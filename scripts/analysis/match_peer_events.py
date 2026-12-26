"""Match the dots of the Niemann report (strength_score_dots.py) to tournaments in Gigabase (gigabase_peers.py), without using any engine result.

    uv run python scripts/analysis/match_peer_events.py

Rules, set on Niemann's own events (peer_events_look.py), where the dot lies 2 days before to 3 days after the last game:
  1. only slow over-the-board games: no rapid, blitz or online event, no day with three games or more, at least 4 games, at most 21 days long;
  2. the dot lies 3 days before to 4 days after the last game, and no other tournament of the player, of any length, ends in that window;
  3. no other dot of that player competes for the same tournament;
  4. the dot's area per game is within a factor 1.6 of the player's median (area grows with the number of moves), so few games are missing.
Birth dates are checked too: a wrong one would move all dots of a player by the same number of days.
Writes data/raw/peer_events.pgn (one game per block, with Subject and ReportEvent) and data/analysis/niemann/peer_events.csv.
"""

import re
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

WHO = {"Abdusattorov": r"Abdusattorov", "Deac": r"Deac, ?B", "Erigaisi": r"Erigaisi", "Esipenko": r"Esipenko, ?Andrey", "Firouzja": r"Firouzja",
       "Gukesh": r"Gukesh", "Keymer": r"Keymer, ?V", "Nihal": r"Nihal,? ?Sarin$|Sarin, ?Nihal", "Praggnanandhaa": r"Praggnanandhaa",
       "Van Foreest": r"Van Foreest, ?Jorden", "Xiong": r"Xiong, ?Jeffery"}
FAST = re.compile(r"rapid|blitz|bullet|armageddon|online|chess\.com|chess24|lichess|internet|tie.?break|playoff|titled|speed|simul|960|fischer|banter|"
                  r"champions chess tour|\bcct\b|meltwater|oms prelim|airthings|goldmoney|new in chess|aimchess|chessable|crypto cup|charity|arena|pro league|\btour\b.*(202[012])", re.IGNORECASE)
FAST_TC = {"15+0", "Blitz", "Rapid", "180+0", "1500"}


def load(pattern):
    out, seen = [], set()
    for f in sorted(Path("data/raw/manual").glob("peers_*.pgn")):
        for g in re.split(r"\n\n(?=\[Event )", f.read_text(errors="replace")):
            h = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', g, re.MULTILINE))
            side = next((s for s in ("White", "Black") if re.match(pattern, h[s], re.IGNORECASE)), None)
            if not side or not re.fullmatch(r"\d{4}\.\d\d\.\d\d", h["Date"]) or "00" in h["Date"][5:]:
                continue
            text = re.sub(r"\{[^}]*\}|\s+", " ", g.split("]\n\n", 1)[-1])
            key = (side, h["Date"][:7], text[:220])  # the same game under two names
            if key in seen or len(text) < 60:
                continue
            seen.add(key)
            when = date(*map(int, h["Date"].split(".")))
            out.append({"event": h["Event"], "site": h.get("Site", ""), "date": when, "side": side, "pgn": g,
                        "fast": bool(FAST.search(h["Event"] + " " + h.get("Site", "")) or h.get("TimeControl") in FAST_TC)})
    return sorted(out, key=lambda g: g["date"])


def words(name):
    return {w for w in re.findall(r"[a-z]{4,}", name.lower()) if w not in {"open", "chess", "championship", "international", "masters", "tournament", "festival", "group"}}


def tournaments(games):
    """Games of one name in a row, then names merged when their dates overlap, or follow closely and share a word."""
    runs = []
    for g in games:
        run = next((r for r in reversed(runs[-8:]) if r[-1]["event"] == g["event"] and (g["date"] - r[-1]["date"]).days <= 10), None)
        if run:
            run.append(g)
        else:
            runs.append([g])
    runs.sort(key=lambda r: r[0]["date"])
    merged = []
    for r in runs:
        for m in reversed(merged[-4:]):
            end, start = max(g["date"] for g in m), r[0]["date"]
            if start < end or ((start - end).days <= 2 and (words(m[0]["event"]) & words(r[0]["event"]) or m[0]["site"] == r[0]["site"])):
                m += r
                m.sort(key=lambda g: g["date"])
                break
        else:
            merged.append(list(r))
    return merged


dots = pl.read_csv("data/analysis/niemann/peer_scores.csv", try_parse_dates=True)
kept, texts = [], []
for who, pattern in WHO.items():
    games = load(pattern)
    per_day = {}
    for g in games:
        per_day[g["date"]] = per_day.get(g["date"], 0) + 1
    slow = [g for g in games if not g["fast"] and per_day[g["date"]] <= 2]
    events = tournaments(slow)
    mine = [d for d in dots.filter(player=who).iter_rows(named=True) if d["date"] >= date(2015, 1, 10)]
    found = []
    for d in mine:
        near = [e for e in events if -3 <= (d["date"] - max(g["date"] for g in e)).days <= 4]
        if len(near) == 1 and 4 <= len(near[0]) and (near[0][-1]["date"] - near[0][0]["date"]).days <= 21:
            found.append((d, near[0]))
    found = [(d, e) for d, e in found if sum(e is f for _, f in found) == 1]
    ratio = np.array([d["area"] / len(e) for d, e in found])
    good = [(d, e) for (d, e), q in zip(found, ratio) if 1 / 1.6 <= q / np.median(ratio) <= 1.6]
    gap = [(d["date"] - e[-1]["date"]).days for d, e in found]
    print(f"{who:15} {len(slow):4} slow games, {len(mine)} dots since 2015, one tournament near: {len(found)}, right size: {len(good)}; days after last game: median {np.median(gap):+.0f}")
    for d, e in good:
        name = max({g["event"] for g in e}, key=[g["event"] for g in e].count)
        label = f"{who} | {name} | {e[-1]['date']}"
        kept.append((who, label, e[0]["date"], e[-1]["date"], len(e), d["score"], d["area"]))
        texts += [f'[Subject "{g["side"]}"]\n[ReportEvent "{label}"]\n{g["pgn"].strip()}' for g in e]
out = pl.DataFrame(kept, schema=["player", "event", "first", "last", "games", "event_strength", "area"], orient="row")
out.write_csv("data/analysis/niemann/peer_events.csv")
Path("data/raw/peer_events.pgn").write_text("\n\n".join(texts) + "\n")
print(f"\n{len(out)} tournaments, {out['games'].sum()} games, scores {out['event_strength'].min()} to {out['event_strength'].max()}, typical spread {out['event_strength'].std():.1f}")
with pl.Config(tbl_rows=-1, fmt_str_lengths=75, tbl_width_chars=170):
    print(out.drop("area", "player"))
