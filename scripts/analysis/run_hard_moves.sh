#!/usr/bin/env bash
# Full run of hard_moves_by_clock.py on rapid and blitz (games: scripts/sample_lichess.py --month 2025-11).
set -euo pipefail
cd "$(dirname "$0")/../.."
S=scripts/analysis
run() { # speed, games, positions per clock band
  local D=data/analysis/hard_moves/$1
  uv run python $S/hard_moves_by_clock.py candidates "data/raw/sample_2025-11_$2_$1.pgn" "$D" --per-band "$3"
  uv run python $S/hard_moves_by_clock.py engine "$D"
  uv run python $S/hard_moves_by_clock.py humans "$D" 2>/dev/null
  uv run --script $S/maia2_predict.py "$D/only.parquet" "$D/maia2.parquet" "$1" 2>/dev/null
  uv run python $S/hard_moves_by_clock.py report "$D" | tee "$D/report.md"
  date
}
date
run rapid 20000 35000
run blitz 10000 20000
