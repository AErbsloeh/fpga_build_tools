"""oss-jobs with stand-ins for the FPGA tools, make and the scripts are the real ones."""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

from fpga_build_tools import OssJobs
from fpga_build_tools.reports import NextpnrTimingSummary

CLI = Path(sys.executable).parent / "oss-jobs"

FAKE_TOOLS = {
    "yosys": r"""#!/bin/bash
log=$2
script=$4
case "$script" in
    *"-top SLOW;"*) echo $$ > "$FAKE_PIDS"; exec sleep 60 ;;
    *"-top FAIL;"*) echo "ERROR: syntax error" > "$log"; exit 1 ;;
esac
echo "Warning: memory replaced. See /a/b.v:50, /a/b.v:48" > "$log"
echo "Warning: memory replaced. See /a/b.v:60" >> "$log"
echo json > "$(sed -E 's/.*write_json ([^;]*);.*/\1/' <<< "$script")"
""",
    "yosys-config": "#!/bin/bash\necho /usr/share/yosys\n",
    "nextpnr-ice40": r"""#!/bin/bash
while [ $# -gt 0 ]; do [ "$1" = "--asc" ] && echo asc > "$2"; shift; done
echo "Warning: no clock constraint" >&2
""",
    "icetime": "#!/bin/bash\nexit 0\n",
    "icepack": '#!/bin/bash\necho bin > "$2"\n',
    "nextpnr-xilinx": r"""#!/bin/bash
while [ $# -gt 0 ]; do [ "$1" = "--fasm" ] && echo fasm > "$2"; shift; done
cat >&2 <<'LOG'
Info: Critical path report for clock 'CLK' (posedge -> posedge):
Info:      logic  0.12  0.12 Source lut.O6
Info: 0.50 ns logic, 4.50 ns routing
Warning: Max frequency for clock 'CLK': 190.00 MHz (FAIL at 200.00 MHz)
LOG
""",
    "fpga-as": "#!/bin/bash\necho bitstream\n",
}


class Project:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.jobs = root / "build" / "oss_jobs"
        self.design = root / "designs"
        self.design.mkdir()
        (root / "pyproject.toml").write_text("[project]\n")
        (self.design / "top.v").write_text("module TOP; endmodule\n")
        (self.design / "io.pcf").write_text("")
        (self.design / "io.xdc").write_text("")

    def run(self, *arguments: str, cwd: Path | None = None, **env: str):
        return subprocess.run(
            [str(CLI), *arguments],
            cwd=cwd or self.root,
            env={**os.environ, **env},
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

    def ok(self, *arguments: str, **kwargs) -> str:
        result = self.run(*arguments, **kwargs)
        assert result.returncode == 0, result.stdout + result.stderr
        return result.stdout

    def status_of(self, job: str) -> str:
        return (self.jobs / job / "STATUS").read_text().strip()

    def wait_for(self, job: str, status: str, seconds: float = 30) -> None:
        end = time.monotonic() + seconds
        while self.status_of(job) != status:
            assert time.monotonic() < end, f"{job}: {self.status_of(job)}"
            time.sleep(0.2)


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = tmp_path.resolve() / "project"
    fake_bin = tmp_path.resolve() / "bin"
    chipdb = tmp_path.resolve() / "chipdb"
    for folder in (root, fake_bin, chipdb):
        folder.mkdir()
    for name, text in FAKE_TOOLS.items():
        (fake_bin / name).write_text(text)
        (fake_bin / name).chmod(0o755)
    (chipdb / "xc7s50ftgb196.bin").write_text("")
    monkeypatch.setenv("HOME", str(tmp_path))  # without the real OSS CAD Suite
    monkeypatch.setenv("PATH", f"{fake_bin}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CHIPDB_DIR", str(chipdb))
    monkeypatch.setenv("FAKE_PIDS", str(tmp_path / "slow.pid"))
    monkeypatch.delenv("OSS_JOBS_DIR", raising=False)
    monkeypatch.setenv("RUNNER_POLL", "0.2")
    monkeypatch.chdir(root)

    box = Project(root)
    yield box
    box.run("stop")


def test_help(project):
    assert "submit <name> <source> <top>" in project.ok("--help")


def test_submit_creates_a_job_in_the_project(project):
    project.ok("submit", "a", ".", "TOP", cwd=project.design)

    job = project.jobs / "a"
    assert project.status_of("a") == "submitted"
    assert (job / "srcs" / "top.v").exists()
    assert (job / "srcs" / "io.pcf").exists()
    assert (job / "scripts" / "config.mk").exists()
    assert (job / "job.env").read_text().splitlines() == [
        "TOP=TOP",
        "DEVICE=UP5K",
        "PACKAGE=sg48",
        "FREQ=25",
    ]


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (("a", "designs", "TOP", "--device", "FOO"), "unknown device"),
        (("a", "designs", "TOP", "--device", "AMD"), "needs --package"),
        (("a", "designs", "TOP", "--device", "CCGM1A1"), "io.ccf is missing"),
        (("..", "designs", "TOP"), "invalid job name"),
    ],
)
def test_submit_is_rejected(project, arguments, message):
    result = project.run("submit", *arguments)

    assert result.returncode != 0
    assert message in result.stdout
    assert project.design.exists()


