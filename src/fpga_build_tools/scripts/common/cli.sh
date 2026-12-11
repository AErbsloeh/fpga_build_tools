# shellcheck shell=bash
# Commands which are the same for all tools. The CLI sets COMMON_DIR and JOBS_DIR.

# name of a job: a folder directly in JOBS_DIR which is new or already a job
check_job_name() {
    case "$1" in
        "" | . | .. | */*)
            echo "Error: invalid job name '$1'"
            exit 1
            ;;
    esac
    if [ -d "$JOBS_DIR/$1" ] && [ ! -f "$JOBS_DIR/$1/STATUS" ] && [ ! -f "$JOBS_DIR/$1/job.env" ] &&
        [ -n "$(ls -A "$JOBS_DIR/$1")" ]; then
        echo "Error: $JOBS_DIR/$1 exists and is not a job folder"
        exit 1
    fi
}

common_command() {
    local command=$1
    shift
    case "$command" in
        status)
            exec bash "$COMMON_DIR/status.sh" "${1:-*}"
            ;;
        job-status)
            if [[ $# -lt 1 ]]; then
                echo "Error: job-status requires <name>"
                exit 1
            fi
            cat "$JOBS_DIR/$1/STATUS" 2> /dev/null || echo "missing"
            ;;
        fetch)
            if [[ $# -lt 2 ]]; then
                echo "Error: fetch requires <name> <destination>"
                exit 1
            fi
            exec bash "$COMMON_DIR/fetch.sh" "$@"
            ;;
        clear)
            exec bash "$COMMON_DIR/clear.sh" "${1:-*}"
            ;;
    esac
}
