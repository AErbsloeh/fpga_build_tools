"""All tests run in a temporary HOME with stand-ins for docker, open and vivado.

Neither Docker nor Vivado is needed, and nothing outside of the temporary folder is touched.
"""

import os
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

import vivado_build_server

SCRIPTS = Path(vivado_build_server.__file__).resolve().parent / "scripts"
CLI = Path(sys.executable).parent / "vivado-docker"

# The "container" is a local process which works in the folder $FAKE_MOUNT. Only the
# patterns for the runner are passed on, so no other process of the machine is touched.
FAKE_DOCKER = """#!/bin/bash
case "$1" in
    info | run | stop) exit 0 ;;
    ps) echo vivado_container ;;
    exec)
        shift
        if [ "$1" = "-d" ]; then
            bash "$FAKE_MOUNT/jobs/runner.sh" > "$FAKE_MOUNT/runner.out" 2>&1 < /dev/null &
            exit 0
        fi
        [ "$4" = "runner.sh" ] || exit 1
        "$2" -f "$RUNNER_PATTERN"
        ;;
esac
"""

FAKE_VIVADO = """#!/bin/bash
echo "fake vivado: TOP=$TOP STOP=$STOP"
echo report > "$OUT_DIR/utilization_synth.rpt"
[ "$TOP" = "FAIL" ] && exit 3
exit 0
"""


def write_executable(path: Path, text: str) -> None:
    path.write_text(text)
    path.chmod(0o755)


class Sandbox:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.home = root / "vivado_home"
        self.jobs = self.home / "jobs"
        self.project = root / "project"
        self.design = self.project / "design"
        self.design.mkdir(parents=True)
        self.home.mkdir()
        (self.design / "net.v").write_text("module NET(input CLK_SYS); endmodule\n")

    def run(self, *arguments: str, cwd: Path | None = None, **env: str):
        return subprocess.run(
            [str(CLI), *arguments],
            cwd=cwd or self.project,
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

    def runner_pattern(self) -> str:
        """Regular expression for pgrep and pkill which matches the path of the runner."""
        return re.sub(r"([.+*?^$()\[\]{}|\\])", r"\\\1", f"{self.jobs}/runner.sh")

    def runner_pid(self) -> str:
        """PID written by the runner (pgrep can also see its short-lived forks)."""
        return (self.jobs / "runner.pid").read_text().strip()

    def runner_pids(self) -> set[str]:
        result = subprocess.run(
            ["pgrep", "-f", self.runner_pattern()],
            capture_output=True,
            text=True,
            check=False,
        )
        return set(result.stdout.split())


@pytest.fixture
def sandbox(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    box = Sandbox(tmp_path.resolve())
    fake_bin = box.root / "bin"
    fake_bin.mkdir()
    write_executable(fake_bin / "docker", FAKE_DOCKER)
    write_executable(fake_bin / "open", "#!/bin/bash\nexit 0\n")
    write_executable(fake_bin / "vivado", FAKE_VIVADO)

    monkeypatch.setenv("PATH", f"{fake_bin}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("HOME", str(box.root))
    monkeypatch.setenv("VIVADO_HOME", str(box.home))
    monkeypatch.setenv("FAKE_MOUNT", str(box.home))
    monkeypatch.setenv("RUNNER_PATTERN", box.runner_pattern())
    monkeypatch.setenv("VIVADO_BIN", str(fake_bin / "vivado"))
    monkeypatch.chdir(box.project)

    yield box

    subprocess.run(["pkill", "-9", "-f", box.runner_pattern()], check=False)