def test_submit_rejects_vhdl(project):
    (project.design / "net.vhd").write_text("")

    result = project.run("submit", "a", "designs", "TOP")

    assert result.returncode != 0
    assert "VHDL" in result.stdout


def test_synthesis_needs_no_constraints(project):
    project.ok(
        "submit", "a", "designs", "TOP", "--device", "CCGM1A1", "--option", "STOP=synth"
    )

    assert project.status_of("a") == "submitted"


def test_runner_builds_the_jobs(project):
    project.ok("submit", "lattice", "designs", "TOP")
    amd = ("--device", "AMD", "--package", "xc7s50ftgb196-1", "--freq", "200")
    project.ok("submit", "amd", "designs", "TOP", *amd)
    project.ok("submit", "broken", "designs", "FAIL")

    assert "runner started" in project.ok("start")
    assert "already running" in project.ok("start")

    project.wait_for("lattice", "done")
    project.wait_for("amd", "done")
    project.wait_for("broken", "failed with exit code 2")
    project.ok("fetch", "amd", "results")
    results = project.root / "results"
    assert (project.jobs / "lattice" / "out" / "TOP.bin").exists()
    assert (results / "TOP.bit").read_text() == "bitstream\n"
    assert NextpnrTimingSummary.from_rpt(results).max_frequency_mhz == 190.0
    warnings = project.ok("warnings", "amd")
    assert "2 Warning: memory replaced." in warnings
    assert "Max frequency" in warnings
    assert "ERROR: syntax error" in project.ok("warnings", "broken")


def test_stop_ends_the_build(project, tmp_path):
    project.ok("submit", "a", "designs", "SLOW")
    project.ok("start")
    pids = tmp_path / "slow.pid"
    end = time.monotonic() + 30
    while not pids.exists() or not pids.read_text().strip():
        assert time.monotonic() < end
        time.sleep(0.2)
    tool = int(pids.read_text())

    project.ok("stop")

    assert project.status_of("a") == "stopped"
    assert "runner: not running" in project.ok("status")
    time.sleep(0.5)
    state = subprocess.run(
        ["ps", "-p", str(tool), "-o", "stat="],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()
    assert state == "" or state.startswith("Z")


@pytest.mark.skipif(
    shutil.which("yosys", path="/usr/bin:/bin") is not None, reason="yosys installed"
)
def test_start_outside_of_the_devenv_shell(project):
    result = project.run("start", PATH="/usr/bin:/bin")

    assert result.returncode == 1
    assert "devenv shell" in result.stdout


def test_clear_keeps_other_folders(project):
    project.ok("submit", "a", "designs", "TOP")
    (project.jobs / "mine").mkdir()
    (project.jobs / "mine" / "file").write_text("x")

    refused = project.run("submit", "mine", "designs", "TOP")
    project.ok("clear")

    assert refused.returncode != 0
    assert not (project.jobs / "a").exists()
    assert (project.jobs / "mine" / "file").exists()


def test_python(project, tmp_path):
    jobs = OssJobs()

    jobs.submit(
        "a",
        "designs",
        "TOP",
        device="AMD",
        package="xc7s50ftgb196-1",
        STOP="synth",
    )

    assert jobs.jobs == project.jobs
    assert jobs.job_status("a") == "submitted"
    env = (project.jobs / "a" / "job.env").read_text().splitlines()
    assert "PACKAGE=xc7s50ftgb196-1" in env and "STOP=synth" in env
    assert OssJobs(tmp_path / "other").job_status("a") == "missing"


def test_suite_of_the_home_directory_is_used(project, monkeypatch):
    suite = Path(os.environ["HOME"]) / "oss-cad-suite" / "bin"
    suite.mkdir(parents=True)
    shutil.copy2(shutil.which("yosys"), suite / "yosys")

    project.ok("start")

    assert (
        f"runner started with {suite / 'yosys'}"
        in (project.jobs / "runner.out").read_text()
    )


def test_option_dsp_is_given_to_make(project):
    project.ok("start")
    project.ok("submit", "a", "designs", "TOP")
    project.ok("submit", "b", "designs", "TOP", "--option", "DSP=0")
    project.wait_for("a", "done")
    project.wait_for("b", "done")

    def runner_log(job: str) -> str:
        return (project.jobs / job / "out" / "runner.log").read_text()

    assert "synth_ice40 -dsp" in runner_log("a")
    assert "-dsp" not in runner_log("b")
