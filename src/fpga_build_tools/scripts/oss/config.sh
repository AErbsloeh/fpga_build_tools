# shellcheck shell=bash
# Jobs folder of oss-jobs: environment variable OSS_JOBS_DIR, otherwise build/oss_jobs of the
# project (the folder with the pyproject.toml, searched from the current folder upwards).
if [ -z "${OSS_JOBS_DIR:-}" ]; then
    _dir=$(pwd -P)
    while [ ! -f "$_dir/pyproject.toml" ]; do
        if [ "$_dir" = "/" ]; then
            echo "no pyproject.toml in $PWD or above: set OSS_JOBS_DIR" >&2
            exit 1
        fi
        _dir=$(dirname "$_dir")
    done
    OSS_JOBS_DIR=$_dir/build/oss_jobs
fi
case "$OSS_JOBS_DIR" in
    /*) ;;
    *) OSS_JOBS_DIR=$(pwd -P)/$OSS_JOBS_DIR ;;
esac
case "$OSS_JOBS_DIR" in
    *" "*)
        echo "make cannot handle spaces, set OSS_JOBS_DIR to another folder: $OSS_JOBS_DIR" >&2
        exit 1
        ;;
esac
export OSS_JOBS_DIR
export JOBS_DIR=$OSS_JOBS_DIR

# PID of the runner of this folder, nothing if it is not running
runner_pid() {
    local pid
    pid=$(cat "$JOBS_DIR/runner.pid" 2> /dev/null) || return 1
    ps -p "$pid" -o command= 2> /dev/null | grep -qF "$JOBS_DIR/runner.sh" || return 1
    echo "$pid"
}
