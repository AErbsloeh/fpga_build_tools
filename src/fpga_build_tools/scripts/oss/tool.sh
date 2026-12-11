# shellcheck shell=bash
# Open source part of the runner, it runs on the host in the devenv shell.
# shellcheck disable=SC2154  # limit is set by runner.sh
tool_setup() {
    echo "runner started with $(command -v yosys)"
}

tool_run() {
    # in the sources, so that $readmemh finds the memory files
    cd "$SRCS_DIR" || return 1
    local target=bitstream
    [ "$STOP" = "synth" ] && target=synthesize
    "${limit[@]}" make -f "$JOB_DIR/scripts/config.mk" "$target" \
        DEVICE="$DEVICE" PACKAGE="$PACKAGE" TOP="$TOP" FREQ="$FREQ" \
        SRC_DIR=srcs BUILD_OUT="$OUT_DIR"
}
