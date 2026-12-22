"""Stream the first N matching games from a Lichess monthly dump into a local PGN + Parquet.

    uv run python scripts/sample_lichess.py --month 2024-01 --n 2000
"""

import argparse
from pathlib import Path

import polars as pl
from tqdm import tqdm

from fishy.ingest.lichess_dump import GameFilter, iter_games, month_url


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--month", default="2024-01")
    ap.add_argument("--source", help="local .pgn.zst instead of streaming from the URL")
    ap.add_argument("--n", type=int, default=2000)
    ap.add_argument("--out", type=Path, default=Path("data/raw"))
    ap.add_argument("--speeds", nargs="+", choices=("bullet", "blitz", "rapid", "classical"), default=["blitz", "rapid"])
    args = ap.parse_args()

    source = args.source or month_url(args.month)
    args.out.mkdir(parents=True, exist_ok=True)
    name = f"sample_{args.month}_{args.n}"
    if args.speeds != ["blitz", "rapid"]:
        name += "_" + "-".join(args.speeds)
    pgn_path = args.out / f"{name}.pgn"
    flt = GameFilter(events=tuple(f"Rated {s.capitalize()} game" for s in args.speeds))
    rows = []
    with open(pgn_path, "w") as fh:
        for game in tqdm(iter_games(source, flt), total=args.n):
            print(game, file=fh, end="\n\n")
            h = game.headers
            rows.append({
                "game_id": h.get("Site", "").rsplit("/", 1)[-1],
                "white": h.get("White"), "black": h.get("Black"),
                "white_elo": int(h["WhiteElo"]), "black_elo": int(h["BlackElo"]),
                "event": h.get("Event"), "time_control": h.get("TimeControl"),
                "result": h.get("Result"), "termination": h.get("Termination"),
                "utc_date": h.get("UTCDate"), "opening_eco": h.get("ECO"),
                "plies": sum(1 for _ in game.mainline()),
                "has_eval": game.next() is not None and game.next().eval() is not None,
            })
            if len(rows) >= args.n:
                break
    pl.DataFrame(rows).write_parquet(args.out / f"{name}.parquet")
    print(f"wrote {len(rows)} games -> {pgn_path}")


if __name__ == "__main__":
    main()
