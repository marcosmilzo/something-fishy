#!/bin/sh
# The rapid score test (rapid_score.py), after the test with the other engine has ended. Started once, runs unattended; the games must be chosen before:
#
#   sh scripts/analysis/rapid_chain.sh LC0_OUTPUT      the output file of lc0_chain.sh
cd "$(dirname "$0")/../.." || exit 1
O=data/analysis/rapid_score; S=scripts/analysis/rapid_score.py
[ -f $O/games.json ] || { echo "RAPID SCORE FAILED: no games chosen"; exit 1; }
until grep -qE "FAILED|DONE" "$1"; do sleep 60; done
caffeinate -i sh scripts/locked_run.sh $O .venv/bin/python $S maia3 compute > $O/log_maia3.txt 2>&1 & m=$!
caffeinate -i sh scripts/locked_run.sh $O .venv/bin/python $S allie compute > $O/log_allie.txt 2>&1 & a=$!
bad=0; wait $m || bad=1; wait $a || bad=1
[ $bad = 0 ] || { echo "RAPID SCORE FAILED: human models"; exit 1; }
caffeinate -i nice -n 5 uv run python $S engine > $O/log_engine.txt 2>&1 || { echo "RAPID SCORE FAILED: engine"; exit 1; }
for x in allie maia3; do uv run python $S $x test > $O/test_$x.txt 2> $O/test_${x}_errors.txt || { echo "RAPID SCORE FAILED: test $x"; exit 1; }; done
echo "RAPID SCORE DONE"
