#!/bin/sh
set -u
umask 077
cd "$(dirname "$0")" || exit 1
JOB_HUNTER_DATA=${JOB_HUNTER_DATA:-./data}
export JOB_HUNTER_DATA
mkdir -p "$JOB_HUNTER_DATA"
exec 9>"$JOB_HUNTER_DATA/collect.lock"
flock -n 9 || exit 0
printf '\n--- %s ---\n' "$(date -u +%FT%TZ)"
python3 -c 'import app; app.init()'
python3 freelancer.py
python3 wwr_collect.py
python3 extra_sources.py
python3 collector.py --db "$JOB_HUNTER_DATA/jobs.sqlite3" --output "$JOB_HUNTER_DATA/report"
