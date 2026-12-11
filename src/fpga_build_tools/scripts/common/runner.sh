#!/bin/bash
# Works the jobs of its folder one after the other. It is copied into the jobs folder together
# with tool.sh, which defines tool_setup and tool_run (the build of one job).
jobs_dir=$(dirname -- "$(readlink -nf "$0")")
source "$jobs_dir/tool.sh"

if [ -f "$jobs_dir/runner.pid" ] && kill -0 "$(cat "$jobs_dir/runner.pid")" 2>/dev/null; then
    echo "runner is already running with pid $(cat "$jobs_dir/runner.pid")"
    exit 1
fi
echo $$ > "$jobs_dir/runner.pid"

# a process and all of its children
process_tree() {
    local child
    for child in $(pgrep -P "$1"); do
        process_tree "$child"
    done
    echo "$1"
}

job_pid=""
finish() {
    if [ -n "$job_pid" ] && kill -0 "$job_pid" 2>/dev/null; then
        # shellcheck disable=SC2046
        kill $(process_tree "$job_pid") 2>/dev/null
    fi
    rm -f "$jobs_dir/runner.pid" "$jobs_dir/runner.alive" "$jobs_dir/runner.job"
}
trap 'exit 0' INT TERM
trap finish EXIT

tool_setup
while true; do
    date +%s > "$jobs_dir/runner.alive"
    job=""
    for candidate in "$jobs_dir"/*/; do
        if [ -f "$candidate/READY" ]; then
            job=${candidate%/}
            break
        fi
    done
    if [ -z "$job" ]; then
        sleep "${RUNNER_POLL:-5}"
        continue
    fi
    rm -f "$job/READY" "$job/DONE" "$job/FAILED"
    echo "$(date '+%d.%m.%Y %H:%M:%S') start $(basename "$job")"
    echo running > "$job/STATUS"
    basename "$job" > "$jobs_dir/runner.job"
    rm -rf "$job/out" "$job/work"
    mkdir -p "$job/out" "$job/work"
    # shellcheck disable=SC2034  # limit is used by tool_run of tool.sh
    (
        set -a
        source "$job/job.env"
        set +a
        export JOB_DIR="$job" SRCS_DIR="$job/srcs" OUT_DIR="$job/out"
        cd "$job/work" || exit 1
        limit=()
        [ -n "$TIMEOUT_MIN" ] && limit=(timeout -s KILL "${TIMEOUT_MIN}m")
        tool_run
    ) > "$job/out/runner.log" 2>&1 &
    job_pid=$!
    while kill -0 "$job_pid" 2>/dev/null; do
        date +%s > "$jobs_dir/runner.alive"
        sleep "${RUNNER_POLL:-5}"
    done
    wait "$job_pid"
    code=$?
    job_pid=""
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
