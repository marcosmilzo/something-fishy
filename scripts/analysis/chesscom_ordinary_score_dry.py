"""Do all ifs of chesscom_ordinary_score.py run through? A dry run on Titled Tuesday files before the ordinary ones exist. Its numbers mean nothing.

    uv run python scripts/analysis/chesscom_ordinary_score_dry.py allie FOLDER BRANCH        # or maia3; BRANCH: layer, no_layer, few, none, known

The finished Titled Tuesday check stands in for the check of ordinary players, the games of its correction for the new games. Digits are printed as #.
``known`` is a real check: no rating shift and the rating scale of titled_tuesday_correction.py, so the layer should do about as well as that correction did
(which passed below 3200 for both models). It has half the players to learn from. Only its table of the models is printed, with the numbers, all known games.
"""

import contextlib
import io
import json
import re
import sys
from pathlib import Path

import chesscom_ordinary_score as run
import polars as pl

if __name__ == "__main__":  # the helper processes of the fit read this file too and must not start it again
    folder, branch, old = Path(sys.argv[2]), sys.argv[3], Path("data/analysis/titled_tuesday")
    folder.mkdir(parents=True, exist_ok=True)
    names = [g[4] for g in ((0, 0, 0, 0, "below 2500"), (0, 0, 0, 0, "2500 to 2799"), (0, 0, 0, 0, "2800 to 2999"), (0, 0, 0, 0, "3000 to 3199"), (0, 0, 0, 0, "3200 and up"))]
    text = (old / "check.txt").read_text()
    for a, b in zip(names, run.GROUPS, strict=True):
        text = text.replace(f"| {a} |", f"| {b} |").replace(f"- {a}:", f"- {b}:")
    v = run.verdict(text)
    print("read from the report:", v)
    assert v["layer"]
    passing = re.sub(r"^(- [^:]+): .*", r"\1: both models fit, the full test may include this group", text, flags=re.M)
    assert not run.verdict(passing)["layer"]
    v["layer"] = branch in ("layer", "known")
    if branch == "known":
        v["shift"], run.UP = dict.fromkeys(v["shift"], 0), -1200
    gs = json.loads((old / "correction_games.json").read_text())
    side = {p: ("tune", "test")[i % 2] for i, p in enumerate(sorted({g["player"] for g in gs}))}
    (folder / "games.json").write_text(json.dumps([g | {"part": side[g["player"]]} for g in gs]))
    (folder / "verdict.json").write_text(json.dumps(v))
    for what in ("engine", "allie", "maia3"):
        d = pl.read_parquet(old / f"correction_{what}.parquet")
        for k in range(run.score.PARTS):
            d[k * len(d) // run.score.PARTS : (k + 1) * len(d) // run.score.PARTS].write_parquet(folder / f"{what}_{k:02d}.parquet")
    run.OUT, run.CHECK, run.check.OUT = folder, old, old
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        run.models()
    if branch == "known":
        print(out.getvalue())
        raise SystemExit
    with contextlib.redirect_stdout(out):
        (folder / "judged.json").write_text(json.dumps({"none": [], "few": [4]}.get(branch, [0, 1, 3])))
        run.test()
        for gs_, path in run.moved("allie")(folder, "unwritten"):
            assert gs_[0]["elo"][0] != json.loads((folder / "games.json").read_text())[0]["elo"][0] or path.stem != "unwritten_00" or v["shift"]["allie 0"] == 0
    print(re.sub(r"\d", "#", out.getvalue()))
