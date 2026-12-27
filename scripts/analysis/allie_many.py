# ruff: noqa: I001  (allie_predict makes the authors' code findable, so it comes first)
"""Allie reads several games in one go: the same answers as one game at a time, faster?

    sh scripts/locked_run.sh data/analysis/allie .venv/bin/python scripts/analysis/allie_many.py mps 2 4      # device, then games per reading

Eight games of the dated pilot. A first try with 24 games of the larger honest set and up to 8 per reading was stopped after 10 minutes: memory full.

The authors' code reads the tokens of one game; every token has a mask of the tokens it may look at, a parent and a place. So games can stand side by side in one
reading, each blind to the others. Only the first token of a game needs care: the authors add the header (ratings, time control) to token 0 alone. Here every
game's first token gets its own extra row in the embedding tables, with its header already added. The authors' files stay as they are.
Check, fixed before the run (2026-12-27): largest difference in any move's chance from one game at a time below 0.005, the limit of allie_predict.py --check.
"""

import json
import sys
import time

import chess
import torch
from allie_predict import WEIGHTS, reference
from allie.lichess.api import _features, parse_time_control
from allie.lichess.behaviour import CENTRES
from allie.lichess.tokens import HEADER, MOVE_ID, MOVE_START, START, advance, fill, header
from torch.nn import functional as F


@torch.no_grad()
def logits(ref, games):
    """One table of logits per game, a row per token, as ref.read(...).every."""
    w, dev = dict(ref.w), ref.device
    parts, extra, rows = [], ([], []), []
    for g in games:
        base, inc = parse_time_control(g["tc"])
        clocks = fill([None if c is None else int(c + 0.5) for c in g["clocks"]], base)
        tokens = header(base, inc, *g["elo"]) + [MOVE_ID[m] for m in g["moves"]]
        feats = _features(tokens, base, inc, clocks)
        states = [START]
        for t in tokens[HEADER:]:
            states.append(advance(states[-1], t))
        boards = torch.tensor([list(s) for s in states])
        last = F.pad((boards[1:, :64] != boards[:-1, :64]).to(torch.uint8), (0, 0, 1, 0))
        moved = torch.stack((last, F.pad(last[:-1], (0, 0, 1, 0))), -1)
        ids = [int(x) for x in tokens[1:HEADER]]
        head = [x - 10 if x < MOVE_START else 368 + j for j, x in enumerate(ids[:2])] + [370 + 10 * j + x for j, x in enumerate(ids[2:])]
        for table, name in zip(extra, ("", "2"), strict=True):
            table.append(w[f"embed{name}"][tokens[HEADER - 1]] + w[f"header{name}"][torch.tensor(head, device=dev)].sum(0))
        rows.append(int(tokens[HEADER - 1]))
        parts.append((torch.tensor(tokens[HEADER - 1 :]), boards, moved, torch.tensor(feats[HEADER - 1 :], dtype=torch.float32)))
    size, new = [len(p[0]) for p in parts], len(w["embed"])
    for name, table in zip(("embed", "embed2"), extra, strict=True):
        assert len(w[name]) == new
        w[name] = torch.cat((w[name], torch.stack(table)))
    for k in [k for k in w if k.startswith("value_embed.")]:
        assert len(w[k]) == new
        w[k] = torch.cat((w[k], w[k][torch.tensor(rows, device=dev)]))
    begin = [sum(size[:i]) for i in range(len(size))]
    tok = torch.cat([p[0] for p in parts])
    tok[torch.tensor(begin)] = new + torch.arange(len(parts))
    pos = torch.cat([torch.arange(n) for n in size])
    parent = torch.cat([torch.arange(b - 1, b + n - 1) for b, n in zip(begin, size, strict=True)])
    parent[torch.tensor(begin)] = -1
    game = torch.repeat_interleave(torch.arange(len(size)), torch.tensor(size))
    sees = (game[:, None] == game) & (pos <= pos[:, None])
    # moves of other games must not be mistaken for the extra rows
    assert new >= reference.MOVE.stop
    cache = reference.Cache(ref, len(tok))
    _, z = ref.forward(w, cache, tok.to(dev), *(torch.cat([p[i] for p in parts]).to(dev) for i in (1, 2, 3)), parent.to(dev), pos.to(dev), sees.to(dev), None)
    return z.float().cpu().split(size)


def read_many(ref, games):
    """The rows of allie_predict.read for all these games."""
    out = []
    for g, z in zip(games, logits(ref, games), strict=True):
        board = chess.Board()
        for ply, m in enumerate(g["moves"]):
            if ply % 2 == g["side"]:
                legal = [x.uci() for x in board.legal_moves]
                p = z[ply][[MOVE_ID[x] for x in legal]].softmax(-1).tolist()
                seconds = z[ply][reference.TIME].softmax(-1).numpy()
                out.append({"game": g["game"], "player": g["player"], "ply": ply, "played": m, "allie": json.dumps({a: round(b, 6) for a, b in zip(legal, p, strict=True)}),
                            "think_expected": float(seconds @ CENTRES), "think_bins": seconds.tolist(), "wdl": z[ply][reference.WDL].softmax(-1).tolist(), "opponent_clock_known": ply == 0 or g["clocks"][ply - 1] is not None})
            board.push_uci(m)
    return out


if __name__ == "__main__":
    import polars as pl
    from allie_predict import read

    ref = reference.Engine(WEIGHTS, device=sys.argv[1]).ref
    some = [{**g, "elo": (g["white_elo"], g["black_elo"])} for g in pl.read_parquet("data/analysis/dated_pilot/games.parquet")[:8].to_dicts()]
    read(ref, some[0])
    print("model loaded", flush=True)
    start = time.time()
    single = [r for g in some for r in read(ref, g)]
    print(f"{sys.argv[1]}: one at a time, the authors' way: {(time.time() - start) / len(some):.2f} s per game", flush=True)
    for k in map(int, sys.argv[2:]):
        logits(ref, some[:k])
        start = time.time()
        many = [r for i in range(0, len(some), k) for r in read_many(ref, some[i : i + k])]
        took = (time.time() - start) / len(some)
        assert [(r["game"], r["ply"]) for r in many] == [(r["game"], r["ply"]) for r in single]
        gap = max(abs(json.loads(a["allie"])[m] - p) for a, b in zip(many, single, strict=True) for m, p in json.loads(b["allie"]).items())
        slow = max(abs(a["think_expected"] - b["think_expected"]) for a, b in zip(many, single, strict=True))
        print(f"{k} games together: {took:.2f} s per game; largest difference in a move's chance {gap:.5f}, in expected seconds {slow:.3f} {'SAME' if gap < 0.005 else 'NOT THE SAME'}", flush=True)
