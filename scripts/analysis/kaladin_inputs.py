"""Which tables do the published Kaladin models take as input? Backs section 3 of docs/literature/lichess-irwin-kaladin.md.

Needs scripts/download/lichess_anticheat.sh. The pickle holds only a small dictionary from Lichess's repository; a restricted
loader refuses anything else.

    uv run python scripts/analysis/kaladin_inputs.py
"""

import pickle
from pathlib import Path


class PlainData(pickle.Unpickler):
    def find_class(self, module, name):
        raise pickle.UnpicklingError(f"unexpected object {module}.{name}")


for path in sorted(Path("data/external/lichess/kaladin/src/model").glob("eval*/insights_location_dct.pkl")):
    with path.open("rb") as fh:
        names = sorted(PlainData(fh).load().values())
    print(f"{path.parent.name}: {len(names)} tables, {sum('blur' in n for n in names)} involve blurs, "
          f"{sum('acpl' in n for n in names)} use engine evaluations\n  {', '.join(names)}")
