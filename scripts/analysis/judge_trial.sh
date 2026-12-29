#!/bin/sh
# Does the one command run from a PGN file to an answer? Waits for the rapid test to end, so as not to slow it, then judges one honest Lichess player
# of the larger honest set (the first file; no name is printed).
#
#   sh scripts/analysis/judge_trial.sh RAPID_OUTPUT      the output file of rapid_chain.sh
cd "$(dirname "$0")/../.." || exit 1
until grep -qE "RAPID SCORE (DONE|FAILED)" "$1"; do sleep 60; done
f=$(ls data/raw/honest_set/*.pgn | head -1)
caffeinate -i nice -n 5 uv run python scripts/judge_player.py "$f" --player "$(basename "$f" .pgn)" --site lichess || { echo "JUDGE TRIAL FAILED"; exit 1; }
echo "JUDGE TRIAL DONE"
