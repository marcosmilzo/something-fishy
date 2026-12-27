#!/bin/sh
# All readings at raised ratings for shown_level.py, one after the other: two copies of Allie at once are slower than one (allie_speed.py).
#   sh scripts/analysis/shown_level_run.sh        continues where it stopped; keeps the Mac awake while it runs
# (Maia-3 for the pilot at +400 exists already: data/analysis/dated_pilot/maia3_plus400)
cd "$(dirname "$0")/../.."
mkdir -p data/analysis/shown_level
caffeinate -i -w $$ &
for job in "maia3 honest 400" "maia3 understated 400" "maia3 honest 800" "maia3 understated 800" "maia3 pilot 800" \
           "allie understated 400" "allie honest 400" "allie pilot 400" "allie understated 800" "allie honest 800" "allie pilot 800"; do
  sh scripts/locked_run.sh data/analysis/shown_level .venv/bin/python scripts/analysis/shown_level_models.py $job 2>&1 | grep "part [0-9]\|COMPLETE\|Error:"
done
echo finished: $(ls data/analysis/shown_level/*/COMPLETE | wc -l) of 11 complete
