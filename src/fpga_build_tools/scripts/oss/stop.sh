#!/bin/bash
# Stops the runner and its build. A job which was running is marked as stopped
# (STATUS stopped, FAILED written), so it can be submitted again.
source "$(cd "$(dirname "$0")" && pwd)/config.sh"
if pid=$(runner_pid); then
    kill "$pid"
    # the runner ends only after its current sleep (up to 5 s)
    for _ in $(seq 15); do
        kill -0 "$pid" 2> /dev/null || break
        sleep 1
    done
    echo "runner stopped"
else
    echo "runner is not running"
fi
for job in "$JOBS_DIR"/*/; do
    if [ "$(cat "${job}STATUS" 2> /dev/null)" = "running" ]; then
        echo stopped > "${job}STATUS"
        rm -f "${job}READY"
        touch "${job}FAILED"
        echo "stopped $(basename "$job")"
    fi
done
rm -f "$JOBS_DIR/runner.pid" "$JOBS_DIR/runner.alive" "$JOBS_DIR/runner.job"
