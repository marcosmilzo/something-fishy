"""How many Lichess accounts marked by the site have enough blitz games in the file of May 2026, and what else marks them? For the marked accounts test.

    uv run python scripts/analysis/marked_accounts_count.py | tee data/analysis/marked_count.txt

The file (0x64RT, 181 MB packed) holds the games of May 2026 with at least one account that Lichess marked later. No header says which side
was marked (all fields are printed), so Lichess is asked: scripts/download/marked_accounts_ask.py. A mark can mean engine help, but also sandbagging, boosting and other breaches: a noisy label.
Reads headers only, saves data/analysis/marked_games.parquet (one row per blitz game and player), prints counts and no names.
"""

import io
import re
import subprocess

import polars as pl

SRC = "data/external/0x64RT-tosviolation/lichess_db_standard_rated_2026-05_flagged_games.pgn.zst"
FIELD = re.compile(r'\[(\w+) "([^"]*)"\]')


def main() -> None:
    rows, fields, h, first = [], {}, {}, None
    with subprocess.Popen(["zstdcat", SRC], stdout=subprocess.PIPE) as p:
        for line in io.TextIOWrapper(p.stdout, encoding="utf-8", errors="replace"):
            if line[0] == "[" and (m := FIELD.match(line)):
                h[m[1]] = m[2]
            elif line.strip() and h:
                for k in h:
                    fields[k] = fields.get(k, 0) + 1
                first = first or {k: v for k, v in h.items() if k not in ("White", "Black", "Site")}
                tc = h.get("TimeControl", "-").split("+")
                seconds = int(tc[0]) + 40 * int(tc[1]) if len(tc) == 2 else 0
                if 180 <= seconds < 480:
                    rows.append((h["Site"].rsplit("/", 1)[1], h["White"], h["Black"], h["WhiteElo"], h["BlackElo"], h.get("WhiteTitle", ""), h.get("BlackTitle", ""), h.get("UTCDate"), h.get("UTCTime"), h["TimeControl"], h.get("Termination"),
                                 h.get("Event"), line.count("%clk"), line.count(". ") , h.get("Result")))
                h = {}
    print("fields:", fields)
    print("first game without names:", first)
    d = pl.DataFrame(rows, orient="row", schema=["game", "white", "black", "white_elo", "black_elo", "white_title", "black_title", "date", "time", "tc", "end", "event", "clocks", "numbers", "result"])
    d.write_parquet("data/analysis/marked_games.parquet")
    print(f"{len(d)} blitz games, {d['game'].n_unique()} different; with 40 clock times or more: {(d['clocks'] >= 40).sum()}")
    s = pl.concat([d["white"], d["black"]]).value_counts()
    print("players:", len(s), "; with at least 5, 10, 20, 50 games:", [(s["count"] >= n).sum() for n in (5, 10, 20, 50)])


if __name__ == "__main__":
    main()
