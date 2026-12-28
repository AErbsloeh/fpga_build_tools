# fpga-build-tools

FPGA builds as queued jobs, from the command line or from Python:

| Command       | Python       | Builds with |
|---------------|--------------|-------------|
| `vivado-jobs` | `VivadoJobs` | Vivado in a local Docker container ([vivado-on-silicon-mac](https://github.com/ichi4096/vivado-on-silicon-mac)) |
| `oss-jobs`    | `OssJobs`    | openXC7 and OSS CAD Suite, installed by [devenv](https://devenv.sh) |

Also parsers for their reports and a reader for bitstreams.

**Requirements:** uv, Python 3.10+. For Vivado: Mac with Apple silicon, Docker Desktop (at least
8 GB memory), vivado-on-silicon-mac with Vivado (tested: 2024.1).

## Installation

    uv add --dev "git+ssh://git@github.com/AErbsloeh/fpga_build_tools"   # in a repository
    uv tool install --editable path/to/fpga_build_tools                  # or only the commands

Update in a repository: `uv lock --upgrade-package fpga-build-tools && uv sync`

A fixed release: append the tag to the address, e.g. `...fpga_build_tools@v0.1.1`.

## Vivado

    uv run vivado-jobs start                               # container and runner
    uv run vivado-jobs submit my_net build/my_net MY_NET   # NAME SOURCE_FOLDER TOP
    uv run vivado-jobs status
    uv run vivado-jobs fetch my_net build/vivado/my_net    # reports, log, checkpoints, bitstream
    uv run vivado-jobs stop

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

### Settings

`VIVADO_HOME` is the folder of vivado-on-silicon-mac, it holds Vivado and `jobs/`. Highest priority
first:

1. `VivadoJobs(home=...)` (Python)
2. environment variable, e.g. `env.VIVADO_HOME` in `devenv.local.nix`
3. `vivado.config.sh` of the project (`vivado-jobs init`), searched from the current folder upwards
4. `~/vivado-on-silicon-mac-main`

After changing it: `stop --container`, then `start`.

### Python

    from fpga_build_tools import VivadoJobs

    jobs = VivadoJobs()
    jobs.start().wait()
    jobs.submit("my_net", "build/my_net", "MY_NET", period=8.0, STOP="synth")
    print(jobs.job_status("my_net"))   # submitted, running, done, failed ..., stopped
    jobs.fetch("my_net", "build/vivado/my_net")

## Open source tools

openXC7 (AMD 7 series, needs [devenv](https://devenv.sh) in the project) and the OSS CAD Suite (Lattice
iCE40UP5K, GateMate CCGM1A1, `oss-jobs` finds it in `~/oss-cad-suite` without devenv).

    uv run oss-jobs init          # or copy_oss_cad_scripts() in Python
    devenv shell
    download_oss_cad              # once, needed for yosys and the Lattice/GateMate tools

`init` copies `Makefile`, `fpga.nix`, `devenv.nix`, `devenv.yaml` and `scripts/*.mk` into the project
(folder with `pyproject.toml`). The scripts are updated on every call, the other files only copied if
missing. With an own `devenv.nix` the command says what to add. Add `oss-cad-suite/` to `.gitignore`
if the suite is installed into the project.

### One design: make

Set `DEVICE`, `PACKAGE`, `TOP` and `FREQ` in the `Makefile`. Sources in `designs/` (with `io.xdc`,
`io.pcf` or `io.ccf`), results in `build/` (timing in `*_timing.rpt`).
`set_makefile_target("Makefile", device="AMD", package="xc7s50ftgb196-1")` selects the FPGA from Python.

    make bitstream                # also: synthesize, flash, clean
    make bitstream DSP=0          # multiplications in LUTs

Undeclared signals are errors (`-noautowire`), folders with sources are include folders, and `$readmemh` finds
`.mem` and `.hex` files by their name. A missed target frequency does not stop the build, see `*_timing.rpt`.

### DSP blocks

With `DSP=1` (default) multiplications (`*`) use the DSP blocks. On the iCE40 yosys takes them for products of at
least 11 bit (6 x 6 bit), `(* use_dsp *)` in the Verilog code has no effect there. The UP5K has 8 DSP blocks: with more
multiplications nextpnr stops with `no BELs remaining`, then use `DSP=0` or multipliers without `*`.

### Several builds: oss-jobs

    uv run oss-jobs start                                     # AMD: in the devenv shell
    uv run oss-jobs submit my_net build/my_net MY_NET         # NAME SOURCE_FOLDER TOP
    uv run oss-jobs status
    uv run oss-jobs fetch my_net build/results/my_net
    uv run oss-jobs stop

The commands work like those of `vivado-jobs`, `warnings` shows the warnings and errors of yosys and
nextpnr. The `Makefile` of the project is not used for jobs. The constraints belong into the source folder, Verilog and SystemVerilog only.

| Option of `submit`   | Default | Meaning |
|----------------------|---------|---------|
| `--device DEVICE`    | `UP5K`  | `UP5K`, `CCGM1A1` or `AMD` |
| `--package PACKAGE`  | `sg48`  | Package of the UP5K, for AMD the part, e.g. `xc7s50ftgb196-1` |
| `--freq MHZ`         | `25`    | Target frequency |
| `--option KEY=VALUE` |         | `STOP=synth` (synthesis only), `TIMEOUT_MIN`, `DSP=0` |

Jobs are in `build/oss_jobs/` of the project (or `OSS_JOBS_DIR`), so every repository has its own
queue and runner. The runner uses the tools of the shell which started it: after a change of the
devenv run `start --restart`.

In Python: `OssJobs().submit("my_net", "build/my_net", "MY_NET", device="AMD",
package="xc7s50ftgb196-1", freq=100)`.

## Reports and bitstream

    from fpga_build_tools import BitstreamReader, BitstreamVendor
    from fpga_build_tools.reports import NextpnrMetrics, VivadoMetrics

    vivado = VivadoMetrics.from_rpt(Path("build/vivado/my_net"))    # folder filled by fetch
    print(vivado.timing.wns, vivado.utilization.slice_luts_used)
    oss = NextpnrMetrics.from_rpt(Path("build"))
    print(oss.timing.max_frequency_mhz, oss.timing.target_mhz)      # target: not for iCE40
    data = BitstreamReader.read(BitstreamVendor.AMD, "build/TOP_MODULE.bit")

`VivadoMetrics` needs timing, utilization and power report of the implementation (not for
`STOP=synth`). Vendors of `BitstreamReader`: `AMD`, `LATTICE`, `CCGM` (or the name as text). Writers for binary,
text and C header are in `fpga_build_tools.bitstream`.

## Several repositories

For Vivado they share container and `jobs/`: use unique job names, `clear` without a name, `stop` and
`start --restart` also affect the jobs of other repositories. Use the same package version
everywhere, because `start` and `submit` copy `runner.sh` and `build.tcl` to `jobs/`.

## Development

With [devenv](https://devenv.sh): `devenv shell`, then `run_all_checks` (ruff, shellcheck, alejandra,
pytest, package build) or `fix_all` (formatting). Without devenv: `uv run pytest`. The CI uses only
uv on Ubuntu and runs everything except alejandra. The tests use stand-ins for
Docker, Vivado and the FPGA tools. `build.tcl`, the real container and real builds are not tested.

## Release

The version comes from the Git tag, there is no number to edit. Publish a release on GitHub with a
new tag `vX.Y.Z` on `main`, the workflow `release.yml` then builds the package and attaches it.

## Problems

| Observation | Remedy |
|-------------|--------|
| `runner: not running` or last sign older than 1 min | `start`, if that is refused `start --restart` |
| `runner did not start` | Vivado: `VIVADO_HOME` has changed, `stop --container`, then `start` |
| `yosys not found` | Install the OSS CAD Suite in `~/oss-cad-suite` or run `oss-jobs start` in the devenv shell |
| Package was updated | `start --restart` loads the new runner |
| Exit code 137, Docker disappears | Out of memory, raise the memory of Docker Desktop |
| Exit code 134 | Job folder was deleted or overwritten while Vivado was running |
| Crash in `GLogicBddToGate::createMux` | Huge constant ROM, use block RAM |

Details of a failed job (`fetch`): `runner.log` and `vivado.log`, for `oss-jobs` also
`synth/*.log` and `*_util_impl.rpt`.
