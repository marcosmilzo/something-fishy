"""Which of the report's 75 over-the-board events do we have moves for, and which must be found by hand?

    uv run python scripts/download/niemann_games.py
    uv run python scripts/analysis/niemann_games_coverage.py --list      # every event name found in the archive
    uv run python scripts/analysis/niemann_games_coverage.py             # coverage of the 75 events
    uv run python scripts/analysis/niemann_games_coverage.py --write     # the same, and rewrite docs/niemann-games.md

Games downloaded by hand go in data/raw/manual/, in any number of .pgn files, or .rtf files saved by TextEdit (any events, any order). A game without a date
takes the one its file name starts with, e.g. 2016.07.05_anything.rtf (first day of the event). They are matched by date only: each game
belongs to the latest event of the report that started on or before that day, at most 14 days earlier.
"""

import csv
import io
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import chess.pgn

found = defaultdict(list)
HANS = re.compile(r"^(Niemann,? ?Hans.*|Hans.*Niemann|Niemann|HansNiemann|.*Hans Moke.*)$", re.IGNORECASE)
text = io.StringIO(Path("data/raw/niemann_otb.pgn").read_text())
while (h := chess.pgn.read_headers(text)) is not None:
    found[h.get("Event", "?")].append(h)

if "--list" in sys.argv:
    for name, hs in sorted(found.items(), key=lambda x: min(h.get("Date") or "" for h in x[1])):
        dates = sorted(h.get("UTCDate", h.get("Date", "?")) for h in hs)
        print(f"{len(hs):3} {dates[0]}..{dates[-1]} | {name} | {hs[0].get('Site', '')} | {hs[0].get('TimeControl', '')} | {hs[0].get('BroadcastName', '')}")
    raise SystemExit

# Report's event -> words in the archive's event or broadcast name. Matched on name and date, then checked on score.
WORDS = {
    "7th Sunway": "Sitges", "5th Vergani Cup Dec 2020": "Vergani", "5th Vergani Cup Jan 2021": "Vergani", "1st Spring": "Bassano",
    "1st Easter": "Bassano", "National Open 2021": "US National", "49th Annual World Open": "World Open", "ch-USA Junior 2021": "Junior",
    "121st US Open": "U.S. Open|US Open|U. S. Open", "2nd Tras": "Braganca", "Guimaraes": "Guimaraes", "TCh-SRB Premier 2021": "SRB|Serbian",
    "4th Sharjah": "Sharjah", "Junior U21": "Junior|Jumior", "FIDE Grand Swiss 2021": "Grand Swiss|GS Open|Riga", "President": "Uzbek",
    "8th Sunway": "Sunway", "Vergani Cup Jan 2022": "Vergani", "St Louis Spring A": "Spring", "Kvika": "Reyk|ROpen", "55th": "Capablanca",
    "27th Sigeman": "Sigeman", "Bundesliga 2021": "Bundesliga", "5th Sharjah": "Sharjah", "4th Prague": "Prague", "Stepan": "Avagyan",
    "TCh-TUR": "Turk|Super Ligi",
}
events = list(csv.DictReader(open("data/analysis/niemann/events.csv")))  # noqa: SIM115
text = io.StringIO(Path("data/raw/niemann_otb.pgn").read_text())
games = []
while (g := chess.pgn.read_game(text)) is not None:
    if HANS.match(g.headers["White"]) or HANS.match(g.headers["Black"]):
        games.append(g)
starts = sorted(date(*map(int, re.search(r"\d{4}\.\d\d\.\d\d", f"{e['date']} {e['event']}")[0].split("."))) for e in events)


# checked by hand with --groups: fast, online and tie-break games, and three tournaments outside the report
NOT_IN_REPORT = re.compile(r"blitz|rapid|pro league|crypto cup|\bTB$|play-?off|US Class Master|Washington Int|Mix 201", re.IGNORECASE)
# played on the edge of the next or previous event, so the date alone would put them in the wrong one
BY_NAME = {"Mix 157": date(2021, 2, 14), "13th Philadelphia Int": date(2019, 6, 27)}


