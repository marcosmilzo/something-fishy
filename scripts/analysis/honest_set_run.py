"""Engine, Allie and Maia-3 on the larger honest set, in rounds: every round adds 5 games (one from each month) for every player, so any stop leaves a balanced set.

    caffeinate -i nice -n 5 uv run python scripts/analysis/honest_set_run.py engine --nodes N --skip LIMIT --rounds R --workers 7
    caffeinate -i sh scripts/locked_run.sh data/analysis/honest_set .venv/bin/python scripts/analysis/honest_set_run.py allie --rounds R      # or maia3
    uv run python scripts/analysis/honest_set_run.py state                                            # which rounds are complete?

Works while scripts/download/honest_set.py is still running: takes the players that are there, waits for more, ends when all rounds asked for are done.
One small file per player and round, written whole or not at all; run again to continue. Positions: the player's moves from half-move 17 on, as in the
other sets. Forced moves are left out for engine and Maia-3. Number of nodes and skip limit: honest_set_nodes.py. A position that the quick search
(10,000 nodes) puts above the skip limit is saved as decided, with the quick values.
Writes data/analysis/honest_set/{engine,allie,maia3}/rR_NAME.parquet.
"""

import argparse
import json
import re
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from io import StringIO
from pathlib import Path

import chess
import chess.pgn
import polars as pl

SRC, OUT, FIRST, ROUNDS, PER_MONTH = Path("data/raw/honest_set"), Path("data/analysis/honest_set"), 16, 20, 1
KEYS = ["game", "player", "ply"]


def games(name: str, round_: int) -> list[dict]:
    """The round's 5 games of a player: number R of each month's 20."""
    texts = ["[Event " + g for g in ("\n" + (SRC / f"{name}.pgn").read_text()).split("\n[Event ")[1:]]
    months: dict[str, list[str]] = {}
    for t in texts:
        months.setdefault(re.search(r'UTCDate "(\d{4}\.\d\d)', t)[1], []).append(t)
    assert len(months) == 5, name
    assert all(len(v) == 20 for v in months.values()), name
    out = []
    for month in sorted(months):
        for t in months[month][PER_MONTH * round_ : PER_MONTH * (round_ + 1)]:
            g = chess.pgn.read_game(StringIO(t))
            h, nodes = g.headers, list(g.mainline())
            out.append({"game": h["Site"].rsplit("/", 1)[1], "player": name, "date": h["UTCDate"], "time": h["UTCTime"], "tc": h["TimeControl"], "elo": (int(h["WhiteElo"]), int(h["BlackElo"])),
                        "side": 0 if h["White"].lower() == name.lower() else 1, "moves": [n.move.uci() for n in nodes], "clocks": [n.clock() for n in nodes]})
    return out


def positions(gs: list[dict]) -> pl.DataFrame:
    rows = []
    for g in gs:
        board, side = chess.Board(), g["side"]
        for ply, m in enumerate(g["moves"]):
            if ply >= FIRST and ply % 2 == side and board.legal_moves.count() > 1:
                rows.append({"game": g["game"], "player": g["player"], "date": g["date"], "time": g["time"], "tc": g["tc"], "ply": ply, "fen": board.fen(), "history": " ".join(g["moves"][:ply]), "played": m,
                             "elo": g["elo"][side], "opp_elo": g["elo"][1 - side], "clock": g["clocks"][ply - 2], "clock_after": g["clocks"][ply]})
            board.push_uci(m)
    return pl.DataFrame(rows, schema_overrides={"clock": pl.Float64, "clock_after": pl.Float64})


def save(d: pl.DataFrame, path: Path) -> None:
    unfinished = path.with_suffix(".unfinished")
    d.write_parquet(unfinished)
    unfinished.rename(path)


