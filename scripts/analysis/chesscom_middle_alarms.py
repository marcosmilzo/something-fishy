"""How many honest ordinary Chess.com players from 1200 to 2399 does our score flag, although the models missed their pass mark there by little? docs/chesscom-ordinary-plan.md

    uv run python scripts/analysis/chesscom_middle_alarms.py allie | tee data/analysis/chesscom_ordinary_middle/test_allie.txt        # and maia3

ADDED AFTER THE MODELS HAD MISSED (owner's yes, 2026-12-29): in chesscom_ordinary_score.py these three groups failed by 1 to 2% on finding good moves, so by the rule
nobody is judged there. That result stays. This asks directly what matters, the false alarms. No score of these 259 players had been computed before this rule was written.
Same games, same chances (rating moved, Lichess correction, second layer made from the other half of the players), nothing new is fitted.

Reading, fixed before looking (2026-12-29):
  1. Main score, LICHESS 1% line unchanged, each of the three groups ALONE. A group HOLDS SO FAR if the lower end of its 95% range (Clopper-Pearson) is at most 1%
     with Allie AND with Maia-3. Then the score may be used there, with this history told. ELSE nobody is judged in that group.
  2. All three together: shown, not deciding. "Shown" only if the upper end is also at most 5%.
  3. Own line, the other scores, help noticed: side results.
The groups are small: 3 of 72 would still hold, 4 would not. Holding is weak evidence, failing is strong.
Limits: as in chesscom_ordinary_score.py; the pass mark of the models was fixed before and is not changed.
"""

import json
from pathlib import Path

import chesscom_ordinary_score as ordinary
import polars as pl
import titled_tuesday_score as score

FOLDER, MIDDLE = Path("data/analysis/chesscom_ordinary_middle"), [2, 3, 4]  # a folder of its own: score.test saves the players' scores there

if __name__ == "__main__":
    assert json.loads((ordinary.OUT / "judged.json").read_text()) == [0, 1]
    FOLDER.mkdir(parents=True, exist_ok=True)
    games = [g for g in json.loads((ordinary.OUT / "games.json").read_text()) if g["group"] in MIDDLE]
    (FOLDER / "games.json").write_text(json.dumps(games))
    d = ordinary.new_games().filter(pl.col("group").is_in(MIDDLE))
    score.test(FOLDER, ordinary.GROUPS, ordinary.chances_for(d), "ordinary Chess.com players from 1200 to 2399, added after the models had missed", False, d)
