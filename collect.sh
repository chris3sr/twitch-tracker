#!/usr/bin/env bash
# Take several snapshots in one run, one per quarter hour, saving each to the repo as it is taken.
#
# GitHub starts scheduled runs far less often than every 15 minutes, so one run covers a bit over
# an hour and the next one, already queued, carries on from there.
#
#   SNAPSHOTS=5   how many to take
#   SNAPSHOTS=1   take one right now, without waiting (used when you press "Run workflow")
set -uo pipefail

SNAPSHOTS="${SNAPSHOTS:-5}"
SLOT="${SLOT_SECONDS:-900}"
failed=0

save() {
  git add data/snapshots.csv
  git diff --cached --quiet && return 0
  git commit -qm "Snapshot $(date -u +%Y-%m-%dT%H:%MZ)"
  for _ in 1 2 3; do
    git pull -q --rebase && git push -q && return 0
    sleep 5
  done
  return 1
}

for ((i = 1; i <= SNAPSHOTS; i++)); do
  if ((SNAPSHOTS > 1)); then
    now=$(date +%s)
    sleep $((SLOT - now % SLOT))
  fi
  # One bad snapshot must not lose the rest of the hour.
  if python3 poll_twitch.py; then
    save || { echo "Could not save snapshot $i"; failed=1; }
  else
    echo "Snapshot $i failed"
    failed=1
  fi
done

exit "$failed"
