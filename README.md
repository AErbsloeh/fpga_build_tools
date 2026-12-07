# Vivado in the Docker container of vivado-on-silicon-mac

Synthesis, implementation and bitstream of the generated Verilog and VHDL designs in the Docker
container of [vivado-on-silicon-mac](https://github.com/ichi4096/vivado-on-silicon-mac) (Vivado 2024.1,
Mac with Apple silicon). The folder of that tool (`~/vivado-on-silicon-mac-main`, called `VIVADO_HOME`
below) is mounted as `/home/user` in the container. Jobs are exchanged through `jobs/` in it.

## Scripts

| Script                                                                       | Runs on   | What it does                                                                                                                                                                                                                                                                 |
|------------------------------------------------------------------------------|-----------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `start.sh`                                                                   | Mac       | Starts Docker, creates the container `vivado_container` if it does not exist (`docker run -d --init --rm --mount ... x64-linux sleep infinity`), stops an old runner and Vivado, starts `runner.sh` in the container and keeps the Mac awake with `caffeinate` until Ctrl-C. |
| `stop.sh [--container]`                                                      | Mac       | Stops the runner and Vivado (`pkill` in the container), marks a running job as `stopped` (writes `FAILED`), removes the runner files. With `--container` also `docker stop vivado_container`.                                                                                |
| `submit.sh NAME SRC TOP [PART] [PERIOD] [MODE] [CLOCK_PORT] [KEY=VALUE ...]` | Mac       | Copies `build.tcl` and `runner.sh` to `jobs/`, creates `jobs/NAME/` with the sources (`.v`, `.sv`, `.vhd`, `.mem`, `.xdc`) and `job.env`, sets STATUS `submitted` and writes `READY`. Refuses a job which is running.                                                        |
| `status.sh [NAME]`                                                           | Mac       | Shows if the runner is alive (age of `runner.alive`), the current job and the STATUS of all jobs.                                                                                                                                                                            |
| `clear.sh [NAME]`                                                            | Mac       | Deletes the job folders (all, or the ones matching the pattern `NAME`, e.g. `mnist_run_00_*`). Jobs with the STATUS `running` are skipped, use `stop.sh` first.                                                                                                              |
| `warnings.sh JOB [critical]` | Mac | Lists the warnings (or only the critical warnings) of the log of a job, counted by message. |
| `fetch.sh NAME DEST`                                                         | Mac       | Copies `jobs/NAME/out/` (reports, log, checkpoints, bitstream) to `DEST`.                                                                                                                                                                                                    |
| `runner.sh`                                                                  | container | Loop: takes the first job (alphabetical) with `READY`, runs `vivado -mode batch -source build.tcl`, writes STATUS `done` or `failed with exit code N` and `DONE` or `FAILED`. Writes `runner.alive` every 5 s, also while idle, and `runner.job`. Runs one job at a time.    |
| `build.tcl`                                                                  | container | Reads the sources, `synth_design`, optionally implementation and bitstream, writes the reports. Reads its settings from `job.env` (see below).                                                                                                                               |

## What to do

### Every day

1. Start everything (one terminal, leave it open, stop it with Ctrl-C):

        utils/vivado_docker/start.sh

2. Check that the runner is alive (the age should be a few seconds):

        export VIVADO_HOME=~/vivado-on-silicon-mac-main
        utils/vivado_docker/status.sh

   `VIVADO_HOME` is set in `config.sh` (an exported variable of the shell has priority). The Python class
   `VivadoDocker(home=...)` in `utils/vivado_docker_client.py` uses the same setting.

3. Submit jobs (see below), wait, fetch the results.
4. When you are done: `utils/vivado_docker/stop.sh` (or `--container`), then quit Docker Desktop if you
   want.

Docker Desktop needs enough memory (Settings, Resources): at least 8 GB, 24 GiB is comfortable. The
MNIST designs use 3 to 4 GB of Vivado each. Changing the resources restarts Docker and stops the
container and the runner, then start again with `start.sh`.

### One design

    utils/vivado_docker/submit.sh my_net build/my_net MY_NET            # out of context, 10 ns, port CLK_SYS
    utils/vivado_docker/submit.sh my_net build/my_net MY_NET xc7s15ftgb196-2 8.0 ooc CLK_SYS
    utils/vivado_docker/status.sh my_net
    utils/vivado_docker/fetch.sh my_net build/vivado/my_net

- `SRC`: folder with the generated files, searched recursively
- `TOP`: name of the top module
- `PART`: default `xc7s15ftgb196-2` (Spartan-7 of the enV5)
- `PERIOD`: clock period in ns, default 10.0
- `MODE`: `ooc` (default) synthesizes and implements the module out of context with a clock on
  `CLOCK_PORT` and writes the reports. `full` also writes the bitstream, which needs a `.xdc` for all
  ports of the top module.
- `CLOCK_PORT`: clock port of the top module, default `CLK_SYS` (VHDL MNIST: `clock`)
- `NET_CELL`: (via `KEY=VALUE`) name of a network instance inside the top module, `build.tcl` then also writes
  `utilization_net_synth.rpt` and `utilization_net_impl.rpt` for this instance only
