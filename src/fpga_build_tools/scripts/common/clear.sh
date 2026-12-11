#!/bin/bash
# Deletes job folders. A running job is not deleted, use stop first.
# Option NAME: only the jobs whose name matches NAME (pattern with *, e.g. "mnist_run_00_*").
# Without NAME all jobs are deleted. Other folders in JOBS_DIR are not touched.
jobs=${JOBS_DIR:?}
for job in "$jobs"/${1:-*}/; do
    [ -f "${job}STATUS" ] || [ -f "${job}job.env" ] || continue
    if [ "$(cat "${job}STATUS" 2> /dev/null)" = "running" ]; then
        echo "skipped $(basename "$job") (running)"
    else
        rm -rf "$job"
        echo "deleted $(basename "$job")"
    fi
done
exit 0
