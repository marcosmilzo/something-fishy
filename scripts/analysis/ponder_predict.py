"""What is Maia-3 "ponder", and is it better than Maia-3 and Allie? Lichess blitz of July 2026 (july_table.py), which none of them trained on.

    sh scripts/locked_run.sh data/analysis/july .venv/bin/python scripts/analysis/ponder_predict.py look            # what does the file expect?
    sh scripts/locked_run.sh data/analysis/july .venv/bin/python scripts/analysis/ponder_predict.py run [N]         # N positions, default 8,000
    sh scripts/locked_run.sh data/analysis/lichess_test .venv/bin/python scripts/analysis/ponder_predict.py predict POSITIONS.parquet OUT.parquet

The file came without a description. The authors' Maia-3 code has places for time control, clock and thinking time, off in the published models.
"run" tries it with the true clocks, with the clocks of other positions (does it use them?) and in other units, because the unit is not documented.
Writes data/analysis/july/ponder.parquet.
"""

import json
import sys
import time

import polars as pl
import torch

sys.path.insert(0, "scripts/analysis")
sys.path.insert(0, "models/maia3/code")
from maia3.models import MAIA3Model
from maia3_predict import INDEX, MOVES, config, encode, mirror_move

WEIGHTS, DEVICE, BATCH = "models/maia3-ponder/maia3-23m-ponder.pt", "mps", 256
saved = torch.load(WEIGHTS, map_location="cpu", weights_only=True)
state = saved.get("model_state_dict", saved)
state = {k.replace("smolgen", "gab").removeprefix("_orig_mod.").removeprefix("module."): v for k, v in state.items()}
cfg = config(DEVICE, "--include-time-info")
cfg.include_time_info = True
model = MAIA3Model(cfg)
model.fc_ponder = torch.nn.Linear(*reversed(state["fc_ponder.weight"].shape))  # 30 steps of thinking time instead of one number
missing, unexpected = model.load_state_dict(state, strict=False)
print(f"with time control and clock: {len(missing)} missing, {len(unexpected)} unexpected parts; first layer takes {state['token_projection.weight'].shape[1]} numbers per square, thinking time in {len(state['fc_ponder.weight'])} steps")
if sys.argv[1] == "look":
    print("missing", missing[:8], "unexpected", unexpected[:8], "other contents", [k for k in saved if k != "model_state_dict"][:12] if "model_state_dict" in saved else "none")
    raise SystemExit
assert not missing
assert not unexpected
model = model.to(DEVICE).eval()
PREDICT = sys.argv[1] == "predict"
n = int(sys.argv[2]) if len(sys.argv) > 2 and not PREDICT else 8000
d = pl.read_parquet(sys.argv[2]) if PREDICT else pl.read_parquet("data/analysis/july/positions.parquet").with_row_index("row").filter(pl.col("clock") >= 0).sample(n, seed=0).sort("row")
rows = d.to_dicts()
other = d.sample(fraction=1, shuffle=True, seed=1).select("base", "inc", "clock").to_dicts()


@torch.no_grad()
def predict(part, clocks, unit):
    boards, tokens, legal = zip(*(encode(r, cfg, history=True) for r in part), strict=True)
    x = torch.stack(tokens)
    for k, name in ((-4, "base"), (-3, "inc"), (-2, "clock")):
        x[:, :, k] = torch.tensor([c[name] / unit for c in clocks], dtype=torch.float)[:, None]
    own, opp = (torch.tensor([int(r[k]) for r in part], device=DEVICE) for k in ("elo", "opp_elo"))
    move, _, think = model(x.to(DEVICE), own, opp)
    lp = move.float().cpu().masked_fill(~torch.stack(legal), float("-inf")).log_softmax(-1)
    return boards, legal, lp, think.float().cpu().softmax(-1)


def number(board, uci):
    return INDEX[uci if board.turn else mirror_move(uci)]


def test(part, clocks, unit, keep=False):
    loss, top, think, chances = [], [], [], []
    for i in range(0, len(part), BATCH):
        p = part[i : i + BATCH]
        boards, legal, lp, t = predict(p, clocks[i : i + BATCH], unit)
        at = torch.tensor([number(b, r["played"]) for b, r in zip(boards, p, strict=True)])
        loss += (-lp[torch.arange(len(p)), at]).tolist()
        top += (lp.argmax(-1) == at).tolist()
        think += t.tolist()
        if keep:
            chances += [json.dumps({(MOVES[k] if b.turn else mirror_move(MOVES[k])): round(float(q[k].exp()), 6) for k in m.nonzero()[:, 0].tolist()}) for b, m, q in zip(boards, legal, lp, strict=True)]
    return loss, top, think, chances


if PREDICT:
    start, clocks = time.time(), [r | {"clock": max(r["clock"], 0)} for r in rows]
    loss, top, think, chances = test(rows, clocks, 100, keep=True)
    d.select("played").with_columns(pl.Series("ponder", chances), pl.Series("ponder_loss", loss), pl.Series("ponder_top", top), pl.Series("ponder_think", think)).write_parquet(sys.argv[3])
    print(f"Maia-3 ponder: {len(rows)} positions, exact move {sum(top) / len(rows):.1%}, log loss {sum(loss) / len(rows):.3f}, {time.time() - start:.0f} s")
    raise SystemExit
few, start = min(1500, n), time.time()
for unit in (1, 60, 100, 1000):
    loss, top, think, _ = test(rows[:few], rows[:few], unit)
    print(f"time divided by {unit}: exact move {sum(top) / few:.1%}, log loss {sum(loss) / few:.3f}")
loss, top, _, _ = test(rows[:few], other[:few], 100)
print(f"clocks of other positions (divided by 100): exact move {sum(top) / few:.1%}, log loss {sum(loss) / few:.3f}")
loss, top, think, chances = test(rows, rows, 100, keep=True)
d.select("row", "played").with_columns(pl.Series("ponder", chances), pl.Series("ponder_loss", loss), pl.Series("ponder_top", top), pl.Series("ponder_think", think)).write_parquet("data/analysis/july/ponder.parquet")
t = d.select("think").with_columns(step=pl.Series([max(range(30), key=x.__getitem__) for x in think])).drop_nulls()
print("what the steps of thinking time mean (likeliest step: real seconds, median and number of moves):", "; ".join(f"{a}: {b:.0f} s ({c})" for a, b, c in t.group_by("step").agg(pl.col("think").median(), pl.len()).sort("step").iter_rows()))
print(f"all {n}: exact move {sum(top) / n:.1%}, log loss {sum(loss) / n:.3f}, {time.time() - start:.0f} s")
