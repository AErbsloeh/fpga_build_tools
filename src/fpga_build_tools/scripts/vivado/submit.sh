#!/bin/bash
set -e
name=$1
src=$2
top=$3
part=${4:-xc7s15ftgb196-2}
period=${5:-10.0}
mode=${6:-ooc}
clock_port=${7:-CLK_SYS}
if [ -z "$name" ] || [ -z "$src" ] || [ -z "$top" ]; then
    echo "usage: submit.sh NAME SRC_DIR TOP [PART] [CLOCK_PERIOD_NS] [MODE] [CLOCK_PORT] [KEY=VALUE ...]"
    exit 1
fi
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
home=$VIVADO_HOME
here=$(dirname -- "$(readlink -f "$0")")
mkdir -p "$home/jobs"
cp "$here/build.tcl" "$home/jobs/"
for file in "$here/../common/runner.sh" "$here/tool.sh"; do
    cp "$file" "$home/jobs/$(basename "$file").new"
    mv "$home/jobs/$(basename "$file").new" "$home/jobs/$(basename "$file")"
done
job=$home/jobs/$name
if [ "$(cat "$job/STATUS" 2>/dev/null)" = "running" ]; then
    echo "$name is running and not submitted again"
    exit 1
fi
rm -rf "$job"
mkdir -p "$job/srcs"
cd "$src"
find . -type f \( -name '*.v' -o -name '*.sv' -o -name '*.vhd' -o -name '*.mem' -o -name '*.xdc' \) | while read -r file; do
    mkdir -p "$job/srcs/$(dirname "$file")"
    cp "$file" "$job/srcs/$file"
done
printf 'TOP=%s\nPART=%s\nCLOCK_PERIOD=%s\nMODE=%s\nCLOCK_PORT=%s\n' "$top" "$part" "$period" "$mode" "$clock_port" > "$job/job.env"
for extra in "${@:8}"; do
    echo "$extra" >> "$job/job.env"
done
echo submitted > "$job/STATUS"
touch "$job/READY"
echo "submitted $name"
