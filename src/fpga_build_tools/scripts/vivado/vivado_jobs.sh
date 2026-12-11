#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"

COMMON_DIR="$SCRIPT_DIR/../common"

# Load configuration
source "$SCRIPT_DIR/config.sh"
source "$COMMON_DIR/cli.sh"
export JOBS_DIR="$VIVADO_HOME/jobs"

usage() {
    cat <<'EOF'
Vivado jobs in a local Docker container

Usage:
  vivado-jobs <command> [arguments]

Commands:

  init
      Creates vivado.config.sh with the project settings in the current folder.

  start [--restart]
      Starts Docker, container and runner. A running runner is left alone.
      --restart stops runner and Vivado first.

  stop [--container]
      Stops runner and Vivado.
      --container also stops the Docker container.

  submit <name> <source> <top> [options]
      Submits a new Vivado build.

      --part PART          FPGA part
      --period NS          Clock period (default: 10.0)
      --mode MODE          ooc or full (default: ooc)
      --clock-port PORT    Clock port (default: CLK_SYS)
      --option KEY=VALUE   Additional job.env option

  status [name]
      Displays runner and job status.
      Default: all jobs.

  job-status <name>
      Displays the STATUS file of one job.

  fetch <name> <destination>
      Fetches reports, logs and checkpoints.

  warnings <name> [--critical]
      Displays Vivado warnings.
      --critical: only critical warnings.

  clear [name]
      Deletes jobs.
      Default: all jobs.

  -h, --help
      Shows this help.

Examples:

  vivado-jobs start
  vivado-jobs status
  vivado-jobs status my_net

  vivado-jobs submit my_net build/my_net NET
  vivado-jobs submit my_net build/my_net NET --mode full --period 8.0

  vivado-jobs warnings my_net
  vivado-jobs warnings my_net --critical

  vivado-jobs fetch my_net build/reports/my_net

  vivado-jobs clear my_net
  vivado-jobs clear '*'

  vivado-jobs stop --container

EOF
}

if [[ $# -eq 0 ]]; then
    usage
    exit 0
fi

COMMAND="$1"
shift

if [[ "$COMMAND" == "-h" || "$COMMAND" == "--help" ]]; then
    usage
    exit 0
fi

case "$COMMAND" in

    init)
        if [[ -e vivado.config.sh ]]; then
            echo "vivado.config.sh already exists"
            exit 1
        fi

        cat > vivado.config.sh <<'EOF'
# Project settings of vivado-jobs. An environment variable VIVADO_HOME has priority.
# VIVADO_HOME: folder of vivado-on-silicon-mac-main (contains the folder jobs)
VIVADO_HOME="$HOME/vivado-on-silicon-mac-main"
EOF
        echo "created vivado.config.sh"
        ;;

    start)
        exec bash "$SCRIPT_DIR/start.sh" "$@"
        ;;

    stop)
        exec bash "$SCRIPT_DIR/stop.sh" "$@"
        ;;

    submit)
        if [[ $# -lt 3 ]]; then
            echo "Error: submit requires <name> <source> <top>"
            exit 1
        fi

        check_job_name "$1"
        name="$1"
        source_dir="$2"
        top="$3"
        shift 3

        part="xc7s15ftgb196-2"
        period="10.0"
        mode="ooc"
        clock_port="CLK_SYS"
        options=()

        while [[ $# -gt 0 ]]; do
            case "$1" in
                --part)
                    part="$2"
                    shift 2
                    ;;
                --period)
                    period="$2"
                    shift 2
                    ;;
                --mode)
                    mode="$2"
                    shift 2
                    ;;
                --clock-port)
                    clock_port="$2"
                    shift 2
                    ;;
                --option)
                    options+=("$2")
                    shift 2
                    ;;
                *)
                    echo "Unknown option: $1"
                    exit 1
                    ;;
            esac
        done

        exec bash "$SCRIPT_DIR/submit.sh" \
            "$name" "$source_dir" "$top" \
            "$part" "$period" "$mode" "$clock_port" \
            ${options[@]+"${options[@]}"}
        ;;

    warnings)
        if [[ $# -lt 1 ]]; then
            echo "Error: warnings requires <name>"
            exit 1
        fi

        name="$1"
        shift

        critical=()

        if [[ "${1:-}" == "--critical" ]]; then
            critical=("critical")
        fi

        exec bash "$SCRIPT_DIR/warnings.sh" "$name" ${critical[@]+"${critical[@]}"}
        ;;

    status | job-status | fetch | clear)
        common_command "$COMMAND" "$@"
        ;;

    *)
        echo "Unknown command: $COMMAND"
        echo
        usage
        exit 1
        ;;
esac
