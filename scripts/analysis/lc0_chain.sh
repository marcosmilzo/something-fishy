#!/bin/sh
# The cheater with another engine (lc0_helper.py), after everything else has ended. Started once, runs unattended:
#
#   sh scripts/analysis/lc0_chain.sh CHAIN_OUTPUT      the output file of finish_chain.sh
#
# lc0 runs locked in: no internet, no personal files. Owner, 2026-12-28: the test is one of the agreed steps, and yes to the speed trial; told that the test follows at the end of the queue.
cd "$(dirname "$0")/../.." || exit 1
O=data/analysis/lc0_helper; S=scripts/analysis/lc0_helper.py
until grep -q "CHAIN ENDED" "$1"; do sleep 60; done
caffeinate -i sh scripts/locked_run.sh $O .venv/bin/python $S moves > $O/log_moves.txt 2>&1 && grep -q "^END" $O/log_moves.txt || { echo "LC0 MOVES FAILED"; exit 1; }
for m in allie maia3; do uv run python $S $m test > $O/test_$m.txt 2> $O/test_${m}_errors.txt || { echo "LC0 TEST FAILED: $m"; exit 1; }; done
echo "LC0 TEST DONE"
