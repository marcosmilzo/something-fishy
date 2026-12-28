#!/bin/sh
# The remaining steps one after the other, each with its own ifs (written in the header of its script). Started once, runs unattended:
#
#   sh scripts/analysis/finish_chain.sh CHECK_OUTPUT TITLED_OUTPUT      the output files of the two jobs that must end first
#
# 1. waits for the model check of ordinary players and for the titled players' score test
# 2. ordinary players: IF the check gave a report -> choose, compute, models (adds a layer IF needed), score test (only in groups IF both models fit). ELSE skipped
# 3. marked Lichess accounts: always, it needs nothing from step 2
# A failure ends its own step, is printed, and the next step still runs. The cheater with another engine is started apart: that program needs the owner's yes first.
cd "$(dirname "$0")/../.." || exit 1
A=scripts/analysis

wait_for() { until grep -qE "FAILED|DONE" "$1"; do sleep 30; done; }

compute() { # folder script: both human models side by side, then the engine
  caffeinate -i sh scripts/locked_run.sh "$1" .venv/bin/python "$2" maia3 compute > "$1/log_maia3.txt" 2>&1 & m=$!
  caffeinate -i sh scripts/locked_run.sh "$1" .venv/bin/python "$2" allie compute > "$1/log_allie.txt" 2>&1 & a=$!
  bad=0; wait $m || bad=1; wait $a || bad=1
  [ $bad = 0 ] && caffeinate -i nice -n 5 uv run python "$2" engine > "$1/log_engine.txt" 2>&1
}

tests() { # folder script
  for m in allie maia3; do uv run python "$2" $m test > "$1/test_$m.txt" 2> "$1/test_${m}_errors.txt" || return 1; done
}

ordinary() {
  o=data/analysis/chesscom_ordinary_score; s=$A/chesscom_ordinary_score.py; mkdir -p $o
  uv run python $s choose > $o/players.txt 2>&1 && compute $o $s && uv run python $s models > $o/models.txt 2> $o/models_errors.txt && tests $o $s
}

marked() { o=data/analysis/marked_score; s=$A/marked_accounts_score.py; compute $o $s && tests $o $s; }

wait_for "$1"; wait_for "$2"
if grep -q "CHECK DONE" "$1"; then
  if ordinary; then echo "ordinary players: ended"; else echo "ordinary players: STOPPED BY AN ERROR"; fi
else echo "ordinary players: skipped, the model check gave no report"; fi
if marked; then echo "marked accounts: ended"; else echo "marked accounts: STOPPED BY AN ERROR"; fi
echo "CHAIN ENDED"
