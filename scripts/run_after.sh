#!/bin/sh
# Waits until a running program has ended, then runs a command. For adding a job behind a queue without editing a running script.
#
#   caffeinate -i sh scripts/run_after.sh <process id> <command ...>
#
# The command also runs if the first program failed: our searches do not depend on each other and continue where they stopped.
PID=$1
shift
kill -0 "$PID" 2>/dev/null || { echo "no running program with id $PID"; exit 1; }
while kill -0 "$PID" 2>/dev/null; do sleep 10; done
exec "$@"
