#!/bin/bash
jobs_dir=$(dirname -- "$(readlink -nf "$0")")
# VIVADO_BIN replaces the installation in the container (used by the tests)
vivado=${VIVADO_BIN:-$(ls -d /home/user/Xilinx/Vivado/*/bin/vivado | tail -1)}

export HOME=/home/user
export LD_PRELOAD="/lib/x86_64-linux-gnu/libudev.so.1 /lib/x86_64-linux-gnu/libselinux.so.1 /lib/x86_64-linux-gnu/libz.so.1 /lib/x86_64-linux-gnu/libgdk-x11-2.0.so.0"

if [ -f "$jobs_dir/runner.pid" ] && kill -0 "$(cat "$jobs_dir/runner.pid")" 2>/dev/null; then
    echo "runner is already running with pid $(cat "$jobs_dir/runner.pid")"
    exit 1
fi
echo $$ > "$jobs_dir/runner.pid"
trap 'rm -f "$jobs_dir/runner.pid" "$jobs_dir/runner.alive" "$jobs_dir/runner.job"; exit 0' INT TERM EXIT

echo "runner started with $vivado"
while true; do
    date +%s > "$jobs_dir/runner.alive"
    job=""
    for candidate in "$jobs_dir"/*/; do
        if [ -f "$candidate/READY" ]; then
            job=$candidate
            break
        fi
    done
    if [ -z "$job" ]; then
        sleep 5
        continue
    fi
    rm -f "$job/READY" "$job/DONE" "$job/FAILED"
    echo "$(date '+%d.%m.%Y %H:%M:%S') start $(basename "$job")"
    echo running > "$job/STATUS"
    basename "$job" > "$jobs_dir/runner.job"
    rm -rf "$job/out" "$job/work"
    mkdir -p "$job/out" "$job/work"
    (
        set -a
        source "$job/job.env"
        set +a
        export SRCS_DIR="$job/srcs" OUT_DIR="$job/out"
        cd "$job/work" || exit 1
        limit=()
        [ -n "$TIMEOUT_MIN" ] && limit=(timeout -s KILL "${TIMEOUT_MIN}m")
        "${limit[@]}" "$vivado" -mode batch -source "$jobs_dir/build.tcl" \
            -log "$job/out/vivado.log" -journal "$job/out/vivado.jou" -notrace
    ) > "$job/out/runner.log" 2>&1 &
    job_pid=$!
    while kill -0 "$job_pid" 2>/dev/null; do
        date +%s > "$jobs_dir/runner.alive"
        sleep 5
    done
    wait "$job_pid"
    code=$?
    limit_min=$(grep -s '^TIMEOUT_MIN=' "$job/job.env" | cut -d= -f2)
    if [ $code -eq 0 ]; then
        echo "done" > "$job/STATUS"
        touch "$job/DONE"
    elif [ -n "$limit_min" ] && { [ $code -eq 137 ] || [ $code -eq 124 ]; }; then
        echo "timeout after $limit_min min" > "$job/STATUS"
        touch "$job/FAILED"
    else
        echo "failed with exit code $code" > "$job/STATUS"
        touch "$job/FAILED"
    fi
    echo "$(date '+%d.%m.%Y %H:%M:%S') end $(basename "$job"): $(cat "$job/STATUS")"
    rm -f "$jobs_dir/runner.job"
done
