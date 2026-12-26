#!/bin/sh
# Runs downloaded code locked in: no internet, no reading of personal files, writing only into one folder. macOS only.
#
#   sh scripts/locked_run.sh OUTPUT_FOLDER .venv/bin/python script.py ...
#   sh scripts/locked_run.sh OUTPUT_FOLDER maia2 script.py ...     with the separate Python setup of Maia-2
#   sh scripts/locked_run.sh --test          does the lock hold?
#
# Why: a security check of downloaded code lowers the risk, it proves nothing. This limits what a mistake could do.
set -eu
cd "$(dirname "$0")/.."
ROOT=$(pwd -P)
run() {
  OUT=$1; shift
  if [ "$1" = maia2 ]; then shift; set -- "$(uv python find --script scripts/analysis/maia2_predict.py)" "$@"; fi
  mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd -P)
  sandbox-exec -p "(version 1)(allow default)(deny network*)
(deny file-write*)(allow file-write* (subpath \"$OUT\") (literal \"/dev/null\") (literal \"/dev/tty\"))
(deny file-read-data (subpath \"$HOME\"))
(allow file-read-data (subpath \"$ROOT\") (subpath \"$HOME/.local/share/uv/python\") (subpath \"$HOME/.cache/uv\"))" \
    env PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TMPDIR="$OUT" "$@"
}
if [ "$1" = "--test" ]; then
  T=$(mktemp -d); BAD=0
  no() { if run "$T" "$@" >/dev/null 2>&1; then echo "NOT BLOCKED: $*"; BAD=1; else echo "blocked: $*"; fi; }
  no curl -sm 5 https://example.com
  no ls "$HOME/.ssh"
  no cat "$HOME/.claude/settings.json"
  no touch "$ROOT/scripts/x" 
  no touch "$HOME/x"
  run "$T" touch "$T/x" && echo "allowed: writing in the output folder"
  run "$T" .venv/bin/python -c "import torch, polars, chess; print('allowed: our Python')" || BAD=1
  run "$T" maia2 -c "import maia2; print('allowed: the Python of Maia-2')" || BAD=1
  no maia2 -c "import urllib.request as u; u.urlopen('https://example.com', timeout=5)"
  rm -r "$T"; exit $BAD
fi
run "$@"