def engine_unit(name, round_, nodes, skip, path):
    from deep_values_pass import work

    d = positions(games(name, round_))
    rows = d.select("fen", "played").rows()
    out = work((rows, 10_000, None))
    todo = [i for i, r in enumerate(out) if abs(r[3][0]) <= skip]
    for i, r in zip(todo, work(([rows[i] for i in todo], nodes, None)), strict=True):
        out[i] = r
    deep = set(todo)
    save(d.drop("history").with_columns(moves=pl.Series([r[2] for r in out]), values=pl.Series([r[3] for r in out]), played_cp=pl.Series([r[4] for r in out]), nodes=pl.Series([nodes if i in deep else 10_000 for i in range(len(out))])), path)


def units(rounds: int) -> tuple[list[tuple[str, int]], bool]:
    """Everything that can be done now, first rounds first, players in the order they came in; and whether the download has ended."""
    tried = json.loads((SRC / "tried.json").read_text())
    names = [n for n, x in tried.items() if x["in"] and (SRC / f"{n}.pgn").exists()]
    return [(n, r) for r in range(rounds) for n in names], "COMPLETE" in (SRC / "log.txt").read_text()


def next_unit(folder: Path, rounds: int, busy=()):
    while True:
        every, ended = units(rounds)
        for u in every:
            if u not in busy and not (folder / f"r{u[1]}_{u[0]}.parquet").exists():
                return u
        if ended or busy:
            return None
        time.sleep(20)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("engine", "allie", "maia3", "state"))
    ap.add_argument("--rounds", type=int, default=ROUNDS)
    ap.add_argument("--nodes", type=int, default=300_000)
    ap.add_argument("--skip", type=int, default=100_000)
    ap.add_argument("--workers", type=int, default=7)
    ap.add_argument("--device", default="mps")
    ap.add_argument("--units", type=int, help="only this many, for a trial")
    a = ap.parse_args()
    if a.what == "state":
        every, ended = units(ROUNDS)
        n = len(every) // ROUNDS
        print(f"{n} players{'' if ended else ' so far'}; done per round: " + "; ".join(f"{w} {[len(list((OUT / w).glob(f'r{r}_*.parquet'))) for r in range(ROUNDS)]}" for w in ("engine", "allie", "maia3")))
        return
    folder, start, done = OUT / a.what, time.time(), 0
    folder.mkdir(parents=True, exist_ok=True)
    if a.what == "engine":
        busy = {}
        with ProcessPoolExecutor(a.workers) as ex:
            while True:
                while len(busy) < a.workers and (a.units is None or done + len(busy) < a.units):
                    u = next_unit(folder, a.rounds, set(busy.values()))
                    if u is None:
                        break
                    busy[ex.submit(engine_unit, *u, a.nodes, a.skip, folder / f"r{u[1]}_{u[0]}.parquet")] = u
                if not busy:
                    break
                ready, _ = wait(busy, timeout=60, return_when=FIRST_COMPLETED)
                for f in ready:
                    f.result()
                    last, done = busy.pop(f), done + 1
                    print(f"{done} done, round {last[1]}, {time.time() - start:.0f} s", flush=True)
    else:
        if a.what == "allie":
            import torch
            from allie_predict import WEIGHTS, read, reference

            net = reference.Engine(WEIGHTS, device=a.device).ref
            if a.device == "cpu":
                torch.set_num_threads(4)

            def answer(gs):
                return pl.DataFrame([r for g in gs for r in read(net, g)])
        else:
            from maia3_predict import predict

            def answer(gs):
                d = positions(gs)
                return d.select(*KEYS, "played").with_columns(maia3=pl.Series([json.dumps(p) for p in predict(d.to_dicts(), a.device)]))

        while (a.units is None or done < a.units) and (u := next_unit(folder, a.rounds)) is not None:
            save(answer(games(*u)), folder / f"r{u[1]}_{u[0]}.parquet")
            done += 1
            print(f"{done} done, round {u[1]}, {time.time() - start:.0f} s", flush=True)
    print(f"END: {done} units, {time.time() - start:.0f} s")


if __name__ == "__main__":
    main()