def report_start(g) -> date | None:
    name = g.headers.get("Event", "")
    if NOT_IN_REPORT.search(name):
        return None
    for part, start in BY_NAME.items():
        if part in name:
            return start
    try:
        day = date(*map(int, g.headers["Date"].split(".")))
    except ValueError:
        return None
    before = [s for s in starts if s <= day <= s + timedelta(14)]
    return max(before, default=None)


manual = []
Path("data/raw/manual").mkdir(parents=True, exist_ok=True)
for file in sorted(f for f in Path("data/raw/manual").iterdir() if f.suffix.lower() in (".pgn", ".rtf")):
    if file.suffix.lower() == ".rtf":  # textutil is part of macOS
        content = subprocess.run(["textutil", "-convert", "txt", "-stdout", str(file)], capture_output=True, text=True, check=True).stdout
    else:
        content = file.read_text(encoding="utf-8-sig", errors="replace")
    text, before = io.StringIO(content), len(manual)
    while (g := chess.pgn.read_game(text)) is not None:
        if HANS.match(g.headers["White"]) or HANS.match(g.headers["Black"]):
            if not re.fullmatch(r"\d{4}\.\d\d\.\d\d", g.headers.get("Date", "")) and (day := re.match(r"\d{4}\.\d\d\.\d\d", file.name)):
                g.headers["Date"] = day[0]
            if not report_start(g):
                print(f"NOT USED, no date or outside the report's events: {g.headers['White']} - {g.headers['Black']} in {file.name}")
            manual.append(g)
    print(f"{len(manual) - before} of his games in {file}")
print(f"{len(games)} games are his (the rest belong to other Niemanns)")

rows, used = [], 0
for e in events:
    key = next((k for k in WORDS if e["event"].startswith(k)), None)
    e["date"] = re.search(r"\d{4}\.\d\d\.\d\d", f"{e['date']} {e['event']}")[0]  # a few rows have it twice or inside the name
    start = date(*map(int, e["date"].split(".")))
    window = 130 if e["event"].startswith("Bundes") else 7 if "Vergani Cup Dec" in e["event"] else 20
    seen = {}
    for g in games if key else []:
        h = g.headers
        when = h.get("UTCDate") or h["Date"]
        when = h["Date"] if "?" in when else when
        name = f"{h['Event']} {h.get('BroadcastName', '')}"
        if not re.search(WORDS[key], name, re.IGNORECASE) or re.search("blitz|rapid", name, re.IGNORECASE):
            continue
        try:
            day = date(*map(int, when.split(".")))
        except ValueError:
            day = start  # undated: accept on the name
        moves = " ".join(m.uci() for m in g.mainline_moves())
        if start - timedelta(2) <= day <= start + timedelta(window) and len(moves) > 40 and h["Result"] != "*":
            seen[moves] = g
    if len(seen) < float(e["games"]):
        for g in manual:
            moves = " ".join(m.uci() for m in g.mainline_moves())
            twin = any(moves[:120] == m[:120] for m in seen)  # same game from two sources, perhaps cut at the end
            if report_start(g) == start and len(moves) > 40 and g.headers["Result"] != "*" and not twin:
                seen[moves] = g
    mine = list(seen.values())
    score = sum({"1-0": 1, "0-1": 0, "1/2-1/2": 0.5}[g.headers["Result"]] if HANS.match(g.headers["White"])
                else {"1-0": 0, "0-1": 1, "1/2-1/2": 0.5}[g.headers["Result"]] for g in mine)
    want = int(float(e["games"]))
    rows.append((e, len(mine), score))
    used += len(mine)
    for g in mine:
        g.headers["ReportEvent"] = e["event"]
        g.headers["ReportDate"] = e["date"]
Path("data/raw/niemann_report_events.pgn").write_text("\n\n".join(str(g) for g in games + manual if "ReportEvent" in g.headers) + "\n")

print("\n| Event | Date | Report: games | We have | Report: win rate | Ours |\n|---|---|---:|---:|---:|---:|")
for e, n, score in rows:
    if n:
        print(f"| {e['event']} | {e['date']} | {float(e['games']):.0f} | {n} | {float(e['win_rate']):.0f}% | {100 * score / n:.0f}% |")
