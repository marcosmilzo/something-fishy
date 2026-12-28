"""Do the tests of marked_accounts_score.py and lc0_helper.py run through before their data are there? Dry runs with stand-in files.

    uv run python scripts/analysis/marked_lc0_dry.py allie marked FOLDER        # Titled Tuesday games stand in for the marked accounts; digits printed as #
    uv run python scripts/analysis/marked_lc0_dry.py allie lc0 FOLDER           # Stockfish's own moves stand in for lc0's: the difference must be about 0
"""

import contextlib
import io
import json
import re
import sys
from pathlib import Path

import polars as pl

what, folder = sys.argv[2], Path(sys.argv[3])
folder.mkdir(parents=True, exist_ok=True)
if what == "marked":
    import marked_accounts_score as run

    old = Path("data/analysis/titled_tuesday")
    gs = json.loads((old / "correction_games.json").read_text())
    (folder / "games.json").write_text(json.dumps([g | {"age": 10.0 + 100 * g["group"], "quick": 0.1 * (g["group"] % 3)} for g in gs]))
    for name in ("engine", "allie", "maia3"):
        d = pl.read_parquet(old / f"correction_{name}.parquet")
        for k in range(12):
            d[k * len(d) // 12 : (k + 1) * len(d) // 12].write_parquet(folder / f"{name}_{k:02d}.parquet")
    run.OUT, out = folder, io.StringIO()
    with contextlib.redirect_stdout(out):
        run.test()
    print(re.sub(r"\d", "#", out.getvalue()))
else:
    import lc0_helper as run

    from fishy.models.correction import win

    (folder / "moves").mkdir(exist_ok=True)
    for n in run.chosen():
        d = run.last_half(n)
        d.select(run.KEYS).with_columns(lc0=d["moves"], points=pl.Series([win(v).tolist() for v in d["values"]])).write_parquet(folder / "moves" / f"{n}.parquet")
    run.OUT = folder
    run.test()
