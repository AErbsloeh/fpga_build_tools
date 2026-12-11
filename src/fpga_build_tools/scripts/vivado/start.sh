#!/bin/bash
# Starts Docker, the container and the runner: start.sh [--restart]
# A runner which is already running is left alone, so a running job is not interrupted.
# --restart stops runner and Vivado first, a running job is marked as stopped.
case "$1" in
    "") restart="" ;;
    --restart) restart=1 ;;
    *) echo "usage: start.sh [--restart]"; exit 1 ;;
esac
here=$(cd "$(dirname "$0")" && pwd)
source "$here/config.sh"
home=$VIVADO_HOME
jobs=$home/jobs
if [ ! -d "$home" ]; then
    echo "VIVADO_HOME does not exist: $home"
    exit 1
fi
mkdir -p "$jobs"
open -a Docker
until docker info > /dev/null 2>&1; do
    sleep 2
done
if ! docker ps --format '{{.Names}}' | grep -qx vivado_container; then
    docker run -d --init --rm --name vivado_container \
        --mount type=bind,source="$home",target=/home/user \
        --platform linux/amd64 x64-linux sleep infinity || exit 1
fi
if [ -z "$restart" ] && docker exec vivado_container pgrep -f runner.sh > /dev/null; then
    alive=$(cat "$jobs/runner.alive" 2> /dev/null)
    if [ -n "$alive" ] && [ $(( $(date +%s) - alive )) -lt 60 ]; then
        echo "runner is already running (restart it with --restart)"
        exit 0
    fi
    echo "a runner is running in the container, but it does not report in $jobs."
    echo "If VIVADO_HOME has changed, run 'vivado-jobs stop --container', otherwise 'start --restart'."
    exit 1
fi
# stop what is left, jobs which were running are marked as stopped
bash "$here/stop.sh" | grep '^stopped '
cp "$here/build.tcl" "$jobs/"
for file in "$here/../common/runner.sh" "$here/tool.sh"; do
    cp "$file" "$jobs/$(basename "$file").new"
    mv "$jobs/$(basename "$file").new" "$jobs/$(basename "$file")"
done
docker exec -d -u user vivado_container bash /home/user/jobs/runner.sh
for _ in $(seq 10); do
    if [ -f "$jobs/runner.alive" ]; then
        echo "runner started"
        exit 0
    fi
    sleep 1
done
echo "runner did not start. If VIVADO_HOME has changed, run 'vivado-jobs stop --container' first."
exit 1
