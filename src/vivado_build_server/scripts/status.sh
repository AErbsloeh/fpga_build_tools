#!/bin/bash
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
home=$VIVADO_HOME
if [ -f "$home/jobs/runner.alive" ]; then
    age=$(( $(date +%s) - $(cat "$home/jobs/runner.alive") ))
    echo "runner: alive ${age}s ago"
else
    echo "runner: not running"
fi
[ -f "$home/jobs/runner.job" ] && echo "current job: $(cat "$home/jobs/runner.job")"
echo ""
count=1
for job in "$home"/jobs/${1:-*}/; do
    [ -f "$job/STATUS" ] && echo -e "#${count}:\t$(basename "$job")\t\t$(cat "$job/STATUS")"
    ((count++))
done
exit 0
