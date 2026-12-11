#!/bin/bash
# Runner and job status: status.sh [NAME]   (JOBS_DIR is set by the CLI)
jobs=${JOBS_DIR:?}
if [ -f "$jobs/runner.alive" ]; then
    age=$(( $(date +%s) - $(cat "$jobs/runner.alive") ))
    echo "runner: alive ${age}s ago"
else
    echo "runner: not running"
fi
[ -f "$jobs/runner.job" ] && echo "current job: $(cat "$jobs/runner.job")"
echo ""
count=1
for job in "$jobs"/${1:-*}/; do
    [ -f "$job/STATUS" ] || continue
    echo -e "#${count}:\t$(basename "$job")\t\t$(cat "$job/STATUS")"
    ((count++))
done
exit 0