full = sum(n >= float(e["games"]) for e, n, _ in rows)
print(f"\n{sum(n > 0 for _, n, _ in rows)} of {len(rows)} events, {used} games; {full} events complete")
if "--groups" in sys.argv:  # what the games of an event call themselves, where our count or score differs from the report
    for e, n, score in rows:
        if n != float(e["games"]) or abs(100 * score / max(n, 1) - float(e["win_rate"])) > 1:
            print(f"\n{e['event']} {e['date']}: report {e['games']} games, {e['win_rate']}%, his rating {e['elo']}, opponents {e['opp_elo']}; ours {n}, {100 * score / max(n, 1):.0f}%")
            for g in games + manual:
                h = g.headers
                if h.get("ReportEvent") == e["event"]:
                    print(f"    {h['Date']} r{h.get('Round')} [{h['Event']} | {h.get('EventType', '')} {h.get('TimeControl', '')} | {h.get('Source', '')}] {h['White']} {h.get('WhiteElo')} - {h['Black']} {h.get('BlackElo')} {h['Result']} {len(list(g.mainline_moves()))}")
print("\nTo find by hand (or complete):")
for e, n, _ in rows:
    if n < float(e["games"]):
        print(f"- {e['date']}  {e['event']}: {float(e['games']) - n:.0f} of {float(e['games']):.0f} games")

if "--write" in sys.argv:
    def name(e):
        return re.sub(r" \d{4}\..*", "", e["event"])

    gone = sorted((e for e, n, _ in rows if n == 0), key=lambda e: e["date"])
    part = sorted(((e, n) for e, n, _ in rows if 0 < n < float(e["games"])), key=lambda x: x[0]["date"])
    first = {e["event"] for e in sorted(gone, key=lambda e: -abs(float(e["overperformance"])))[:10]}
    Path("docs/niemann-games.md").write_text(f"""# Niemann's games: what we have and what to find by hand

Written by `scripts/analysis/niemann_games_coverage.py --write`; do not edit by hand. The Chess.com report scores 75 over-the-board events.
We have **{len(rows) - len(gone)} events, {used} games** ({full} events complete). Games are in `data/raw/`, on this Mac only. Sources:

- **[Lumbra's Gigabase](https://lumbrasgigabase.com/en/download-area-en/)** by Michael Jansen (free, CC BY-NC 4.0), files "OTB 2015-2019" and "OTB 2020-2024". Downloaded by hand into `data/raw/`; `gigabase_player.py` takes his games out without unpacking them.
- **Lichess's broadcast archive** (`scripts/download/niemann_games.py`), preferred when both have a game, because it has the clock times.
- **Argedrez** and **ChessTempo**: a few games, by hand. Both sites forbid our scripts.

To add games, save any `.pgn` or `.rtf` file in `data/raw/manual/` and run the script again. Games are matched by date; a file whose games have no date must start with one, like `2016.08.07_windsor.pgn`.

## Missing completely: {len(gone)}

| Starts | Event | Games | His points | His rating | Average opponent | Strength Score | Above or below his usual | Priority |
|---|---|---:|---:|---:|---:|---:|---:|---|
""" + "\n".join(f"| {e['date']} | {name(e)} | {float(e['games']):.0f} | {round(float(e['games']) * float(e['win_rate']) / 50) / 2:g} | {float(e['elo']):.0f} | {float(e['opp_elo']):.0f} | {e['event_strength']} | {float(e['overperformance']):+.1f} | {'**first**' if e['event'] in first else ''} |" for e in gone)
        + "\n\n**Windsor** (North American Youth Chess Championship, 7-11 August 2016): searched on the organiser's site, a Canadian federation forum thread and all 2016 games in Gigabase, without success (`windsor_links.py`, `gigabase_windsor.py`). The organiser published games only for its other youth event that summer.\n\n## Almost complete (low priority)\n\n| Date | Event | Missing |\n|---|---|---|\n"
        + "\n".join(f"| {e['date']} | {name(e)} | {float(e['games']) - n:.0f} of {float(e['games']):.0f} |" for e, n in part)
        + "\n\nA few events differ slightly from the report (for example 67% instead of 61% at the 4th Sharjah Masters), probably a wrong result in one source.\n")
    print("-> docs/niemann-games.md")
