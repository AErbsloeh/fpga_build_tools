#!/bin/bash
# Warnings of a Vivado job, counted by message: warnings.sh JOB [critical]
# JOB is a job name in $VIVADO_HOME/jobs or a folder with a vivado.log (e.g. reports/<variant>).
set -e
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
home=$VIVADO_HOME
log="$home/jobs/$1/out/vivado.log"
[ -f "$log" ] || log="$1/vivado.log"
[ -f "$log" ] || { echo "no vivado.log for $1"; exit 1; }
pattern='^CRITICAL WARNING'
[ "$2" = "critical" ] || pattern='^(CRITICAL )?WARNING'
grep -E "$pattern" "$log" | sed -E 's/ \[[^]]*\.(vhd|v|sv)[^]]*\]//; s/\[[^]]*\/[^]]*\]//' | sort | uniq -c | sort -rn
