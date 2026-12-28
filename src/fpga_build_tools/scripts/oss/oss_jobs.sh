#!/usr/bin/env bash

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
COMMON_DIR="$SCRIPT_DIR/../common"

usage() {
    cat <<'EOF'
Jobs with the open source FPGA tools (openXC7, OSS CAD Suite)

Usage:
  oss-jobs <command> [arguments]

Commands:

  init [folder]
      Copies Makefile, fpga.nix, devenv files and scripts/*.mk into the project.

  start [--restart]
      Starts the runner (AMD: in the devenv shell). A running runner is left alone.
      --restart stops runner and build first.

  stop
      Stops runner and build.

  submit <name> <source> <top> [options]
      Submits a new build. The constraints (io.pcf, io.ccf or io.xdc) are in <source>.

      --device DEVICE      UP5K, CCGM1A1 or AMD (default: UP5K)
      --package PACKAGE    sg48 (default for UP5K), for AMD e.g. xc7s50ftgb196-1
      --freq MHZ           Target frequency (default: 25)
      --option KEY=VALUE   STOP=synth (synthesis only), TIMEOUT_MIN=N,
                           DSP=0 (multiplications in LUTs)

  status [name]
      Displays runner and job status.

  job-status <name>
      Displays the STATUS file of one job.

  fetch <name> <destination>
      Fetches reports, logs and bitstream.

  warnings <name>
      Displays warnings and errors of yosys and nextpnr.

  clear [name]
      Deletes jobs. Default: all jobs.

  -h, --help
      Shows this help.

Jobs folder: OSS_JOBS_DIR or build/oss_jobs of the project.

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

    start | stop)
        exec bash "$SCRIPT_DIR/$COMMAND.sh" "$@"
        ;;

    submit)
        if [[ $# -lt 3 ]]; then
            echo "Error: submit requires <name> <source> <top>"
            exit 1
        fi

        name="$1"
        source_dir="$2"
        top="$3"
        shift 3

        device="UP5K"
        package=""
        freq="25"
        options=()

        while [[ $# -gt 0 ]]; do
            case "$1" in
                --device)
                    device="$2"
                    shift 2
                    ;;
                --package)
                    package="$2"
                    shift 2
                    ;;
                --freq)
                    freq="$2"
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
            "$name" "$source_dir" "$top" "$device" "$package" "$freq" \
            ${options[@]+"${options[@]}"}
        ;;

    warnings)
        if [[ $# -lt 1 ]]; then
            echo "Error: warnings requires <name>"
            exit 1
        fi

        exec bash "$SCRIPT_DIR/warnings.sh" "$1"
        ;;

    status | job-status | fetch | clear)
        source "$SCRIPT_DIR/config.sh"
        source "$COMMON_DIR/cli.sh"
        common_command "$COMMAND" "$@"
        ;;

    *)
        echo "Unknown command: $COMMAND"
        echo
        usage
        exit 1
        ;;
esac
