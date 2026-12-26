# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["maia2==0.11.0", "pyarrow"]
# ///
"""Maia-2 move probabilities for a positions parquet. Own environment: maia2 pins an older torch.

Downloads the weights once from the authors' Google Drive (checksum verified by the maia2 package).

    uv run --script scripts/analysis/maia2_predict.py POSITIONS.parquet OUT.parquet [rapid|blitz]     # only the first time, for the download
    sh scripts/locked_run.sh OUTPUT_FOLDER maia2 scripts/analysis/maia2_predict.py ...                 # from then on: locked in
"""

import json
import sys

import pandas as pd
from maia2 import inference, model

pos = pd.read_parquet(sys.argv[1], columns=["fen", "played", "elo", "opp_elo"])
data = pos.rename(columns={"fen": "board", "played": "move", "elo": "active_elo", "opp_elo": "opponent_elo"})
speed = sys.argv[3] if len(sys.argv) > 3 else "rapid"
net = model.from_pretrained(type=speed, device="auto", save_root="models/maia2")
out, acc = inference.inference_batch(data, net, verbose=0, batch_size=512, num_workers=0)
pd.DataFrame({"maia2": [json.dumps(p) for p in out["move_probs"]]}).to_parquet(sys.argv[2])
print(f"Maia-2 {speed}: {len(out)} positions, top-1 {acc:.1%}")
