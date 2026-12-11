#!/bin/bash
# Stops the runner and Vivado in the container. A job which was running is marked as
# stopped (STATUS stopped, FAILED written), so it can be submitted again.
# Option --container: also stops the container (it is removed, start.sh creates it again).
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
home=$VIVADO_HOME
jobs=$home/jobs
if docker ps --format '{{.Names}}' 2> /dev/null | grep -qx vivado_container; then
    docker exec vivado_container pkill -f runner.sh
    docker exec vivado_container pkill -f vivado
    # the runner ends only after its current sleep (up to 5 s)
    for _ in $(seq 15); do
        docker exec vivado_container pgrep -f runner.sh > /dev/null || break
        sleep 1
    done
    echo "runner and Vivado stopped"
else
    echo "container vivado_container is not running"
fi
for job in "$jobs"/*/; do
    if [ "$(cat "${job}STATUS" 2> /dev/null)" = "running" ]; then
        echo stopped > "${job}STATUS"
        rm -f "${job}READY"
        touch "${job}FAILED"
        echo "stopped $(basename "$job")"
    fi
done
rm -f "$jobs/runner.pid" "$jobs/runner.alive" "$jobs/runner.job"
if [ "$1" = "--container" ]; then
    docker stop vivado_container > /dev/null 2>&1 && echo "container stopped"
fi
