#!/bin/sh
# All values for part 3 "choosing how to suffer" (suffer_full.py), in order. Continues where it stopped; keeps the Mac awake while it runs.
#   sh scripts/analysis/suffer_full_run.sh
set -eu
cd "$(dirname "$0")/../.."
caffeinate -i -w $$ &
D=data/analysis/suffer
[ -f $D/full_replies.parquet ] || uv run python scripts/analysis/suffer_full.py prepare
[ -f $D/full_maia3.parquet ] || sh scripts/locked_run.sh $D .venv/bin/python scripts/analysis/maia3_predict.py $D/full_replies.parquet $D/full_maia3.parquet 2>&1 | grep -v "creating directory"
[ -f $D/full_allie.parquet ] || sh scripts/locked_run.sh $D .venv/bin/python scripts/analysis/suffer_allie.py --threads "${THREADS:-4}"
[ -f $D/full_values.parquet ] || uv run python scripts/analysis/suffer_full.py engine
echo finished