- `KEY=VALUE`: more variables for `build.tcl`, they are appended to `job.env`

Results: `vivado.log`, `utilization_synth.rpt`, `utilization_impl.rpt`, `timing_*.rpt`, `power.rpt`,
`drc.rpt`, `clock_utilization.rpt`, `*_synth.dcp`, `*_routed.dcp` and in mode `full` `TOP.bit`.

### MNIST comparison table

    python examples/mnist_table.py

trains the models 10 times, builds the VHDL, Verilog (array, BRAM) and MLP engine designs of each run,
submits them (`mnist_run_XX_<variant>`) and copies the reports to `build/mnist_table/run_XX/reports/`.
`results.csv` and `summary.md` in `build/mnist_table/` hold the numbers of all runs and their mean.
Hardware columns (clock cycles, latency, energy, hardware accuracy) stay empty until the hardware tests.

- `--collect-only`: only fetch the finished jobs and rewrite both files
- `--resubmit verilog_bram mlp_engine_array mlp_engine_bram`: rebuild these variants from the saved models and submit them
  again (jobs which are done or running are left alone), then collect
- `--skip-vivado`: train and build only

### Experiments with several jobs at once

Submit as many jobs as you like, the runner works them one after the other in alphabetical order of
the names. `submit.sh` can be called while the runner is busy.

## Job folder `jobs/NAME/`

| Entry             | Meaning                                                                                         |
|-------------------|-------------------------------------------------------------------------------------------------|
| `srcs/`           | sources of the job                                                                              |
| `job.env`         | `TOP`, `PART`, `CLOCK_PERIOD`, `MODE`, `CLOCK_PORT` and optional `STOP`, `NUM_JOBS`, `STACK_MB`, `TIMEOUT_MIN` |
| `STATUS`          | `submitted`, `running`, `done`, `failed with exit code N`, `timeout after N min`, `stopped` or `cancelled`             |
| `READY`           | job waits for the runner (removed when it starts)                                               |
| `DONE` / `FAILED` | job has ended                                                                                   |
| `out/`            | reports, log, checkpoints, bitstream, `runner.log` (output of Vivado)                           |
| `work/`           | working directory of Vivado                                                                     |

Variables of `job.env` for `build.tcl`:

| Variable       | Default   | Meaning                                                          |
|----------------|-----------|------------------------------------------------------------------|
| `TOP`          |           | top module                                                       |
| `PART`         |           | FPGA part                                                        |
| `CLOCK_PERIOD` | 10.0      | clock period in ns                                               |
| `MODE`         | `ooc`     | `ooc` or `full`                                                  |
| `CLOCK_PORT`   | `CLK_SYS` | clock port                                                       |
| `NUM_JOBS`     | 4         | threads of Vivado (`general.maxThreads`)                         |
| `STOP`         |           | `synth`: stop after synthesis (no implementation)                |
| `STACK_MB`     |           | restart Vivado with `-stack N` (stack overflow in the synthesis) |
| `TIMEOUT_MIN`  |           | the runner kills Vivado after N minutes, STATUS `timeout after N min` |

## Problems

| Observation                                                                 | Cause and remedy                                                                                                                                 |
|-----------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------|
| `status.sh`: `runner: not running`                                          | Container or runner is not running. Run `start.sh`. Without the script: `docker exec -d -u user vivado_container bash /home/user/jobs/runner.sh` |
| `runner: alive` is older than 1 minute                                      | Docker or the container died (Docker restart, Mac asleep). Run `start.sh`.                                                                       |
| A job stays on `running` but nothing happens                                | The runner or Vivado died. Run `stop.sh` (marks it as `stopped`), then `submit.sh` again.                                                        |
| Exit code 137 or Docker disappears                                          | Out of memory. Raise the memory of Docker Desktop.                                                                                               |
| Vivado crashes in `GLogicBddToGate::createMux` (hs_err log, stack overflow) | Huge ROM as constant bit-select (e.g. MLP engine array with the MNIST network). Use the BRAM variant (`use_bram=True`).                          |
| Exit code 134                                                               | The job folder was deleted or overwritten while Vivado was running.                                                                              |
| `submit.sh` says the job is running                                         | Do not resubmit a running job, wait or `stop.sh`.                                                                                                |
| Runner was changed                                                          | A running runner keeps its version. `stop.sh`, then `start.sh`.                                                                                  |

Deleting a job folder while its job runs kills Vivado. Delete jobs only when `status.sh` shows that
they are not running.

## Memory read tests

    python utils/vivado_docker/rom_variants.py --submit [--size 8290] [--timeout 10]

writes small designs `ROMTEST` which only read values from a constant memory (ROM style: bit-select,
array, case, wire array; address from a port, a counter or arithmetic like the MLP engine; one value or
two values aligned or unaligned; several sizes) to `build/rom_variants/` and submits them as `rv_<name>`
(synthesis only, killed after `--timeout` minutes). Without `--submit` it only writes the files.
