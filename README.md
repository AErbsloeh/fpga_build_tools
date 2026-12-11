# vivado-build-server

Synthesis, implementation and bitstream with Vivado in a local Docker container
([vivado-on-silicon-mac](https://github.com/ichi4096/vivado-on-silicon-mac)), as command
`vivado-docker` and Python class `VivadoDocker`. Without Vivado: [open source tools](#open-source-tools).

**Requirements:** Mac with Apple silicon, Docker Desktop (at least 8 GB memory),
vivado-on-silicon-mac with Vivado (tested: 2024.1), uv, Python 3.10+.

## Installation

    uv add --dev "git+ssh://git@github.com/AErbsloeh/vivado_build_server"   # in a repository
    uv tool install --editable path/to/vivado_build_server                  # or only the command

Update in a repository: `uv lock --upgrade-package vivado-build-server && uv sync`

A fixed release: append the tag to the address, e.g. `...vivado_build_server@v0.1.0`.

## Usage

    uv run vivado-docker start                               # container and runner
    uv run vivado-docker submit my_net build/my_net MY_NET   # NAME SOURCE_FOLDER TOP
    uv run vivado-docker status
    uv run vivado-docker fetch my_net build/vivado/my_net    # reports, log, checkpoints, bitstream
    uv run vivado-docker stop

| Command                         | What it does |
|---------------------------------|--------------|
| `init`                          | Creates `vivado.config.sh` in the current folder |
| `start [--restart]`             | Starts container and runner, a running runner is left alone unless `--restart` |
| `stop [--container]`            | Stops runner and Vivado (and the container) |
| `submit NAME SRC TOP [options]` | Queues `.v`, `.sv`, `.vhd`, `.mem`, `.xdc` of `SRC`, replaces a job of the same name |
| `status [NAME]`, `job-status NAME` | State of runner and jobs |
| `fetch NAME DEST`               | Copies the results of a job |
| `warnings NAME [--critical]`    | Warnings of the Vivado log, counted |
| `clear [NAME]`                  | Deletes jobs (pattern like `'mnist_*'`), **without `NAME` all** |

Jobs run one after the other in alphabetical order. `start` does not keep the Mac awake
(`caffeinate -dimsu` for long runs).

Options of `submit`:

| Option               | Default           | Meaning |
|----------------------|-------------------|---------|
| `--part PART`        | `xc7s15ftgb196-2` | FPGA part (Spartan-7 of the enV5) |
| `--period NS`        | `10.0`            | Clock period |
| `--mode MODE`        | `ooc`             | `ooc`: reports only. `full`: with bitstream, needs a `.xdc` |
| `--clock-port PORT`  | `CLK_SYS`         | Clock port of the top module |
| `--option KEY=VALUE` |                   | Can be repeated, see below |

Keys: `STOP=synth` (synthesis only), `NUM_JOBS` (threads, 4), `STACK_MB` (Vivado stack size),
`TIMEOUT_MIN` (kill after N minutes), `NET_CELL` (extra utilization report of this instance).

## Settings

`VIVADO_HOME` is the folder of vivado-on-silicon-mac, it holds Vivado and `jobs/`. Highest priority
first:

1. `VivadoDocker(home=...)` (Python)
2. environment variable, e.g. `env.VIVADO_HOME` in `devenv.local.nix`
3. `vivado.config.sh` of the project (`vivado-docker init`), searched from the current folder upwards
4. `~/vivado-on-silicon-mac-main`

After changing it: `stop --container`, then `start`.

## Python

    from vivado_build_server import VivadoDocker

    docker = VivadoDocker()
    docker.start().wait()
    docker.submit("my_net", "build/my_net", "MY_NET", period=8.0, STOP="synth")
    print(docker.job_status("my_net"))   # submitted, running, done, failed ..., stopped
    docker.fetch("my_net", "build/vivado/my_net")

## Open source tools

openXC7 (AMD 7 series) and the OSS CAD Suite (Lattice iCE40UP5K, GateMate CCGM1A1) instead of
Vivado, needs [devenv](https://devenv.sh) in the project.

    uv run oss-cad init          # or copy_oss_cad_scripts() in Python
    devenv shell
    download_oss_cad             # once, needed for yosys and the Lattice/GateMate tools
    make bitstream               # also: synthesize, flash, clean

`oss-cad init` copies `Makefile`, `fpga.nix`, `devenv.nix`, `devenv.yaml` and `scripts/*.mk` into the
project (folder with `pyproject.toml`). The scripts are updated on every call, the other files only
copied if missing. With an own `devenv.nix` the command says what to add.

Set `DEVICE`, `PACKAGE`, `TOP` and `FREQ` in the `Makefile`. Sources in `designs/` (with `io.xdc`,
`io.pcf` or `io.ccf`), results in `build/oss_cad/` (timing in `*_timing.rpt`). Add `oss-cad-suite/` to `.gitignore` if the suite
is installed into the project.

## Reports and bitstream

    from vivado_build_server import BitstreamReader
    from vivado_build_server.reports import NextpnrMetrics, VivadoMetrics

    vivado = VivadoMetrics.from_rpt(Path("build/vivado/my_net"))    # folder filled by fetch
    print(vivado.timing.wns, vivado.utilization.slice_luts_used)
    oss = NextpnrMetrics.from_rpt(Path("build/oss_cad"))
    print(oss.timing.max_frequency_mhz, oss.timing.target_mhz)      # target: not for iCE40
    data = BitstreamReader().read("amd", "build/oss_cad/TOP_MODULE.bit")

`VivadoMetrics` needs timing, utilization and power report of the implementation (not for
`STOP=synth`). Vendors of `BitstreamReader`: `amd`, `lattice`, `cologne_chip`. Writers for binary,
text and C header are in `vivado_build_server.bitstream`.

## Several repositories

They share container and `jobs/`: use unique job names, `clear` without a name, `stop` and
`start --restart` also affect the jobs of other repositories. Use the same package version
everywhere, because `start` and `submit` copy `runner.sh` and `build.tcl` to `jobs/`.

## Development

With [devenv](https://devenv.sh): `devenv shell`, then `run_all_checks` (ruff, shellcheck, alejandra,
pytest, package build) or `fix_all` (formatting). Without devenv: `uv run pytest`. The CI uses only
uv on Ubuntu and runs everything except alejandra. The tests use stand-ins for
Docker and Vivado, `build.tcl` and the real container are not tested.

## Release

The version comes from the Git tag, there is no number to edit. Publish a release on GitHub with a
new tag `vX.Y.Z` on `main`, the workflow `release.yml` then builds the package and attaches it.

## Problems

| Observation | Remedy |
|-------------|--------|
| `runner: not running` or last sign older than 1 min | `start`, if that is refused `start --restart` |
| `runner did not start` | `VIVADO_HOME` has changed: `stop --container`, then `start` |
| Package was updated | `start --restart` loads the new runner |
| Exit code 137, Docker disappears | Out of memory, raise the memory of Docker Desktop |
| Exit code 134 | Job folder was deleted or overwritten while Vivado was running |
| Crash in `GLogicBddToGate::createMux` | Huge constant ROM, use block RAM |

Details of a failed job: `out/vivado.log` and `out/runner.log` (`fetch`).
