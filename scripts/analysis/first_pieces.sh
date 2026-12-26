#!/bin/sh
# Finishes the first pieces of docs/detector-design.md as soon as their inputs are there: the tables, the first test on real
# cheating and the "fails enough?" check.
#
#   sh scripts/analysis/first_pieces.sh [process id of the ChessFraud search to wait for]
#
# Needs both Maia-3 files (maia3_predict.py) and the ChessFraud engine values (deep_values_pass.py). Waits for them.
set -eu
cd "$(dirname "$0")/../.."
H=data/analysis/detectors/human
while [ -n "${1:-}" ] && kill -0 "$1" 2>/dev/null; do sleep 10; done
until [ -f $H/chessfraud_maia3.parquet ] && [ -f $H/online_maia3.parquet ]; do sleep 10; done
uv run python scripts/analysis/detectors_real.py > data/analysis/detectors/real_cheating.txt &
TEST=$!
uv run python scripts/analysis/build_tables.py chessfraud
uv run python scripts/analysis/build_tables.py online
uv run python scripts/analysis/fails_enough.py > data/analysis/fails_enough.txt
wait $TEST
echo "tables, real_cheating.txt and fails_enough.txt are ready"
