"""How long will the Mac need for the remaining steps, going by how fast our own runs really were? Prints hours, saves nothing.

    uv run python scripts/analysis/remaining_work_estimate.py

Speeds: read from the logs of finished runs. The engine takes most of the time; the human models run before or next to it.
Low end = our fastest full run, high end = our slowest one (the Mac was busy with other things then).
Numbers of games are the plan. Not measured before: how fast lc0 chooses moves, so that step is a guess and marked so.
"""

import json
import re
from pathlib import Path

A = Path("data/analysis")


def last_seconds(path: str) -> float:
    return float(re.findall(r"(\d+) s\b", (A / path).read_text())[-1])


def main() -> None:
    first, second = (len(json.loads((A / "titled_tuesday" / f).read_text())) for f in ("games.json", "correction_games.json"))
    engine = {
        "Lichess honest set, 1,395 games": last_seconds("honest_set/log_engine.txt") / (279 * 5),
        "Lichess honest set, 2,790 games": last_seconds("honest_set/log_engine_5.txt") / (558 * 5),
        f"Titled Tuesday check, {first} games": last_seconds("titled_tuesday/log_engine.txt") / first,
        f"Titled Tuesday correction, {second} games": last_seconds("titled_tuesday/log_correction_engine.txt") / second,
    }
    allie = {"Lichess honest set": last_seconds("honest_set/log_allie_5.txt") / (558 * 5), "Titled Tuesday correction": last_seconds("titled_tuesday/log_correction_allie.txt") / second}
    print("Engine, seconds per game: " + "; ".join(f"{k}: {v:.1f}" for k, v in engine.items()))
    print("Allie, seconds per game: " + "; ".join(f"{k}: {v:.1f}" for k, v in allie.items()))
    fast, slow = min(engine.values()) + min(allie.values()), max(engine.values()) + max(allie.values())
    steps = [("Ordinary players: what is left of the model check, engine only", 1044, False), ("Titled players up to 3199: score test", 2400, True), ("Ordinary players: correction, only if needed", 700, True),
             ("Ordinary players: score test", 3400, True), ("Marked Lichess accounts", 2000, True)]
    total = [0.0, 0.0]
    for name, games, human in steps:
        lo, hi = (games * (x if human else e) / 3600 for x, e in ((fast, min(engine.values())), (slow, max(engine.values()))))
        total = [total[0] + lo * ("only if" not in name), total[1] + hi]
        print(f"{name}: {games} games, {lo:.1f} to {hi:.1f} hours")
    print(f"Sum: {total[0]:.0f} hours (fast, no correction needed) to {total[1]:.0f} hours (slow, correction needed); lc0 and the final test come on top, not measured")


if __name__ == "__main__":
    main()
