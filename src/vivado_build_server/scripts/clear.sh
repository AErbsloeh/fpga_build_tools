#!/bin/bash
# Deletes job folders. A running job is not deleted (deleting kills Vivado), use stop.sh first.
# Option NAME: only the jobs whose name matches NAME (pattern with *, e.g. "mnist_run_00_*").
# Without NAME all jobs are deleted.
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
home=$VIVADO_HOME
jobs=$home/jobs
for job in "$jobs"/${1:-*}/; do
    [ -d "$job" ] || continue
    if [ "$(cat "${job}STATUS" 2> /dev/null)" = "running" ]; then
        echo "skipped $(basename "$job") (running)"
    else
        rm -rf "$job"
        echo "deleted $(basename "$job")"
    fi
done
exit 0
