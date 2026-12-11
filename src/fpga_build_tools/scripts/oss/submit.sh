#!/bin/bash
# Queues a build: submit.sh NAME SRC_DIR TOP DEVICE PACKAGE FREQ [KEY=VALUE ...]
set -e
if [ $# -lt 6 ]; then
    echo "usage: submit.sh NAME SRC_DIR TOP DEVICE PACKAGE FREQ [KEY=VALUE ...]"
    exit 1
fi
name=$1
src=$2
top=$3
device=$4
package=$5
freq=$6
shift 6
here=$(cd "$(dirname "$0")" && pwd)
source "$here/config.sh"
source "$here/../common/cli.sh"

case "$device" in
    UP5K)
        constraints=io.pcf
        package=${package:-sg48}
        ;;
    CCGM1A1) constraints=io.ccf ;;
    AMD)
        constraints=io.xdc
        case "$package" in
            xc7*) ;;
            *)
                echo "Error: AMD needs --package, e.g. xc7s50ftgb196-1"
                exit 1
                ;;
        esac
        ;;
    *)
        echo "Error: unknown device '$device' (UP5K, CCGM1A1, AMD)"
        exit 1
        ;;
esac
synth_only=""
for extra in "$@"; do
    [ "$extra" = "STOP=synth" ] && synth_only=1
done
if [ ! -d "$src" ]; then
    echo "Error: no folder $src"
    exit 1
fi
if [ -z "$synth_only" ] && [ ! -f "$src/$constraints" ]; then
    echo "Error: $src/$constraints is missing (only synthesis: --option STOP=synth)"
    exit 1
fi
if [ -n "$(find "$src" -type f \( -name '*.vhd' -o -name '*.vhdl' \))" ]; then
    echo "Error: the open source tools build Verilog only, $src contains VHDL"
    exit 1
fi

check_job_name "$name"
job=$JOBS_DIR/$name
if [ "$(cat "$job/STATUS" 2> /dev/null)" = "running" ]; then
    echo "$name is running and not submitted again"
    exit 1
fi
mkdir -p "$JOBS_DIR"
rm -rf "$job"
mkdir -p "$job/srcs" "$job/scripts"
cp "$here"/../../templates/oss_cad/*.mk "$job/scripts/"
cd "$src"
find . -type f \( -name '*.v' -o -name '*.sv' -o -name '*.vh' -o -name '*.svh' -o -name '*.mem' \
    -o -name '*.hex' -o -name '*.xdc' -o -name '*.pcf' -o -name '*.ccf' \) | while read -r file; do
    mkdir -p "$job/srcs/$(dirname "$file")"
    cp "$file" "$job/srcs/$file"
done
printf 'TOP=%s\nDEVICE=%s\nPACKAGE=%s\nFREQ=%s\n' "$top" "$device" "$package" "$freq" > "$job/job.env"
for extra in "$@"; do
    echo "$extra" >> "$job/job.env"
done
echo submitted > "$job/STATUS"
touch "$job/READY"
echo "submitted $name"
