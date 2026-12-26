"""Are the variables of the move table computed the way docs/detector-design.md says?"""

import json
import sys
from pathlib import Path

import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "analysis"))
from build_tables import human_columns, wp


def test_win_probability():
    assert wp(0) == 50
    assert np.isclose(wp(100) + wp(-100), 100)


def test_human_columns_on_a_worked_example():
    d = pl.DataFrame({"moves": [["a", "b"], None], "values": [[0, -300], None], "played": ["b", "a"], "played_cp": [-300, None],
                      "maia3": [json.dumps({"a": 0.5, "b": 0.3, "c": 0.2}), None]}, schema_overrides={"values": pl.List(pl.Int64)})
    r = human_columns(d)
    cost = 50 - wp(-300)
    assert np.isclose(r["stakes"][0], 0.5 * cost)  # b costs it, and c counts as the last known move
    assert np.isclose(r["p_played"][0], 0.3)
    assert np.isclose(r["p_best"][0], 0.5)
    assert np.isclose(r["p_good"][0], 0.5)
    assert r["stakes"][1] is None
