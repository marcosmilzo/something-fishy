#!/bin/sh
# Runs the agreed deep searches one after another, so that they never compete for the processor.
#
#   caffeinate -i sh scripts/analysis/search_queue.sh [process id of a search to wait for]
#
# 1. ChessFraud's open players (finishes what is left)  2. Niemann's positions with Stockfish 15, and the comparison  3. the masters
# Each search saves as it goes and continues where it stopped. If one fails, the next still runs, and the end says which one failed.
cd "$(dirname "$0")/../.." || exit 1
PASS=scripts/analysis/deep_values_pass.py
FAILED=""
if [ -n "${1:-}" ]; then while kill -0 "$1" 2>/dev/null; do sleep 10; done; fi
uv run python $PASS chessfraud --nodes 300000 --workers 6 || FAILED="$FAILED chessfraud"
if uv run python $PASS niemann --nodes 300000 --workers 6 --engine data/external/stockfish15/stockfish --label sf15; then
    uv run python scripts/analysis/engine_2022_compare.py > data/analysis/detectors/engine_2022.txt || FAILED="$FAILED comparison"
else FAILED="$FAILED stockfish15"; fi
uv run python $PASS masters --nodes 300000 --workers 8 || FAILED="$FAILED masters"
[ -z "$FAILED" ] && echo "all searches done" || { echo "failed:$FAILED"; exit 1; }
