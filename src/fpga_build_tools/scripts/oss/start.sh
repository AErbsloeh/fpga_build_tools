#!/bin/bash
# Starts the runner in the background: start.sh [--restart]
# It uses the OSS CAD Suite in ~/oss-cad-suite, or the one which is already on the PATH. openXC7
# (AMD) is only available in the devenv shell.
case "$1" in
    "") restart="" ;;
    --restart) restart=1 ;;
    *) echo "usage: start.sh [--restart]"; exit 1 ;;
esac
here=$(cd "$(dirname "$0")" && pwd)
source "$here/config.sh"
case ":$PATH:" in
    */oss-cad-suite/bin:*) ;;
    *) [ -d "$HOME/oss-cad-suite/bin" ] && export PATH="$HOME/oss-cad-suite/bin:$PATH" ;;
esac
for tool in make yosys; do
    if ! command -v "$tool" > /dev/null; then
        echo "$tool not found: install the OSS CAD Suite in ~/oss-cad-suite or run 'oss-jobs start' in the devenv shell"
        exit 1
    fi
done
mkdir -p "$JOBS_DIR"
if [ -z "$restart" ] && runner_pid > /dev/null; then
    echo "runner is already running (restart it with --restart)"
    exit 0
fi
# stop what is left, jobs which were running are marked as stopped
bash "$here/stop.sh" | grep '^stopped '
for file in "$here/../common/runner.sh" "$here/tool.sh"; do
    cp "$file" "$JOBS_DIR/$(basename "$file").new"
    mv "$JOBS_DIR/$(basename "$file").new" "$JOBS_DIR/$(basename "$file")"
done
nohup bash "$JOBS_DIR/runner.sh" >> "$JOBS_DIR/runner.out" 2>&1 < /dev/null &
for _ in $(seq 10); do
    if [ -f "$JOBS_DIR/runner.alive" ]; then
        echo "runner started"
        exit 0
    fi
    sleep 1
done
echo "runner did not start, see $JOBS_DIR/runner.out"
exit 1
