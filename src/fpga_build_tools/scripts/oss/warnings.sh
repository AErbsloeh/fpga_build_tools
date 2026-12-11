#!/bin/bash
# Warnings and errors of yosys and nextpnr, counted by message: warnings.sh JOB
# JOB is a job name or a folder with the results of a build (fetch, build/oss_cad).
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
out=$JOBS_DIR/$1/out
[ -d "$out" ] || out=$1
logs=()
for log in "$out"/synth/*.log "$out"/*_synth.log "$out"/*_util_impl.rpt; do
    [ -f "$log" ] && logs+=("$log")
done
if [ ${#logs[@]} -eq 0 ]; then
    echo "no logs of yosys or nextpnr for $1"
    exit 1
fi
# without the source positions, so equal messages are counted together
grep -hE '^(Warning|ERROR):' "${logs[@]}" | sed -E 's/ See [^ ]+:[0-9].*$//' | sort | uniq -c | sort -rn
