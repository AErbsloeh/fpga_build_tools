"""
Python access to the job managers, the CLIs vivado-jobs and oss-jobs.

Usage:
    jobs = VivadoJobs()          # or OssJobs()
    jobs.start().wait()
    jobs.submit("my_net", "build/my_net", "NET")
    print(jobs.job_status("my_net"))
    jobs.fetch("my_net", "build/reports/my_net")
    jobs.clear("my_net")
"""

import os
import subprocess
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent / "scripts"


def get_path_to_project() -> Path:
    """Getting the path to the project templates
    :return:    String with path"""
    for folder in (Path.cwd(), *Path.cwd().parents):
        if (folder / "pyproject.toml").is_file():
            return folder.resolve().absolute()
    raise FileNotFoundError(f"no pyproject.toml in {Path.cwd()} or above")


class _Jobs:
    """Commands which both job managers have."""

    cli: Path
    jobs: Path

    def start(self, restart: bool = False) -> subprocess.Popen:
        """Starts the runner. A running runner is left alone.

        :param restart: Stop runner and build first, a running job is marked as stopped
        """
        return subprocess.Popen(
            ["bash", str(self.cli), "start", *(["--restart"] if restart else [])],
            env=self._env(),
        )

    def status(self, name: str = "*") -> str:
        """Returns runner and job status."""
        return self._run("status", name).stdout

    def job_status(self, name: str) -> str:
        """Returns the STATUS of one job."""
        file = self.jobs / name / "STATUS"
        return file.read_text().strip() if file.exists() else "missing"

    def fetch(self, name: str, destination: str | Path) -> None:
        """Fetches the results of a job."""
        self._run("fetch", name, str(destination))

    def clear(self, name: str = "*") -> str:
        """Deletes job folders."""
        return self._run("clear", name).stdout

    def _submit(self, arguments: list[str], options: dict[str, str]) -> None:
        for key, value in options.items():
            arguments.extend(["--option", f"{key}={value}"])
        self._run("submit", *arguments)

    def _env(self) -> dict[str, str]:
        return dict(os.environ)

    def _run(self, command: str, *arguments: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(self.cli), command, *arguments],
            check=True,
            capture_output=True,
            text=True,
            env=self._env(),
        )


class VivadoJobs(_Jobs):
    """Builds with Vivado in the local Docker container."""

    cli = SCRIPTS / "vivado" / "vivado_jobs.sh"

    def __init__(self, home: str | Path | None = None) -> None:
        """
        :param home: Folder of the Docker setup with the folder jobs.
                     Defaults to VIVADO_HOME of config.sh.
        """
        folder = home or _read_setting(SCRIPTS / "vivado" / "config.sh", "VIVADO_HOME")
        self.home = Path(folder).expanduser()
        self.jobs = self.home / "jobs"

    def stop(self, container: bool = False) -> None:
        """Stops the runner and Vivado."""
        self._run("stop", *(["--container"] if container else []))

    def submit(
        self,
        name: str,
        source: str | Path,
        top: str,
        part: str = "xc7s15ftgb196-2",
        period: float = 10.0,
        mode: str = "ooc",
        clock_port: str = "CLK_SYS",
        **options: str,
    ) -> None:
        """Submits a new Vivado build."""
        arguments = [name, str(source), top, "--part", part, "--period", str(period)]
        arguments += ["--mode", mode, "--clock-port", clock_port]
        self._submit(arguments, options)

    def warnings(self, name: str, critical: bool = False) -> str:
        """Returns Vivado warnings of a job."""
        return self._run("warnings", name, *(["--critical"] if critical else [])).stdout

    def _env(self) -> dict[str, str]:
        return {**os.environ, "VIVADO_HOME": str(self.home)}


class OssJobs(_Jobs):
    """Builds with the OSS CAD Suite or openXC7, for AMD start() needs the devenv shell."""

    cli = SCRIPTS / "oss" / "oss_jobs.sh"

    def __init__(self, jobs_dir: str | Path | None = None) -> None:
        """
        :param jobs_dir: Folder with the job folders. Defaults to OSS_JOBS_DIR or
                         build/oss_jobs of the project.
        """
        if jobs_dir is None:
            jobs_dir = _read_setting(SCRIPTS / "oss" / "config.sh", "JOBS_DIR")
        self.jobs = Path(jobs_dir).expanduser().resolve()

    def stop(self) -> None:
        """Stops the runner and the build."""
        self._run("stop")

    def submit(
        self,
        name: str,
        source: str | Path,
        top: str,
        device: str = "UP5K",
        package: str | None = None,
        freq: float = 25.0,
        **options: str,
    ) -> None:
        """Submits a new build with the open source tools.

        :param options: Further settings: STOP="synth", TIMEOUT_MIN="10", DSP="0" (multiplications in LUTs)
        """
        arguments = [name, str(source), top, "--device", device, "--freq", f"{freq:g}"]
        if package:
            arguments += ["--package", package]
        self._submit(arguments, options)

    def warnings(self, name: str) -> str:
        """Returns warnings and errors of yosys and nextpnr of a job."""
        return self._run("warnings", name).stdout

    def _env(self) -> dict[str, str]:
        return {**os.environ, "OSS_JOBS_DIR": str(self.jobs)}


def _read_setting(config: Path, variable: str) -> str:
    result = subprocess.run(
        ["bash", "-c", 'source "$1" && echo "${!2}"', "bash", str(config), variable],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()
