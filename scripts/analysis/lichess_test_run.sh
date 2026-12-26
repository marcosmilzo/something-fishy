#!/bin/sh
# Maia-3, Maia-3 "ponder" and Allie on our sample of Lichess games of September 2026, one after another, each locked in; then the comparison.
#
#   caffeinate -i sh scripts/analysis/lichess_test_run.sh
#
# Needs: uv run python scripts/analysis/lichess_test_games.py september. Stops at the first failure.
set -e
L=data/analysis/lichess_test
PY=.venv/bin/python
sh scripts/locked_run.sh $L $PY scripts/analysis/maia3_predict.py $L/september.parquet $L/september_maia3.parquet
sh scripts/locked_run.sh $L $PY scripts/analysis/ponder_predict.py predict $L/september.parquet $L/september_ponder.parquet
sh scripts/locked_run.sh $L $PY scripts/analysis/allie_lichess.py september
$PY scripts/analysis/lichess_test_compare.py september > $L/compare.txt
cat $L/compare.txt
