"""Where was the program wrong in the final test, and why? For the film's slide "Where we were wrong" (docs/post/documentary.md) and the note docs/player-score.md.

    uv run python scripts/analysis/documentary_wrong.py      # writes data/analysis/documentary_wrong.json, prints the cases

Computes nothing new: it reads what final_test.py stored for the 17 locked players. The games are chosen by rule, fixed on 29 December, not by taste:
  missed:  the helped game (10 judged moves or more) with the lowest score
  accused: the honest game with the highest score
  set:     the honest set of 10 to 25 games that ended among the strangest 1% (part B of the test, the same draw of games)
Nothing in the detector changes because of this. No player names are printed or kept.
"""

import json
import sys
from pathlib import Path

import chess
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent))
from judge_player import judge

from fishy.models import verdict as v

FOLDER, OUT = Path("data/analysis/final_test/locked"), Path("data/analysis/documentary_wrong.json")


def case(x: pl.DataFrame, truth: dict) -> dict:
    r = judge(x, "lichess")
    a, b = r["models"]["allie"], r["models"]["maia3"]
    ev, chance = (a["evidence"] + b["evidence"]) / 2, (a["chance"] + b["chance"]) / 2
    rows = x.to_dicts()
    helped = [truth[w["game"], " ".join(w["fen"].split()[:4]), w["played"]] for w in rows]
    top = int(np.argmax(ev))
    return {"rating": rows[0]["elo"], "score": round(r["main"], 2), "allie": round(a["main"], 2), "maia3": round(b["main"], 2), "higher": r["main higher"], "evidence": ev.round(2).tolist(), "helped": helped,
            "moves": [{"fen": w["fen"], "played": w["played"], "san": chess.Board(w["fen"]).san(chess.Move.from_uci(w["played"])), "first": w["played"] == w["moves"][0], "person": round(100 * float(c), 1)}
                      for w, c in zip(rows, chance, strict=True)], "top": top}


def main() -> None:
    helped = {(g["game"], g["player"]): g["helped"] for g in json.loads((FOLDER / "games.json").read_text())}
    d = pl.read_parquet(FOLDER / "engine.parquet")
    for m in v.MODELS:
        d = d.join(pl.read_parquet(FOLDER / f"{m}.parquet"), on=["game", "player", "ply"], how="inner", maintain_order="left")
    d = d.filter(pl.col("values").list.first().abs() <= v.OPEN).sort("player", "game", "ply")
    full = pl.read_parquet("data/external/chessfraud/full.parquet", columns=["game_id", "position_before", "move_player", "is_cheating_move"])
    truth = {(g, " ".join(f.split()[:4]), m): bool(c) for g, f, m, c in full.iter_rows()}
    one = [(judge(x, "lichess")["main"], helped[g, p], x) for (p, g), x in d.group_by("player", "game", maintain_order=True) if len(x) >= 10]
    missed, accused = min((o for o in one if o[1]), key=lambda o: o[0]), max((o for o in one if not o[1]), key=lambda o: o[0])
    out = {"missed": case(missed[2], truth), "accused": case(accused[2], truth)}
    for name, c in out.items():
        print(f"\n{name}: rated {c['rating']}, score {c['score']} (Allie {c['allie']}, Maia-3 {c['maia3']}), {c['higher']} of 279 higher, {len(c['evidence'])} judged moves, {sum(c['helped'])} helped")
        for i, (m, e, h) in enumerate(zip(c["moves"], c["evidence"], c["helped"], strict=True)):
            print(f"  {i:2} {m['san']:7} {'engine first' if m['first'] else '':12} person {m['person']:5}%  bar {e:+.2f} {'HELP' if h else ''}")
    # the honest set at the top: the same draw as in final_test.report
    draw = np.random.default_rng(1)
    for player in np.unique(d["player"].to_numpy()):
        names = list(draw.permutation(sorted(g for (g, p), h in helped.items() if p == player and not h))[: v.MOST])
        x = d.filter(pl.col("player") == player, pl.col("game").is_in(names))
        if x["game"].n_unique() < v.FEWEST:
            continue
        r = judge(x.sort("game", "ply"), "lichess")
        print(f"honest set: rated {x['elo'].min()}-{x['elo'].max()}, {x['game'].n_unique()} games, {len(x)} moves, score {r['main']:+.2f}, {r['main higher']} higher")
        if r["main higher"] <= 3:
            games = [case(g, truth) for (_,), g in x.sort("game", "ply").group_by("game", maintain_order=True)]
            out["set"] = {"rating": round(float(x["elo"].mean())), "score": round(r["main"], 2), "higher": r["main higher"], "games": [{k: g[k] for k in ("evidence", "score", "higher")} for g in games]}
            print("  at the top. Models:", {m: round(r["models"][m]["main"], 2) for m in r["models"]}, " single games:", sorted(g["score"] for g in games), " helped moves in them:", sum(sum(g["helped"]) for g in games))
            without = x.filter(pl.col("game") != max(((g["game"][0], judge(g, "lichess")["main"]) for (_,), g in x.group_by("game")), key=lambda z: z[1])[0])
            print("  without its strangest game:", round(judge(without.sort("game", "ply"), "lichess")["main"], 2), "higher:", judge(without.sort("game", "ply"), "lichess")["main higher"])
            calm = [g["game"][0] for (_,), g in x.group_by("game") if judge(g, "lichess")["main"] <= 1]
            y = judge(x.filter(pl.col("game").is_in(calm)).sort("game", "ply"), "lichess")
            out["set"]["calm_games"], out["set"]["calm_higher"] = len(calm), y["main higher"]
            print("  only its", len(calm), "games with a score up to 1:", round(y["main"], 2), "higher:", y["main higher"])
    OUT.write_text(json.dumps(out))


if __name__ == "__main__":
    main()
