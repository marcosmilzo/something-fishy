"""How much computing did the project take? For the behind-the-scenes part of the documentary (docs/post/documentary.md).

    uv run python scripts/analysis/documentary_compute.py | tee data/analysis/documentary_compute.txt

Counted from what is still on this Mac, so every figure is AT LEAST. What was deleted, quick trials and the small 10,000-node first looks are not in it.
Engine: positions searched with 300,000 nodes, each file once, copies of the same file left out; in files made with a quick first look only positions within
650 centipawns count, because the others were not searched deeper. Human models: different answers saved (the same answer in two files counts once).
Engine hours: from the runs that wrote their time down, then estimated for all searches at the same speed. Runs overlapped with other work, so speed varies. The human
models' hours were not written down. (A first version added up progress lines and gave 163 hours for them: wrong.)
"""

import re
import subprocess
from pathlib import Path

import polars as pl

DATA = Path("data")


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout.strip()


def main():
    deep, seen, engine_files = 0, set(), 0
    answers = {"allie": set(), "maia3": set()}
    fens = set()
    for f in sorted(DATA.rglob("*.parquet")):
        columns = pl.read_parquet_schema(f)
        for m in answers:
            if m in columns and columns[m] == pl.String:
                answers[m].update(pl.read_parquet(f, columns=[m])[m].drop_nulls().hash().to_list())
        quick = f.stem.startswith("engine") or f.parent.name == "engine" or re.fullmatch(r"engine_\d+", f.stem)
        full = re.search(r"_values_300000$", f.stem)
        if (quick or full) and "values" in columns and "fen" in columns:
            d = pl.read_parquet(f, columns=["fen", "values"])
            if quick:
                d = d.filter(pl.col("values").list.first().abs() <= 650)
            key = (len(d), d["fen"].hash().sum())
            if key in seen:
                continue
            seen.add(key)
            engine_files += 1
            deep += len(d)
            fens.update(d["fen"].hash().to_list())
    print(f"Engine: {deep:,} deep searches ({len(fens):,} different positions) in {engine_files} files = {deep * 300_000 / 1e9:,.0f} billion positions looked at by Stockfish")
    for m, x in answers.items():
        print(f"{m}: {len(x):,} different answers saved")

    lines = set()
    for f in DATA.rglob("*.txt"):
        try:
            lines.update(re.findall(r"\d+ positions, (\d+) searched deep, (\d+) s\b", f.read_text()))  # one such line at the end of a run
        except (UnicodeDecodeError, OSError):
            continue
    logged, seconds = sum(int(n) for n, _ in lines), sum(int(t) for _, t in lines)
    print(f"Engine time written down: {seconds / 3600:.0f} hours for {logged:,} deep searches in {len(lines)} runs. ESTIMATE at that speed for all {deep:,}: {seconds * deep / logged / 3600:.0f} hours")

    log = git("log", "--format=%ad", "--date=format:%Y-%m-%d").splitlines()
    code = [p for p in git("ls-files").splitlines() if p.endswith((".py", ".sh"))]
    notes = [p for p in git("ls-files").splitlines() if p.endswith(".md")]
    print(f"Project: first saved step {log[-1]}, {len(set(log))} days with work, {len(log)} saved steps (commits), {len(code)} programs and tests with "
          f"{sum(len(Path(p).read_text().splitlines()) for p in code):,} lines, {len(notes)} notes")
    size = subprocess.run(["du", "-shc", "data", "models"], capture_output=True, text=True).stdout.split("\n")
    print("On disk: " + "; ".join(x.replace("\t", " ") for x in size if x))
    chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string", "hw.ncpu", "hw.memsize"], capture_output=True, text=True).stdout.split("\n")
    print(f"Computer: {chip[0]}, {chip[1]} cores, {int(chip[2]) / 2**30:.0f} GB memory")


if __name__ == "__main__":
    main()
