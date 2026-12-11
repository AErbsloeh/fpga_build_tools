# shellcheck shell=bash
# Vivado part of the runner, it runs in the container.
# shellcheck disable=SC2154  # jobs_dir and limit are set by runner.sh
tool_setup() {
    # VIVADO_BIN replaces the installation in the container (used by the tests)
    vivado=${VIVADO_BIN:-$(ls -d /home/user/Xilinx/Vivado/*/bin/vivado | tail -1)}
    export HOME=/home/user
    export LD_PRELOAD="/lib/x86_64-linux-gnu/libudev.so.1 /lib/x86_64-linux-gnu/libselinux.so.1 /lib/x86_64-linux-gnu/libz.so.1 /lib/x86_64-linux-gnu/libgdk-x11-2.0.so.0"
    echo "runner started with $vivado"
}

tool_run() {
    "${limit[@]}" "$vivado" -mode batch -source "$jobs_dir/build.tcl" \
        -log "$OUT_DIR/vivado.log" -journal "$OUT_DIR/vivado.jou" -notrace
}
